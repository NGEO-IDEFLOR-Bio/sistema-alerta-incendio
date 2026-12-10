from __future__ import annotations

import math
import random
from datetime import UTC, datetime, timedelta

from ngeo.adapters.base import FocoCanonico
from ngeo.services.dedup import (
    CELULA_GRAUS,
    agrupar_focos,
    agrupar_focos_bruto,
    haversine_m,
    mesmo_fogo,
)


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


def _canonical(grupos):
    """Forma canônica para comparar partições: chave por membro ordenado."""
    return sorted(
        tuple(sorted((round(f.lat, 6), round(f.lon, 6), f.acquisition_time.isoformat()) for f in g))
        for g in grupos
    )


def test_agrupar_focos_igual_algoritmo_bruto_lote_realista():
    """Paridade (#55): índice espacial/temporal devolve a MESMA partição do O(n²)."""
    rng = random.Random(20261209)
    base = datetime(2026, 12, 9, 3, 0, tzinfo=UTC)
    focos: list[FocoCanonico] = []
    # 12 focos ativos com dispersão típica de VIIRS/MODIS/GOES ao redor de cada fogo
    for _ in range(12):
        lat0, lon0 = rng.uniform(-9.5, -2.0), rng.uniform(-54.0, -47.0)
        t0 = base + timedelta(hours=rng.uniform(0, 24))
        raio = rng.choice([375.0, 1000.0, 2000.0])
        for _ in range(12):
            focos.append(
                _foco(
                    lat0 + rng.uniform(-0.05, 0.05),
                    lon0 + rng.uniform(-0.05, 0.05),
                    t0 + timedelta(hours=rng.uniform(-7, 7)),
                    raio=raio,
                    fonte=rng.choice(["FIRMS_VIIRS", "FIRMS_MODIS", "GOES_ABI", "INPE"]),
                )
            )
    # ruído espalhado pelo Pará (pares que NÃO devem agrupar)
    for _ in range(200):
        focos.append(
            _foco(
                rng.uniform(-9.5, -2.0),
                rng.uniform(-54.0, -47.0),
                base + timedelta(hours=rng.uniform(0, 24)),
                raio=rng.choice([375.0, 1000.0, 2000.0]),
                fonte=rng.choice(["FIRMS_VIIRS", "FIRMS_MODIS", "GOES_ABI", "INPE"]),
            )
        )

    assert _canonical(agrupar_focos(focos)) == _canonical(agrupar_focos_bruto(focos))


def test_agrupar_focos_igual_bruto_fronteira_de_fatia_temporal():
    """Par exatamente no limite da fatia temporal ainda agrupa (Δt = janela)."""
    t = datetime(2026, 12, 9, 0, 0, tzinfo=UTC)
    a = _foco(-3.0, -47.0, t)
    b = _foco(-3.0, -47.0, t + timedelta(hours=6))  # |Δt| = janela: mesmo fogo
    c = _foco(-3.0, -47.0, t + timedelta(hours=6, seconds=1))  # passa da janela de a
    assert _canonical(agrupar_focos([a, b, c])) == _canonical(agrupar_focos_bruto([a, b, c]))
    # a-b (6 h) e b-c (1 s) unem os três por transitividade, cruzando a fatia
    assert len(agrupar_focos([a, b, c])) == 1


def test_agrupar_focos_igual_bruto_raio_maior_que_celula():
    """Raio (3 km, MSG-03) maior que o lado da célula (~2,2 km) agrupa igual ao bruto."""
    t = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
    focos = [
        _foco(-3.0, -47.0, t, raio=3000.0, fonte="INPE"),
        _foco(-3.02, -47.0, t + timedelta(minutes=30), raio=375.0),  # 2 células ao sul
        _foco(-3.0, -46.985, t, raio=3000.0, fonte="INPE"),  # ~1,7 km a leste de a
        _foco(-3.0, -46.965, t + timedelta(minutes=10), raio=375.0),  # 2 células de a
    ]
    assert _canonical(agrupar_focos(focos)) == _canonical(agrupar_focos_bruto(focos))
    # a-b (~2,2 km), a-c (~1,7 km) e c-d (~2,2 km) cabem no raio de 3 km
    assert len(agrupar_focos(focos)) == 1


def test_agrupar_focos_vazio_e_unitario():
    assert agrupar_focos([]) == []
    t = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
    assert len(agrupar_focos([_foco(-3.0, -47.0, t)])) == 1


def test_celula_cobre_raio_maximo_conhecido():
    """Vizinhança dinâmica: célula 0,02° no Pará + k=2 cobre o raio de 3 km (MSG-03)."""
    metros_por_grau = 111_320.0 * math.cos(math.radians(9.5))
    lado_m = CELULA_GRAUS * metros_por_grau
    assert math.ceil(3000.0 / lado_m) <= 2
