"""Seed de alertas de demonstração (dev)  -  não é dado de produção."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))
from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Alerta

SETTINGS = get_settings()
UCS_PATH = SETTINGS.referencia_ucs

engine = build_engine()
factory = build_session_factory(engine)
session = factory()

ucs = session.execute(text("SELECT id, nome, gerencia_id FROM ucs ORDER BY id LIMIT 6")).all()

with UCS_PATH.open(encoding="utf-8") as fh:
    gj = json.load(fh)
by_id = {f["properties"].get("id"): f for f in gj["features"]}

import uuid

for uc_id, uc_nome, gerencia_id in ucs:
    feat = by_id.get(uc_id)
    if not feat:
        continue
    geom = shape(feat["geometry"])
    c = geom.centroid
    alerta = Alerta(
        id=uuid.uuid4(),
        evento_fogo_id=None,
        tipo="FOCO_EM_UC",
        gerencia_id=gerencia_id,
        uc_id=uc_id,
        uc_nome=uc_nome,
        severidade="alta",
        confianca="media",
        possivel_falso_positivo=False,
        n_focos=3,
        fontes_concordantes=["FIRMS_VIIRS"],
        zona_sigla="ZA",
        zona_texto="Zona de amortecimento",
        zona_disponivel=True,
        regra_id="FOCO_EM_UC",
        titulo=f"FOCO DETECTADO  -  {uc_nome}",
        mensagem="FOCO DETECTADO\nUC ........ test",
        geom=from_shape(c, srid=4326),
        janela_ini=None,
        janela_fim=None,
    )
    session.add(alerta)

session.commit()
session.close()
print("alertas demo inseridos:", len(ucs))
