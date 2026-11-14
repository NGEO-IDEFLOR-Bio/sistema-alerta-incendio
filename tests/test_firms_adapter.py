"""Testes do adapter FIRMS  -  sem rede (fixture gravada)."""

from __future__ import annotations

from datetime import UTC
from pathlib import Path

import pytest
from ngeo.adapters.base import AdapterError
from ngeo.adapters.firms import FirmsAdapter

FIXTURE = Path(__file__).parent / "fixtures" / "firms_viirs_noaa20_nrt_2026-10-19.csv"


def _load() -> bytes:
    return FIXTURE.read_bytes()


def test_parse_fixture_retorna_6_focos():
    adapter = FirmsAdapter(map_key="dummy", source="VIIRS_NOAA20_NRT")
    focos = adapter.parse_payload(_load())
    assert len(focos) == 6


def test_campos_canonicos_viirs():
    adapter = FirmsAdapter(map_key="dummy", source="VIIRS_NOAA20_NRT")
    focos = adapter.parse_payload(_load())
    f = focos[0]
    assert f.fonte == "FIRMS_VIIRS"
    assert f.produto == "VIIRS_NOAA20_NRT"
    assert f.sensor == "VIIRS"
    assert f.satelite == "NOAA-20"
    assert f.satelite_codigo == "N20"
    assert f.versao_produto == "2.0NRT"
    assert f.raio_pixel_m == 375.0
    assert f.posicao_terreno_corrigida is True
    assert f.bright_ti_banda == "TI4"
    assert f.bright_ti2_banda == "TI5"
    assert f.bright_ti_k == pytest.approx(314.39)
    assert f.bright_ti2_k == pytest.approx(278.77)
    assert f.frp_mw == pytest.approx(3.19)
    assert f.scan_angle == pytest.approx(0.55)
    assert f.track_angle == pytest.approx(0.68)
    assert f.dia_noite == "N"
    assert f.confianca_crua == "n"
    assert f.confianca == "nominal"


def test_acquisition_time_sem_zero_a_esquerda():
    adapter = FirmsAdapter(map_key="dummy", source="VIIRS_NOAA20_NRT")
    focos = adapter.parse_payload(_load())
    # primeira linha: acq_time=353 -> 03:53 UTC
    assert focos[0].acquisition_time.hour == 3
    assert focos[0].acquisition_time.minute == 53
    assert focos[0].acquisition_time.tzinfo == UTC
    # linha com 1633 -> 16:33
    assert focos[2].acquisition_time.hour == 16
    assert focos[2].acquisition_time.minute == 33


def test_confianca_normalizada():
    adapter = FirmsAdapter(map_key="dummy", source="VIIRS_NOAA20_NRT")
    focos = adapter.parse_payload(_load())
    confs = {f.confianca_crua: f.confianca for f in focos}
    assert confs["h"] == "high"
    assert confs["l"] == "low"
    assert confs["n"] == "nominal"


def test_raw_preservado():
    adapter = FirmsAdapter(map_key="dummy", source="VIIRS_NOAA20_NRT")
    focos = adapter.parse_payload(_load())
    assert "latitude" in focos[0].raw
    assert focos[0].raw["satellite"] == "N20"


def test_map_key_ausente_levanta():
    import os

    env_backup = {k: os.environ.pop(k, None) for k in ("FIRMS_API_KEY", "FIRMS_MAP_KEY")}
    try:
        with pytest.raises(AdapterError):
            FirmsAdapter(map_key=None, source="VIIRS_NOAA20_NRT")
    finally:
        for k, v in env_backup.items():
            if v is not None:
                os.environ[k] = v
