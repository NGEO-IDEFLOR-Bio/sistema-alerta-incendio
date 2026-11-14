"""Seed de focos de demonstração (dev). Pontos dispersos dentro da UC."""

from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from geoalchemy2.shape import from_shape
from shapely.geometry import Point, shape

from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Foco

random.seed(42)
SETTINGS = get_settings()
UCS_PATH = SETTINGS.referencia_ucs

engine = build_engine()
factory = build_session_factory(engine)
session = factory()

session.query(Foco).delete()
session.commit()

with UCS_PATH.open(encoding="utf-8") as fh:
    gj = json.load(fh)

n = 0
for feat in gj["features"][:6]:
    geom = shape(feat["geometry"])
    minx, miny, maxx, maxy = geom.bounds
    tentativas = 0
    inseridos = 0
    while inseridos < 5 and tentativas < 1000:
        tentativas += 1
        x = random.uniform(minx, maxx)
        y = random.uniform(miny, maxy)
        pt = Point(x, y)
        if not geom.contains(pt):
            continue
        foco = Foco(
            fonte="FIRMS_VIIRS",
            produto="VIIRS_NOAA20_NRT",
            sensor="VIIRS",
            satelite="N20",
            satelite_codigo="N20",
            versao_produto="v1",
            acquisition_time=datetime.now(timezone.utc),
            lat=float(pt.y),
            lon=float(pt.x),
            geom=from_shape(pt, srid=4326),
            bright_ti_k=320.0,
            bright_ti_banda="I4",
            frp_mw=5.5,
            confianca="n",
            confianca_crua="n",
            dia_noite="D",
            raio_pixel_m=375.0,
            posicao_terreno_corrigida=True,
            raw={},
        )
        session.add(foco)
        inseridos += 1
        n += 1

session.commit()
session.close()
print("focos demo inseridos:", n)
