from __future__ import annotations

from datetime import UTC, datetime, timedelta

from ngeo.adapters.base import FocoCanonico
from ngeo.services.dedup import agrupar_focos, haversine_m, mesmo_fogo


def _foco(lat, lon, hora, raio=375.0, fonte="FIRMS_VIIRS"):
    return FocoCanonico(
        fonte=fonte,
        produto="VIIRS_NOAA20_NRT",
        acquisition_time=hora,
        lat=lat,
        lon=lon,
        raio_pixel_m=raio,
    )


def test_haversine_zero():
    assert haversine_m(0, 0, 0, 0) == 0.0


def test_mesmo_fogo_true_quando_proximo():
    t = datetime(2026, 11, 10, 12, 0, tzinfo=UTC)
    a = _foco(-3.0, -47.0, t, raio=375.0)
    b = _foco(-3.001, -47.001, t + timedelta(minutes=30), raio=375.0)
    assert mesmo_fogo(a, b)


def test_mesmo_fogo_false_quando_longe_no_tempo():
    t = datetime(2026, 11, 10, 12, 0, tzinfo=UTC)
    a = _foco(-3.0, -47.0, t)
    b = _foco(-3.0, -47.0, t + timedelta(hours=8))
    assert not mesmo_fogo(a, b)


def test_agrupar_focos():
    t = datetime(2026, 11, 10, 12, 0, tzinfo=UTC)
    a = _foco(-3.0, -47.0, t)
    b = _foco(-3.001, -47.001, t + timedelta(minutes=10))
    c = _foco(-10.0, -50.0, t)
    grupos = agrupar_focos([a, b, c])
    assert len(grupos) == 2
    tamanhos = sorted(len(g) for g in grupos)
    assert tamanhos == [1, 2]
