"""Rotas de dados: UCs, focos e alertas (F3/F5)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session

from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Alerta, Entrega, Foco, Fonte, Municipio, Uc, UcZona
from ngeo.models.dnbr import RequisicaoDnbr
from ngeo.models.nowcast import SimulacaoPropagacaoRequest
from ngeo.services.cpas import carregar_cpas_geojson, listar_cpas_resumo
from ngeo.services.dnbr import confirmar_area_queimada
from ngeo.services.frente_a import (
    carregar_model_card,
    obter_drivers_uc,
    obter_resumo_frente_a,
)
from ngeo.services.nowcast import (
    ParametrosPropagacao,
    carregar_ucs_referencia,
    horizontes_para_geojson,
    projetar_propagacao,
)
from ngeo.services.protecao import limitar_taxa

router = APIRouter()


def get_session() -> Session:
    engine = build_engine()
    factory = build_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@router.get("/ucs")
def listar_ucs(session: Annotated[Session, Depends(get_session)]) -> list[dict]:
    rows = session.execute(
        select(Uc.id, Uc.id_oficial, Uc.nome, Uc.categoria, Uc.gerencia_id, Uc.area_ha)
    ).all()
    return [
        {
            "id": r.id,
            "id_oficial": r.id_oficial,
            "nome": r.nome,
            "categoria": r.categoria,
            "gerencia_id": r.gerencia_id,
            "area_ha": r.area_ha,
        }
        for r in rows
    ]


@router.get("/focos")
def listar_focos(
    session: Annotated[Session, Depends(get_session)],
    limite: int = Query(5000, ge=1, le=20000),
    horas: int | None = Query(None, ge=1, le=2000),
    fonte: str | None = None,
) -> list[dict]:
    stmt = select(
        Foco.id,
        Foco.fonte,
        Foco.lat,
        Foco.lon,
        Foco.acquisition_time,
        Foco.confianca,
        Foco.frp_mw,
        Foco.raio_pixel_m,
    )
    if horas is not None:
        corte = datetime.now(UTC) - timedelta(hours=horas)
        stmt = stmt.where(Foco.acquisition_time >= corte)
    if fonte:
        stmt = stmt.where(Foco.fonte == fonte)
    rows = session.execute(stmt.order_by(Foco.acquisition_time.desc()).limit(limite)).all()
    return [
        {
            "id": r.id,
            "fonte": r.fonte,
            "lat": r.lat,
            "lon": r.lon,
            "acquisition_time": r.acquisition_time.isoformat() if r.acquisition_time else None,
            "confianca": r.confianca,
            "frp_mw": float(r.frp_mw) if r.frp_mw is not None else None,
            "raio_pixel_m": r.raio_pixel_m,
        }
        for r in rows
    ]


@router.get("/focos/distribuicao")
def distribuicao_focos(
    session: Annotated[Session, Depends(get_session)],
    horas: int = Query(168, ge=6, le=2000),
    buckets: int = Query(28, ge=1, le=168),
    fonte: str | None = None,
) -> dict:
    """Agrega contagem real de focos por bucket temporal (sem corte por LIMIT)."""
    agora = datetime.now(UTC)
    inicio = agora - timedelta(hours=horas)
    bucket_seg = (horas * 3600.0) / buckets
    bucket_idx_expr = func.floor(
        func.extract("epoch", agora - Foco.acquisition_time) / bucket_seg
    ).cast(Integer)

    stmt = (
        select(
            bucket_idx_expr.label("idx"),
            Foco.fonte.label("fonte"),
            func.count().label("qtd"),
        )
        .where(Foco.acquisition_time >= inicio, Foco.acquisition_time <= agora)
        .group_by(bucket_idx_expr, Foco.fonte)
    )
    if fonte:
        stmt = stmt.where(Foco.fonte == fonte)

    rows = session.execute(stmt).all()
    contagens = [0] * buckets
    por_fonte: dict[str, list[int]] = {}
    for r in rows:
        idx = max(0, min(buckets - 1, int(r.idx)))
        pos = buckets - 1 - idx
        qtd = int(r.qtd)
        contagens[pos] += qtd
        if r.fonte:
            serie = por_fonte.setdefault(str(r.fonte), [0] * buckets)
            serie[pos] += qtd

    return {
        "horas": horas,
        "buckets": buckets,
        "bucket_horas": horas / buckets,
        "total": sum(contagens),
        "contagens": contagens,
        "por_fonte": por_fonte,
        "gerado_em": agora.isoformat(),
    }


@router.get("/alertas")
def listar_alertas(
    session: Annotated[Session, Depends(get_session)],
    gerencia: str | None = None,
    tipo: str | None = None,
    severidade: str | None = None,
    horas: int = Query(168, ge=1, le=2000),
) -> list[dict]:
    limite = datetime.now(UTC) - timedelta(hours=horas)
    stmt = (
        select(
            Alerta.id,
            Alerta.tipo,
            Alerta.gerencia_id,
            Alerta.uc_id,
            Alerta.uc_nome,
            Alerta.severidade,
            Alerta.confianca,
            Alerta.possivel_falso_positivo,
            Alerta.n_focos,
            Alerta.fontes_concordantes,
            Alerta.zona_sigla,
            Alerta.zona_texto,
            Alerta.zona_disponivel,
            Alerta.gerado_em,
            func.ST_Y(Alerta.geom).label("lat"),
            func.ST_X(Alerta.geom).label("lon"),
            # Município contido na posição do alerta (fato do mapa, issue #63).
            # A malha IBGE é uma partição do estado: um outer join basta; fora
            # do Pará (ZA que cruza fronteira) fica nulo e o HUD declara "-".
            Municipio.nome.label("municipio"),
        )
        .outerjoin(
            Municipio,
            func.ST_Contains(Municipio.geom, Alerta.geom),
        )
        .where(Alerta.gerado_em >= limite)
    )

    if gerencia:
        stmt = stmt.where(Alerta.gerencia_id == gerencia)
    if tipo:
        stmt = stmt.where(Alerta.tipo == tipo)
    if severidade:
        stmt = stmt.where(Alerta.severidade == severidade)

    stmt = stmt.order_by(Alerta.gerado_em.desc())
    rows = session.execute(stmt).all()
    return [
        {
            "id": str(r.id),
            "tipo": r.tipo,
            "gerencia_id": r.gerencia_id,
            "uc_id": r.uc_id,
            "uc_nome": r.uc_nome,
            "severidade": r.severidade,
            "confianca": r.confianca,
            "possivel_falso_positivo": bool(r.possivel_falso_positivo),
            "n_focos": r.n_focos,
            "fontes": list(r.fontes_concordantes or []),
            "zona_sigla": r.zona_sigla,
            "zona_texto": r.zona_texto,
            "zona_disponivel": r.zona_disponivel,
            "gerado_em": r.gerado_em.isoformat() if r.gerado_em else None,
            "lat": float(r.lat) if r.lat is not None else None,
            "lon": float(r.lon) if r.lon is not None else None,
            "municipio": r.municipio,
        }
        for r in rows
    ]


@router.get("/alertas/{alerta_id}")
def obter_alerta(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> dict:
    stmt = (
        select(
            Alerta.id,
            Alerta.tipo,
            Alerta.gerencia_id,
            Alerta.uc_id,
            Alerta.uc_nome,
            Alerta.severidade,
            Alerta.confianca,
            Alerta.possivel_falso_positivo,
            Alerta.n_focos,
            Alerta.fontes_concordantes,
            Alerta.zona_sigla,
            Alerta.zona_texto,
            Alerta.zona_disponivel,
            Alerta.mensagem,
            Alerta.gerado_em,
            func.ST_Y(Alerta.geom).label("lat"),
            func.ST_X(Alerta.geom).label("lon"),
            Municipio.nome.label("municipio"),
        )
        .outerjoin(
            Municipio,
            func.ST_Contains(Municipio.geom, Alerta.geom),
        )
        .where(Alerta.id == alerta_id)
    )
    row = session.execute(stmt).first()
    if row is None:
        raise HTTPException(status_code=404, detail="alerta nao encontrado")
    return {
        "id": str(row.id),
        "tipo": row.tipo,
        "gerencia_id": row.gerencia_id,
        "uc_id": row.uc_id,
        "uc_nome": row.uc_nome,
        "severidade": row.severidade,
        "confianca": row.confianca,
        "possivel_falso_positivo": bool(row.possivel_falso_positivo),
        "n_focos": row.n_focos,
        "fontes": list(row.fontes_concordantes or []),
        "zona_sigla": row.zona_sigla,
        "zona_texto": row.zona_texto,
        "zona_disponivel": row.zona_disponivel,
        "mensagem": row.mensagem,
        "gerado_em": row.gerado_em.isoformat() if row.gerado_em else None,
        "lat": float(row.lat) if row.lat is not None else None,
        "lon": float(row.lon) if row.lon is not None else None,
        "municipio": row.municipio,
    }


@router.get("/alertas/{alerta_id}/entregas")
def listar_entregas_alerta(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> list[dict]:
    rows = session.execute(
        select(
            Entrega.id,
            Entrega.canal,
            Entrega.destinatario,
            Entrega.status,
            Entrega.resposta_http,
            Entrega.erro,
            Entrega.enviado_em,
        )
        .where(Entrega.alerta_id == alerta_id)
        .order_by(Entrega.enviado_em.desc())
    ).all()
    return [
        {
            "id": r.id,
            "canal": r.canal,
            "destinatario": r.destinatario,
            "status": r.status,
            "resposta_http": r.resposta_http,
            "erro": r.erro,
            "enviado_em": r.enviado_em.isoformat() if r.enviado_em else None,
        }
        for r in rows
    ]


@router.get("/frescor")
def frescor_fontes(session: Annotated[Session, Depends(get_session)]) -> list[dict]:
    rows = session.execute(
        select(
            Foco.fonte,
            func.max(Foco.acquisition_time).label("ultima_aquisicao"),
            func.count(Foco.id).label("total"),
        ).group_by(Foco.fonte)
    ).all()
    return [
        {
            "fonte": r.fonte,
            "ultima_aquisicao": r.ultima_aquisicao.isoformat() if r.ultima_aquisicao else None,
            "total": int(r.total),
        }
        for r in rows
    ]


@router.get("/fontes")
def listar_fontes(session: Annotated[Session, Depends(get_session)]) -> list[dict]:
    rows = session.execute(
        select(
            Fonte.fonte,
            Fonte.nome,
            Fonte.resolucao_m,
            Fonte.latencia_horas,
            Fonte.atribuicao_requerida,
            Fonte.licenca,
            Fonte.url,
        )
        .where(Fonte.ativo.is_(True))
        .order_by(Fonte.id)
    ).all()
    return [
        {
            "fonte": r.fonte,
            "nome": r.nome,
            "resolucao_m": r.resolucao_m,
            "latencia_horas": r.latencia_horas,
            "atribuicao_requerida": r.atribuicao_requerida,
            "licenca": r.licenca,
            "url": r.url,
        }
        for r in rows
    ]


@router.get("/ucs/geojson")
def ucs_geojson() -> dict:
    settings = get_settings()
    path = Path(settings.referencia_ucs)
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    # normaliza propriedades mínimas
    for f in data.get("features", []):
        p = f.setdefault("properties", {})
        p.setdefault("id", p.get("id"))
        p.setdefault("nome", p.get("nome_") or p.get("name"))
        p.setdefault("gerencia", p.get("gerencia") or p.get("GERENCIA"))
    return data  # noqa: RET504


@router.get("/zonas/geojson")
def zonas_geojson() -> dict:
    settings = get_settings()
    path = Path(settings.referencia_zonas)
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


@router.get("/estado/geojson")
def estado_geojson() -> dict:
    settings = get_settings()
    path = Path(settings.referencia_estado)
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


@router.get("/municipios/geojson")
def municipios_geojson() -> dict:
    settings = get_settings()
    path = Path(settings.referencia_municipios)
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


@router.get("/proximidade")
def proximidade(
    session: Annotated[Session, Depends(get_session)],
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    raio_km: float = Query(5.0, ge=0.1, le=100),
    horas: int = Query(168, ge=1, le=2000),
) -> dict:
    """Análise de proximidade de uma coordenada (issue #66).

    Devolve **onde a coordenada cai** (município, UC, zonas verbatim) e o que
    está perto (focos e alertas na janela, com distância). Distâncias são
    ST_DistanceSphere  -  a posição do foco segue sendo **pixel** de sensor
    (raio_pixel_m), então a distância declarada carrega essa incerteza.
    """
    ponto = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
    limite = datetime.now(UTC) - timedelta(hours=horas)
    raio_m = raio_km * 1000.0

    linha_municipio = session.execute(
        select(Municipio.nome).where(func.ST_Contains(Municipio.geom, ponto))
    ).first()
    municipio = linha_municipio[0] if linha_municipio else None

    # UC: contida na coordenada, ou a mais próxima quando a coordenada cai fora.
    linha_uc = session.execute(
        select(
            Uc.id,
            Uc.nome,
            Uc.gerencia_id,
            func.ST_DistanceSphere(Uc.geom, ponto).label("distancia_m"),
        )
        .where(func.ST_DWithin(Uc.geom, ponto, 0.5))
        .order_by(func.ST_DistanceSphere(Uc.geom, ponto))
        .limit(1)
    ).first()
    uc = None
    if linha_uc:
        distancia_uc = float(linha_uc.distancia_m) if linha_uc.distancia_m is not None else None
        uc = {
            "id": linha_uc.id,
            "nome": linha_uc.nome,
            "gerencia_id": linha_uc.gerencia_id,
            "contida": distancia_uc == 0.0,
            "distancia_m": distancia_uc,
        }

    linhas_zona = session.execute(
        select(
            UcZona.uc_id,
            UcZona.sigla,
            UcZona.zona,
            UcZona.unidade_origem,
        ).where(func.ST_Contains(UcZona.geom, ponto))
    ).all()
    zonas = [
        {
            "uc_id": z.uc_id,
            "sigla": z.sigla,
            "zona": z.zona,
            "unidade_origem": z.unidade_origem,
        }
        for z in linhas_zona
    ]

    stmt_foco = (
        select(
            Foco.id,
            Foco.fonte,
            Foco.satelite,
            Foco.satelite_codigo,
            Foco.acquisition_time,
            Foco.confianca,
            Foco.confianca_crua,
            Foco.dia_noite,
            Foco.raio_pixel_m,
            Foco.lat,
            Foco.lon,
            func.ST_DistanceSphere(Foco.geom, ponto).label("distancia_m"),
        )
        .where(Foco.acquisition_time >= limite)
        .order_by(func.ST_DistanceSphere(Foco.geom, ponto))
        .limit(20)
    )
    focos = [
        {
            "id": f.id,
            "fonte": f.fonte,
            "satelite": f.satelite,
            "satelite_codigo": f.satelite_codigo,
            "acquisition_time": f.acquisition_time.isoformat() if f.acquisition_time else None,
            "confianca": f.confianca,
            "confianca_crua": f.confianca_crua,
            "dia_noite": f.dia_noite,
            "raio_pixel_m": f.raio_pixel_m,
            "lat": float(f.lat),
            "lon": float(f.lon),
            "distancia_m": float(f.distancia_m) if f.distancia_m is not None else None,
        }
        for f in session.execute(stmt_foco).all()
        if f.distancia_m is not None and float(f.distancia_m) <= raio_m
    ]

    stmt_alerta = (
        select(
            Alerta.id,
            Alerta.tipo,
            Alerta.severidade,
            Alerta.confianca,
            Alerta.possivel_falso_positivo,
            Alerta.n_focos,
            Alerta.fontes_concordantes,
            Alerta.uc_nome,
            Alerta.gerado_em,
            func.ST_Y(Alerta.geom).label("lat"),
            func.ST_X(Alerta.geom).label("lon"),
            func.ST_DistanceSphere(Alerta.geom, ponto).label("distancia_m"),
        )
        .where(Alerta.gerado_em >= limite)
        .order_by(func.ST_DistanceSphere(Alerta.geom, ponto))
        .limit(20)
    )
    alertas = [
        {
            "id": str(a.id),
            "tipo": a.tipo,
            "severidade": a.severidade,
            "confianca": a.confianca,
            "possivel_falso_positivo": bool(a.possivel_falso_positivo),
            "n_focos": a.n_focos,
            "fontes": list(a.fontes_concordantes or []),
            "uc_nome": a.uc_nome,
            "gerado_em": a.gerado_em.isoformat() if a.gerado_em else None,
            "lat": float(a.lat) if a.lat is not None else None,
            "lon": float(a.lon) if a.lon is not None else None,
            "distancia_m": float(a.distancia_m) if a.distancia_m is not None else None,
        }
        for a in session.execute(stmt_alerta).all()
        if a.distancia_m is not None and float(a.distancia_m) <= raio_m
    ]

    return {
        "coordenada": {"lat": lat, "lon": lon},
        "raio_km": raio_km,
        "horas": horas,
        "municipio": municipio,
        "uc": uc,
        "zonas": zonas,
        "focos": focos,
        "alertas": alertas,
    }


@router.get("/cpas")
def listar_cpas(session: Annotated[Session, Depends(get_session)]) -> list[dict]:
    settings = get_settings()
    return listar_cpas_resumo(session, Path(settings.referencia_cpas))


@router.get("/cpas/geojson")
def cpas_geojson(session: Annotated[Session, Depends(get_session)]) -> dict:
    settings = get_settings()
    return carregar_cpas_geojson(session, Path(settings.referencia_cpas))


@router.get("/risco/modelo")
def risco_modelo() -> dict:
    settings = get_settings()
    card = carregar_model_card(Path(settings.frente_a_model_card))
    if card is None:
        raise HTTPException(status_code=404, detail="model card Frente A nao encontrado")
    return obter_resumo_frente_a(card)


@router.get("/risco/ucs/{uc_id}")
def risco_drivers_uc(uc_id: int) -> dict:
    settings = get_settings()
    card = carregar_model_card(Path(settings.frente_a_model_card))
    if card is None:
        raise HTTPException(status_code=404, detail="model card Frente A nao encontrado")
    return obter_drivers_uc(card, uc_id)


@router.post("/propagacao/simular")
def simular_propagacao(req: SimulacaoPropagacaoRequest) -> dict:
    params = ParametrosPropagacao(
        vento_ms=req.vento_ms,
        vento_origem_deg=req.vento_origem_deg,
        taxa_base_kmh=req.taxa_base_kmh,
        frp_mw=req.frp_mw,
    )
    ucs = carregar_ucs_referencia()
    horizontes = projetar_propagacao(
        lat=req.lat,
        lon=req.lon,
        horizontes_horas=req.horizontes_horas,
        params=params,
        ucs_geoms=ucs,
    )
    fc = horizontes_para_geojson(horizontes, params, req.lat, req.lon)
    return {
        "origem": {"lat": req.lat, "lon": req.lon},
        "vento": {
            "velocidade_ms": params.vento_ms,
            "direcao_origem_deg": params.vento_origem_deg,
            "azimute_propagacao_deg": params.azimute_propagacao_deg,
        },
        "horizontes": [
            {
                "horas": h.horas,
                "dist_frontal_km": h.dist_frontal_km,
                "dist_traseira_km": h.dist_traseira_km,
                "largura_max_km": h.largura_max_km,
                "area_ha": h.area_ha,
                "atinge_uc": h.atinge_uc,
                "uc_id": h.uc_id,
                "uc_nome": h.uc_nome,
            }
            for h in horizontes
        ],
        "geojson": fc,
    }


@router.get("/alertas/{alerta_id}/propagacao")
def alerta_propagacao(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
    vento_ms: float = Query(3.5, ge=0.0, le=50.0),
    vento_origem_deg: float = Query(90.0, ge=0.0, le=360.0),
) -> dict:
    stmt = select(
        Alerta.id,
        Alerta.n_focos,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
    ).where(Alerta.id == alerta_id)
    row = session.execute(stmt).first()
    if row is None or row.lat is None or row.lon is None:
        raise HTTPException(status_code=404, detail="alerta ou coordenadas nao encontrados")

    req = SimulacaoPropagacaoRequest(
        lat=float(row.lat),
        lon=float(row.lon),
        vento_ms=vento_ms,
        vento_origem_deg=vento_origem_deg,
        frp_mw=float(row.n_focos or 1) * 20.0,
    )
    return simular_propagacao(req)


@router.get("/propagacao/ativas")
def listar_propagacoes_ativas(
    session: Annotated[Session, Depends(get_session)],
    horas: int = Query(48, ge=1, le=168),
) -> dict:
    limite = datetime.now(UTC) - timedelta(hours=horas)
    stmt = (
        select(
            Alerta.id,
            Alerta.uc_nome,
            Alerta.severidade,
            Alerta.n_focos,
            func.ST_Y(Alerta.geom).label("lat"),
            func.ST_X(Alerta.geom).label("lon"),
        )
        .where(Alerta.gerado_em >= limite)
        .where(Alerta.tipo.in_(["PROPAGACAO", "FOCO_PROXIMO_UC"]))
    )
    rows = session.execute(stmt).all()
    ucs = carregar_ucs_referencia()
    features: list[dict] = []

    for r in rows:
        if r.lat is None or r.lon is None:
            continue
        params = ParametrosPropagacao(
            vento_ms=4.0,
            vento_origem_deg=90.0,
            frp_mw=float(r.n_focos or 1) * 20.0,
        )
        horizontes = projetar_propagacao(
            lat=float(r.lat),
            lon=float(r.lon),
            horizontes_horas=[6, 12, 24],
            params=params,
            ucs_geoms=ucs,
        )
        fc = horizontes_para_geojson(horizontes, params, float(r.lat), float(r.lon))
        for feat in fc.get("features", []):
            feat["properties"]["alerta_id"] = str(r.id)
            feat["properties"]["uc_nome"] = r.uc_nome
            feat["properties"]["severidade"] = r.severidade
            features.append(feat)

    return {
        "type": "FeatureCollection",
        "features": features,
    }


@router.post("/dnbr/avaliar")
def avaliar_dnbr(
    req: RequisicaoDnbr,
    _: Annotated[None, Depends(limitar_taxa("dnbr", "limite_dnbr_por_minuto"))],
) -> dict:
    res = confirmar_area_queimada(
        lat=req.lat,
        lon=req.lon,
        data_foco=req.data_foco,
        raio_buffer_m=req.raio_buffer_m,
        janela_pre_dias=req.janela_pre_dias,
        janela_pos_dias=req.janela_pos_dias,
    )
    return res.to_dict()


@router.get("/alertas/{alerta_id}/dnbr")
def alerta_dnbr(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
    raio_buffer_m: float = Query(3000.0, ge=500.0, le=20000.0),
) -> dict:
    stmt = select(
        Alerta.id,
        Alerta.uc_nome,
        Alerta.zona_sigla,
        Alerta.zona_texto,
        Alerta.gerado_em,
        Alerta.n_focos,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
    ).where(Alerta.id == alerta_id)
    row = session.execute(stmt).first()
    if row is None or row.lat is None or row.lon is None:
        raise HTTPException(status_code=404, detail="alerta ou coordenadas nao encontrados")

    data_foco = (
        row.gerado_em.strftime("%Y-%m-%d")
        if hasattr(row.gerado_em, "strftime")
        else datetime.now(UTC).strftime("%Y-%m-%d")
    )
    zona_str = (
        f"{row.zona_sigla or ''} {row.zona_texto or ''}".strip()
        if (row.zona_sigla or row.zona_texto)
        else None
    )

    res = confirmar_area_queimada(
        lat=float(row.lat),
        lon=float(row.lon),
        data_foco=data_foco,
        raio_buffer_m=raio_buffer_m,
        area_estimada_ha=float(row.n_focos or 1) * 15.0,
        uc_nome=row.uc_nome,
        zona_verbatim=zona_str,
    )
    return res.to_dict()


@router.get("/dnbr/resumo")
def dnbr_resumo_lote(
    session: Annotated[Session, Depends(get_session)],
    ids: str = Query(..., min_length=1, max_length=800),
    raio_buffer_m: float = Query(3000.0, ge=500.0, le=20000.0),
) -> list[dict]:
    """Resumo dNBR para um lote de alertas (exportação em lote, #65).

    Mesmos parâmetros do endpoint individual; cada avaliação é computada na
    hora (GEE quando configurado, fallback analítico caso contrário) e vem
    com a `origem` declarada (D-010). Ids pedidos e não encontrados são
    devolvidos com `dnbr: null`  -  ausência declarada, nunca silêncio.
    """
    id_lista = [s.strip() for s in ids.split(",") if s.strip()][:50]
    if not id_lista:
        return []

    stmt = select(
        Alerta.id,
        Alerta.uc_nome,
        Alerta.zona_sigla,
        Alerta.zona_texto,
        Alerta.n_focos,
        Alerta.gerado_em,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
    ).where(Alerta.id.in_(id_lista))
    linhas = {str(r.id): r for r in session.execute(stmt).all()}

    saida: list[dict] = []
    for id_alerta in id_lista:
        row = linhas.get(id_alerta)
        if row is None or row.lat is None or row.lon is None:
            saida.append({"alerta_id": id_alerta, "dnbr": None})
            continue
        data_foco = (
            row.gerado_em.strftime("%Y-%m-%d")
            if hasattr(row.gerado_em, "strftime")
            else datetime.now(UTC).strftime("%Y-%m-%d")
        )
        zona_str = (
            f"{row.zona_sigla or ''} {row.zona_texto or ''}".strip()
            if (row.zona_sigla or row.zona_texto)
            else None
        )
        res = confirmar_area_queimada(
            lat=float(row.lat),
            lon=float(row.lon),
            data_foco=data_foco,
            raio_buffer_m=raio_buffer_m,
            area_estimada_ha=float(row.n_focos or 1) * 15.0,
            uc_nome=row.uc_nome,
            zona_verbatim=zona_str,
        )
        s = res.severidade
        saida.append(
            {
                "alerta_id": str(row.id),
                "dnbr": {
                    "origem": res.origem,
                    "satelite": res.satelite,
                    "data_pre": res.data_pre,
                    "data_pos": res.data_pos,
                    "raio_buffer_m": res.raio_buffer_m,
                    "area_avaliada_ha": res.area_avaliada_ha,
                    "total_queimado_ha": s.total_queimado_ha,
                    "severidade_predominante": s.severidade_predominante,
                    "dnbr_max": s.dnbr_max,
                    "alta_ha": s.alta_ha,
                    "moderada_alta_ha": s.moderada_alta_ha,
                },
            }
        )
    return saida


@router.get("/alertas/{alerta_id}/dnbr/relatorio", response_class=PlainTextResponse)
def alerta_dnbr_relatorio(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
    raio_buffer_m: float = Query(3000.0, ge=500.0, le=20000.0),
) -> str:
    res_dict = alerta_dnbr(alerta_id=alerta_id, session=session, raio_buffer_m=raio_buffer_m)
    return str(res_dict.get("relatorio_texto") or "")
