"""Testes unitários do nowcast de propagação (Frente B — F7)."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from ngeo.api.dados import get_session
from ngeo.main import create_app
from ngeo.services.nowcast import (
    ParametrosPropagacao,
    avaliar_alerta_propagacao,
    gerar_elipse_propagacao,
    horizontes_para_geojson,
    projetar_propagacao,
)
from shapely.geometry import MultiPolygon, Polygon


def test_parametros_e_azimute() -> None:
    # Vento de Leste (90°) sopra para Oeste (270°)
    p = ParametrosPropagacao(vento_origem_deg=90.0, vento_ms=4.0)
    assert p.azimute_propagacao_deg == 270.0

    # Vento de Sul (180°) sopra para Norte (0°)
    p_sul = ParametrosPropagacao(vento_origem_deg=180.0)
    assert p_sul.azimute_propagacao_deg == 0.0


def test_gerar_elipse_geometria_e_monotonia() -> None:
    p = ParametrosPropagacao(vento_ms=5.0, vento_origem_deg=90.0, taxa_base_kmh=0.25)
    poly, d_f, d_b, w_max, area_ha = gerar_elipse_propagacao(
        x0_m=0.0, y0_m=0.0, horas=6.0, params=p
    )
    assert poly.is_valid
    assert not poly.is_empty
    # Com vento forte, avanço frontal supera o traseiro
    assert d_f > d_b
    assert area_ha > 0.0
    assert w_max > 0.0


def test_projetar_horizontes_crescentes() -> None:
    p = ParametrosPropagacao(vento_ms=3.0, vento_origem_deg=180.0)
    horizontes = projetar_propagacao(
        lat=-1.5,
        lon=-52.0,
        horizontes_horas=(6, 12, 24),
        params=p,
    )
    assert len(horizontes) == 3
    # Áreas e distâncias devem crescer monotonicamente com o tempo
    assert horizontes[0].area_ha < horizontes[1].area_ha < horizontes[2].area_ha
    assert (
        horizontes[0].dist_frontal_km
        < horizontes[1].dist_frontal_km
        < horizontes[2].dist_frontal_km
    )
    for h in horizontes:
        assert h.poligono_wgs84.is_valid


def test_interceptacao_uc_e_severidade() -> None:
    # Cria uma UC sintética a oeste da ignição a ~14 km
    # Ignição em (-1.5, -52.0). UC entre lon -52.25 e -52.12 (a oeste)
    uc_fake = {
        "id": 99,
        "nome": "UC Teste Propagacao",
        "geom": Polygon(
            [
                (-52.25, -1.60),
                (-52.12, -1.60),
                (-52.12, -1.40),
                (-52.25, -1.40),
                (-52.25, -1.60),
            ]
        ),
    }

    # Vento de Leste (90°) empurra o fogo para Oeste (em direção à UC)
    # Taxa frontal alcança >18 km em 12h-24h
    p_oeste = ParametrosPropagacao(
        vento_ms=8.0,
        vento_origem_deg=90.0,
        taxa_base_kmh=0.4,
    )
    alerta_hit = avaliar_alerta_propagacao(
        lat=-1.5,
        lon=-52.0,
        ucs_geoms=[uc_fake],
        params=p_oeste,
    )
    assert alerta_hit is not None
    assert alerta_hit["tipo"] == "PROPAGACAO"
    assert alerta_hit["uc_id"] == 99
    assert alerta_hit["tempo_impacto_horas"] in [12, 24]

    # Vento de Oeste (270°) empurra o fogo para Leste (afastando da UC)
    # Taxa traseira em 24h não ultrapassa ~6 km, logo não atinge a UC a 14 km
    p_leste = ParametrosPropagacao(
        vento_ms=8.0,
        vento_origem_deg=270.0,
        taxa_base_kmh=0.4,
    )
    alerta_miss = avaliar_alerta_propagacao(
        lat=-1.5,
        lon=-52.0,
        ucs_geoms=[uc_fake],
        params=p_leste,
    )
    assert alerta_miss is None


def test_horizontes_para_geojson() -> None:
    p = ParametrosPropagacao()
    horizontes = projetar_propagacao(lat=-2.0, lon=-54.0, horizontes_horas=(6, 12), params=p)
    fc = horizontes_para_geojson(horizontes, p, origem_lat=-2.0, origem_lon=-54.0)
    assert fc["type"] == "FeatureCollection"
    # 1 feature ponto de origem + 2 features polígonos
    assert len(fc["features"]) == 3
    assert fc["features"][0]["geometry"]["type"] == "Point"
    assert fc["features"][1]["geometry"]["type"] == "Polygon"


def test_endpoints_propagacao() -> None:
    app = create_app()
    fake_session = MagicMock()
    fake_session.execute.return_value.first.return_value = None
    app.dependency_overrides[get_session] = lambda: fake_session
    client = TestClient(app)

    # POST /api/propagacao/simular
    payload = {
        "lat": -1.5,
        "lon": -52.0,
        "vento_ms": 4.0,
        "vento_origem_deg": 90.0,
        "taxa_base_kmh": 0.25,
        "horizontes_horas": [6, 12, 24],
    }
    res = client.post("/api/propagacao/simular", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "origem" in data
    assert "horizontes" in data
    assert len(data["horizontes"]) == 3
    assert data["geojson"]["type"] == "FeatureCollection"

    # GET /api/alertas/{id}/propagacao para ID inexistente retorna 404
    r_404 = client.get("/api/alertas/00000000-0000-0000-0000-000000000000/propagacao")
    assert r_404.status_code == 404

    # GET /api/propagacao/ativas
    fake_session.execute.return_value.all.return_value = []
    res_ativas = client.get("/api/propagacao/ativas?horas=24")
    assert res_ativas.status_code == 200
    assert res_ativas.json()["type"] == "FeatureCollection"


def test_interceptacao_uc_multipolygon() -> None:
    # Testa UC em formato MultiPolygon (fragmentos/ilhas)
    p1 = Polygon(
        [(-52.25, -1.60), (-52.12, -1.60), (-52.12, -1.40), (-52.25, -1.40), (-52.25, -1.60)]
    )
    p2 = Polygon(
        [(-52.35, -1.60), (-52.30, -1.60), (-52.30, -1.40), (-52.35, -1.40), (-52.35, -1.60)]
    )
    mp_uc = MultiPolygon([p1, p2])

    uc_multi = {
        "id": 101,
        "nome": "Arquipélago Fluvial Teste",
        "geom": mp_uc,
    }
    p_oeste = ParametrosPropagacao(
        vento_ms=8.0,
        vento_origem_deg=90.0,
        taxa_base_kmh=0.4,
    )
    alerta_hit = avaliar_alerta_propagacao(
        lat=-1.5,
        lon=-52.0,
        ucs_geoms=[uc_multi],
        params=p_oeste,
    )
    assert alerta_hit is not None
    assert alerta_hit["tipo"] == "PROPAGACAO"
    assert alerta_hit["uc_id"] == 101
    assert alerta_hit["tempo_impacto_horas"] in [12, 24]
