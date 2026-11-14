"""Rotas de dados: UCs, focos e alertas (F3/F5)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Alerta, Foco, Uc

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
    limite: int = Query(500, ge=1, le=5000),
) -> list[dict]:
    rows = session.execute(
        select(
            Foco.id,
            Foco.fonte,
            Foco.lat,
            Foco.lon,
            Foco.acquisition_time,
            Foco.confianca,
            Foco.frp_mw,
            Foco.raio_pixel_m,
        )
        .order_by(Foco.acquisition_time.desc())
        .limit(limite)
    ).all()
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


@router.get("/alertas")
def listar_alertas(
    session: Annotated[Session, Depends(get_session)],
    gerencia: str | None = None,
    tipo: str | None = None,
    severidade: str | None = None,
    horas: int = Query(168, ge=1, le=2000),
) -> list[dict]:
    limite = datetime.now(UTC) - timedelta(hours=horas)
    stmt = select(
        Alerta.id,
        Alerta.tipo,
        Alerta.gerencia_id,
        Alerta.uc_id,
        Alerta.uc_nome,
        Alerta.severidade,
        Alerta.confianca,
        Alerta.n_focos,
        Alerta.fontes_concordantes,
        Alerta.zona_sigla,
        Alerta.zona_texto,
        Alerta.zona_disponivel,
        Alerta.gerado_em,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
    ).where(Alerta.gerado_em >= limite)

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
            "n_focos": r.n_focos,
            "fontes": list(r.fontes_concordantes or []),
            "zona_sigla": r.zona_sigla,
            "zona_texto": r.zona_texto,
            "zona_disponivel": r.zona_disponivel,
            "gerado_em": r.gerado_em.isoformat() if r.gerado_em else None,
            "lat": float(r.lat) if r.lat is not None else None,
            "lon": float(r.lon) if r.lon is not None else None,
        }
        for r in rows
    ]


@router.get("/alertas/{alerta_id}")
def obter_alerta(
    alerta_id: str,
    session: Annotated[Session, Depends(get_session)],
) -> dict:
    stmt = select(
        Alerta.id,
        Alerta.tipo,
        Alerta.gerencia_id,
        Alerta.uc_id,
        Alerta.uc_nome,
        Alerta.severidade,
        Alerta.confianca,
        Alerta.n_focos,
        Alerta.fontes_concordantes,
        Alerta.zona_sigla,
        Alerta.zona_texto,
        Alerta.zona_disponivel,
        Alerta.mensagem,
        Alerta.gerado_em,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
    ).where(Alerta.id == alerta_id)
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
        "n_focos": row.n_focos,
        "fontes": list(row.fontes_concordantes or []),
        "zona_sigla": row.zona_sigla,
        "zona_texto": row.zona_texto,
        "zona_disponivel": row.zona_disponivel,
        "mensagem": row.mensagem,
        "gerado_em": row.gerado_em.isoformat() if row.gerado_em else None,
        "lat": float(row.lat) if row.lat is not None else None,
        "lon": float(row.lon) if row.lon is not None else None,
    }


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
