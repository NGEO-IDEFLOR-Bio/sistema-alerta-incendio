"""Sincronização e consulta das áreas de CPAs vendidas (dissolvidas por UC).

Lê ``ngeo.cotas_vendidas`` (SRID 4674) do banco de origem em modo somente
leitura, aplica dissolve espacial por ``uc`` (``ST_Union``) e reprojeta para
EPSG:4326. Nenhum dado pessoal ou contratual (``beneficiario``, ``cod_car``,
``valor_*``) é importado ou exposto (#28 / D-011).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from ngeo.db.orm import CpaArea

CPAS_DISSOLVE_SQL = text("""
SELECT
    COALESCE(NULLIF(TRIM(uc), ''), 'Sem UC informada') AS uc,
    COUNT(*)::integer AS n_cotas,
    ROUND((ST_Area(ST_Union(geom)::geography) / 10000.0)::numeric, 2)::double precision AS area_ha,
    MAX(data_hora) AT TIME ZONE 'America/Belem' AS atualizado_em,
    ST_AsEWKT(ST_Multi(ST_Transform(ST_Union(geom), 4326))) AS ewkt_4326,
    ST_AsGeoJSON(ST_Multi(ST_Transform(ST_Union(geom), 4326)), 6) AS geojson_4326
FROM ngeo.cotas_vendidas
WHERE geom IS NOT NULL
GROUP BY COALESCE(NULLIF(TRIM(uc), ''), 'Sem UC informada')
ORDER BY uc
""")


def extrair_cpas_dissolvidas(source_engine: Engine) -> list[dict[str, Any]]:
    """Executa o dissolve por UC na tabela ``ngeo.cotas_vendidas`` de origem."""
    with source_engine.connect() as conn:
        rows = conn.execute(CPAS_DISSOLVE_SQL).mappings().all()
    return [dict(r) for r in rows]


def gravar_cpas_locais(target_session: Session, registros: list[dict[str, Any]]) -> int:
    """Substitui atomicamente ``cpas_areas`` no PostGIS local."""
    target_session.execute(text("DELETE FROM cpas_areas"))
    insert_sql = text("""
        INSERT INTO cpas_areas (uc, n_cotas, area_ha, atualizado_em, geom)
        VALUES (:uc, :n_cotas, :area_ha, :atualizado_em, ST_GeomFromEWKT(:ewkt_4326))
    """)
    for reg in registros:
        target_session.execute(
            insert_sql,
            {
                "uc": reg["uc"],
                "n_cotas": int(reg["n_cotas"]),
                "area_ha": float(reg["area_ha"]),
                "atualizado_em": reg.get("atualizado_em"),
                "ewkt_4326": reg["ewkt_4326"],
            },
        )
    target_session.commit()
    return len(registros)


def registros_para_geojson(registros: list[dict[str, Any]]) -> dict[str, Any]:
    """Converte registros dissolvidos em FeatureCollection GeoJSON (EPSG:4326)."""
    features = []
    for idx, reg in enumerate(registros, start=1):
        geom_raw = reg.get("geojson_4326")
        geom = json.loads(geom_raw) if isinstance(geom_raw, str) else geom_raw
        atualizado = reg.get("atualizado_em")
        if isinstance(atualizado, datetime):
            atualizado = atualizado.isoformat()
        features.append(
            {
                "type": "Feature",
                "id": reg.get("id", idx),
                "geometry": geom,
                "properties": {
                    "id": reg.get("id", idx),
                    "uc": reg["uc"],
                    "n_cotas": int(reg["n_cotas"]),
                    "area_ha": float(reg["area_ha"]),
                    "atualizado_em": atualizado,
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def exportar_cpas_geojson(registros: list[dict[str, Any]], destino: Path) -> Path:
    """Grava o FeatureCollection dissolvido em arquivo JSON."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    fc = registros_para_geojson(registros)
    destino.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    return destino


def _ler_fallback_geojson(fallback_path: Path | None) -> dict[str, Any] | None:
    if fallback_path is None or not fallback_path.exists():
        return None
    with fallback_path.open(encoding="utf-8") as fh:
        return json.load(fh)


def listar_cpas_resumo(session: Session, fallback_path: Path | None = None) -> list[dict[str, Any]]:
    """Lista áreas de CPAs sem geometria (para o modal de inscrição)."""
    stmt = select(
        CpaArea.id,
        CpaArea.uc,
        CpaArea.n_cotas,
        CpaArea.area_ha,
        CpaArea.atualizado_em,
    ).order_by(CpaArea.uc)
    rows = session.execute(stmt).all()
    if rows:
        return [
            {
                "id": r.id,
                "uc": r.uc,
                "n_cotas": r.n_cotas,
                "area_ha": r.area_ha,
                "atualizado_em": r.atualizado_em.isoformat() if r.atualizado_em else None,
            }
            for r in rows
        ]
    fb = _ler_fallback_geojson(fallback_path)
    if fb is None:
        return []
    saida = []
    for idx, feat in enumerate(fb.get("features", []), start=1):
        p = feat.get("properties") or {}
        saida.append(
            {
                "id": p.get("id", idx),
                "uc": p.get("uc", "Sem UC informada"),
                "n_cotas": int(p.get("n_cotas", 0)),
                "area_ha": float(p.get("area_ha", 0.0)),
                "atualizado_em": p.get("atualizado_em"),
            }
        )
    return saida


def carregar_cpas_geojson(session: Session, fallback_path: Path | None = None) -> dict[str, Any]:
    """Retorna FeatureCollection de ``cpas_areas`` (ou fallback em arquivo)."""
    stmt = select(
        CpaArea.id,
        CpaArea.uc,
        CpaArea.n_cotas,
        CpaArea.area_ha,
        CpaArea.atualizado_em,
        CpaArea.sincronizado_em,
        CpaArea.geom.ST_AsGeoJSON(6).label("geojson"),
    ).order_by(CpaArea.uc)
    rows = session.execute(stmt).all()
    if rows:
        features = []
        for r in rows:
            features.append(
                {
                    "type": "Feature",
                    "id": r.id,
                    "geometry": json.loads(r.geojson),
                    "properties": {
                        "id": r.id,
                        "uc": r.uc,
                        "n_cotas": r.n_cotas,
                        "area_ha": r.area_ha,
                        "atualizado_em": r.atualizado_em.isoformat() if r.atualizado_em else None,
                        "sincronizado_em": (
                            r.sincronizado_em.isoformat() if r.sincronizado_em else None
                        ),
                    },
                }
            )
        return {"type": "FeatureCollection", "features": features}
    fb = _ler_fallback_geojson(fallback_path)
    return fb if fb is not None else {"type": "FeatureCollection", "features": []}
