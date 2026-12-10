"""Orquestração do pipeline: coleta isolada -> dedup/clustering -> regras -> PostGIS -> entrega."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from geoalchemy2.shape import from_shape
from shapely.geometry import MultiPoint, Point
from sqlalchemy import text
from sqlalchemy.orm import Session

from ngeo.adapters.base import AdapterError, FocoCanonico
from ngeo.adapters.firms import FirmsAdapter
from ngeo.adapters.goes_abi import GoesAbiAdapter
from ngeo.adapters.inpe import InpeAdapter
from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Alerta, ConfigAlerta, Entrega, EventoFogo, Foco, FocoGrupo, ParametroDedup
from ngeo.services.dedup import agrupar_focos
from ngeo.services.delivery import criar_registro_padrao, entregar_alerta, renderizar_alerta
from ngeo.services.nowcast import avaliar_alerta_propagacao, estimar_parametros_locais
from ngeo.services.rules import (
    carregar_regra_config,
    possivel_falso_positivo,
    severidade_por_n_focos,
)

logger = logging.getLogger(__name__)


def coletar_firms_viirs() -> list[FocoCanonico]:
    settings = get_settings()
    return FirmsAdapter(
        map_key=settings.firms_api_key,
        source="VIIRS_NOAA20_NRT",
        bbox=settings.firms_bbox,
        day_range=2,
    ).fetch()


def coletar_firms_modis() -> list[FocoCanonico]:
    settings = get_settings()
    return FirmsAdapter(
        map_key=settings.firms_api_key,
        source="MODIS_NRT",
        bbox=settings.firms_bbox,
        day_range=2,
    ).fetch()


def coletar_inpe() -> list[FocoCanonico]:
    return InpeAdapter(date=datetime.now(UTC).date().isoformat()).fetch()


def coletar_goes() -> list[FocoCanonico]:
    return GoesAbiAdapter(date=datetime.now(UTC).date()).fetch()


def coletar_fontes(
    incluir_goes: bool = True,
) -> tuple[list[FocoCanonico], dict[str, int | str]]:
    """Executa todos os coletores de forma isolada: falha de um não derruba os demais."""
    coletores = [
        ("FIRMS VIIRS", coletar_firms_viirs),
        ("FIRMS MODIS", coletar_firms_modis),
        ("INPE Queimadas", coletar_inpe),
    ]
    if incluir_goes:
        coletores.append(("GOES-16 ABI", coletar_goes))

    focos: list[FocoCanonico] = []
    status_fontes: dict[str, int | str] = {}
    for nome, fn in coletores:
        try:
            lote = fn()
            status_fontes[nome] = len(lote)
            focos.extend(lote)
            logger.info("%s: %d focos", nome, len(lote))
        except AdapterError as exc:
            status_fontes[nome] = f"erro: {exc}"
            logger.warning("%s falhou: %s", nome, exc)
        except Exception as exc:  # noqa: BLE001
            status_fontes[nome] = f"erro: {type(exc).__name__}: {exc}"
            logger.warning("%s erro inesperado: %s", nome, exc)
    return focos, status_fontes


def _chave_foco(fc: FocoCanonico) -> tuple[str, str, float, float]:
    return (
        fc.fonte,
        fc.acquisition_time.astimezone(UTC).isoformat(),
        round(fc.lat, 5),
        round(fc.lon, 5),
    )


def _filtrar_novos(session: Session, focos: list[FocoCanonico]) -> list[FocoCanonico]:
    existentes_rows = session.execute(
        text("SELECT fonte, acquisition_time, lat, lon FROM focos")
    ).all()
    existentes = {
        (
            row[0],
            row[1].astimezone(UTC).isoformat() if row[1].tzinfo else row[1].isoformat(),
            round(float(row[2]), 5),
            round(float(row[3]), 5),
        )
        for row in existentes_rows
    }
    return [fc for fc in focos if _chave_foco(fc) not in existentes]


def _janela_dedup(session: Session, padrao_horas: float = 6.0) -> float:
    """Janela temporal do dedup (D-013) lida de ``parametros_dedup``.

    Chave ``janela_horas``; valor calibrado empiricamente (#32). Tabela vazia
    ou ilegível devolve o padrão de 6,0 h  -  o pipeline nunca morre por config.
    """
    try:
        row = (
            session.query(ParametroDedup.valor)
            .filter(ParametroDedup.chave == "janela_horas")
            .first()
        )
    except Exception:  # noqa: BLE001 - config morta não pode derrubar o pipeline
        return padrao_horas
    if row is None or row[0] is None:
        return padrao_horas
    return float(row[0])


def persistir_pipeline(
    focos_canonicos: list[FocoCanonico],
    buffer_m: float = 5000.0,
    entregar: bool = False,
    limpar_anterior: bool = False,
    session: Session | None = None,
) -> dict[str, int]:
    """Agrupa, avalia regras contra UCs/zonas, persiste em PostGIS e dispara entregas."""
    resumo = {
        "leituras_recebidas": len(focos_canonicos),
        "leituras_novas": 0,
        "grupos_criados": 0,
        "eventos_criados": 0,
        "alertas_criados": 0,
        "entregas_registradas": 0,
    }
    if not focos_canonicos:
        return resumo

    own_session = session is None
    if own_session:
        engine = build_engine()
        factory = build_session_factory(engine)
        session = factory()

    assert session is not None
    try:
        if limpar_anterior:
            session.execute(text("DELETE FROM entregas"))
            session.execute(text("DELETE FROM alertas"))
            session.execute(text("DELETE FROM eventos_fogo"))
            session.execute(text("UPDATE focos SET grupo_id = NULL"))
            session.execute(text("DELETE FROM focos_grupos"))
            session.execute(text("DELETE FROM focos"))
            session.commit()
            novos_focos = focos_canonicos
        else:
            novos_focos = _filtrar_novos(session, focos_canonicos)

        resumo["leituras_novas"] = len(novos_focos)
        if not novos_focos:
            return resumo

        configs = session.query(ConfigAlerta).all()
        max_buffer = max(
            [buffer_m, 30000.0]
            + [float(c.buffer_m) for c in configs if c.ativo and c.buffer_m is not None]
        )

        grupos = agrupar_focos(novos_focos, janela_horas=_janela_dedup(session))
        resumo["grupos_criados"] = len(grupos)
        registro_canais = criar_registro_padrao() if entregar else None

        for grupo_focos in grupos:
            lats = [f.lat for f in grupo_focos]
            lons = [f.lon for f in grupo_focos]
            c_lat = sum(lats) / len(lats)
            c_lon = sum(lons) / len(lons)
            sensores = sorted({f.fonte for f in grupo_focos})
            horas = [f.acquisition_time for f in grupo_focos]
            frps = [f.frp_mw for f in grupo_focos if f.frp_mw is not None]

            fg = FocoGrupo(
                geom=from_shape(Point(c_lon, c_lat), srid=4326),
                n_leituras=len(grupo_focos),
                sensores=sensores,
                primeira_hora=min(horas),
                ultima_hora=max(horas),
                frp_max=max(frps) if frps else None,
                frp_acumulado=sum(frps) if frps else None,
                confianca=grupo_focos[0].confianca,
            )
            session.add(fg)
            session.flush()

            for fc in grupo_focos:
                session.add(
                    Foco(
                        fonte=fc.fonte,
                        produto=fc.produto,
                        sensor=fc.sensor,
                        satelite=fc.satelite,
                        satelite_codigo=fc.satelite_codigo,
                        versao_produto=fc.versao_produto,
                        acquisition_time=fc.acquisition_time,
                        lat=fc.lat,
                        lon=fc.lon,
                        geom=from_shape(Point(fc.lon, fc.lat), srid=4326),
                        bright_ti_k=fc.bright_ti_k,
                        bright_ti_banda=fc.bright_ti_banda,
                        bright_ti2_k=fc.bright_ti2_k,
                        bright_ti2_banda=fc.bright_ti2_banda,
                        frp_mw=fc.frp_mw,
                        confianca=fc.confianca,
                        confianca_crua=fc.confianca_crua,
                        dia_noite=fc.dia_noite,
                        scan_angle=fc.scan_angle,
                        track_angle=fc.track_angle,
                        raio_pixel_m=fc.raio_pixel_m,
                        posicao_terreno_corrigida=fc.posicao_terreno_corrigida,
                        grupo_id=fg.id,
                        raw=fc.raw,
                    )
                )

            pt_wkt = f"SRID=4326;POINT({c_lon} {c_lat})"
            uc_hit = session.execute(
                text(
                    """
                    SELECT id, nome, gerencia_id,
                           ST_Intersects(geom, ST_GeomFromEWKT(:pt)) AS dentro,
                           ST_Distance(geom::geography, ST_GeomFromEWKT(:pt)::geography) AS dist_m,
                           ST_AsGeoJSON(geom) AS geom_json
                    FROM ucs
                    WHERE ST_DWithin(geom::geography, ST_GeomFromEWKT(:pt)::geography, :buf)
                    ORDER BY dentro DESC, dist_m ASC
                    LIMIT 1
                    """
                ),
                {"pt": pt_wkt, "buf": max_buffer},
            ).first()

            if uc_hit is not None:
                uc_id, uc_nome, gerencia_id, dentro, dist_m, geom_json = uc_hit
                regra = carregar_regra_config(configs, uc_id=uc_id)
                n_f = len(grupo_focos)
                noturno = any(f.dia_noite == "N" for f in grupo_focos)
                frp_acumulado = sum(frps) if frps else None
                tempo_impacto_h = None

                if dentro:
                    tipo = "FOCO_EM_UC"
                    sev = severidade_por_n_focos(n_f)
                else:
                    # Avalia Frente B (nowcast de propagação com vento local)
                    params_prop = estimar_parametros_locais(c_lat, c_lon, frp_mw=frp_acumulado)
                    uc_geom_dict = {
                        "id": uc_id,
                        "nome": uc_nome,
                        "geom": json.loads(geom_json) if geom_json else None,
                    }
                    alerta_prop = avaliar_alerta_propagacao(
                        c_lat, c_lon, [uc_geom_dict], params=params_prop
                    )
                    if alerta_prop is not None:
                        tipo = "PROPAGACAO"
                        sev = alerta_prop["severidade"]
                        tempo_impacto_h = alerta_prop["tempo_impacto_horas"]
                    elif float(dist_m) <= regra.buffer_m:
                        tipo = "FOCO_PROXIMO_UC"
                        sev = severidade_por_n_focos(n_f)
                    else:
                        continue

                zona_hit = session.execute(
                    text(
                        """
                        SELECT sigla, zona
                        FROM ucs_zonas
                        WHERE uc_id = :uc_id AND geom IS NOT NULL
                          AND ST_Intersects(geom, ST_GeomFromEWKT(:pt))
                        LIMIT 1
                        """
                    ),
                    {"uc_id": uc_id, "pt": pt_wkt},
                ).first()

                bbox_geom = (
                    MultiPoint([(f.lon, f.lat) for f in grupo_focos]).envelope
                    if len(grupo_focos) >= 3
                    else None
                )
                ev = EventoFogo(
                    geom_centro=from_shape(Point(c_lon, c_lat), srid=4326),
                    bbox=from_shape(bbox_geom, srid=4326)
                    if bbox_geom and bbox_geom.geom_type == "Polygon"
                    else None,
                    n_focos=n_f,
                    n_leituras=n_f,
                    fontes=sensores,
                    sensores=sensores,
                    primeira_hora=min(horas),
                    ultima_hora=max(horas),
                    frp_max=max(frps) if frps else None,
                    frp_acumulado=frp_acumulado,
                    uc_id=uc_id,
                    distancia_uc_m=float(dist_m),
                )
                session.add(ev)
                session.flush()
                resumo["eventos_criados"] += 1

                fp = possivel_falso_positivo(n_f, len(sensores), noturno)
                conf = grupo_focos[0].confianca or "nominal"
                zona_sigla = zona_hit[0] if zona_hit else None
                zona_texto = zona_hit[1] if zona_hit else None
                alerta_id = uuid.uuid4()

                payload_alerta: dict[str, Any] = {
                    "id": str(alerta_id),
                    "uc_nome": uc_nome,
                    "tipo": tipo,
                    "severidade": sev,
                    "confianca": conf,
                    "possivel_falso_positivo": fp,
                    "n_focos": n_f,
                    "fontes_concordantes": sensores,
                    "zona_sigla": zona_sigla,
                    "zona_texto": zona_texto,
                    "zona_disponivel": zona_hit is not None,
                    "lat": c_lat,
                    "lon": c_lon,
                    "raio_pixel_m": grupo_focos[0].raio_pixel_m,
                    "gerado_em": max(horas),
                    "tempo_impacto_horas": tempo_impacto_h,
                }
                assunto, corpo = renderizar_alerta(payload_alerta)

                alerta = Alerta(
                    id=alerta_id,
                    evento_fogo_id=ev.id,
                    tipo=tipo,
                    gerencia_id=gerencia_id,
                    uc_id=uc_id,
                    uc_nome=uc_nome,
                    severidade=sev,
                    confianca=conf,
                    possivel_falso_positivo=fp,
                    n_focos=n_f,
                    fontes_concordantes=sensores,
                    zona_sigla=zona_sigla,
                    zona_texto=zona_texto,
                    zona_disponivel=zona_hit is not None,
                    regra_id=tipo,
                    titulo=assunto,
                    mensagem=corpo,
                    geom=from_shape(Point(c_lon, c_lat), srid=4326),
                    janela_ini=min(horas),
                    janela_fim=max(horas),
                    gerado_em=max(horas),
                )
                session.add(alerta)
                resumo["alertas_criados"] += 1

                if entregar and registro_canais is not None and regra.destinatarios:
                    resultados = entregar_alerta(
                        payload_alerta,
                        list(regra.canais),
                        list(regra.destinatarios),
                        registro_canais,
                    )
                    for r in resultados:
                        session.add(
                            Entrega(
                                alerta_id=alerta_id,
                                canal=r.canal,
                                destinatario=r.destinatario,
                                status=r.status,
                                erro=r.erro,
                                enviado_em=datetime.now(UTC) if r.status == "enviado" else None,
                            )
                        )
                        resumo["entregas_registradas"] += 1

        session.commit()
        return resumo
    finally:
        if own_session:
            session.close()
