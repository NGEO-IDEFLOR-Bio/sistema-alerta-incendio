"""Testes unitários da confirmação dNBR sob demanda (Fase F8)."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from ngeo.api.dados import get_session
from ngeo.main import create_app
from ngeo.services.dnbr import (
    QuebraSeveridade,
    calcular_dnbr_simulado,
    classificar_faixa_dnbr,
    confirmar_area_queimada,
    gerar_relatorio_dnbr,
)


def test_classificar_faixa_dnbr() -> None:
    assert classificar_faixa_dnbr(0.05) == "nao_queimado"
    assert classificar_faixa_dnbr(0.10) == "baixa"
    assert classificar_faixa_dnbr(0.20) == "baixa"
    assert classificar_faixa_dnbr(0.27) == "moderada_baixa"
    assert classificar_faixa_dnbr(0.40) == "moderada_baixa"
    assert classificar_faixa_dnbr(0.44) == "moderada_alta"
    assert classificar_faixa_dnbr(0.55) == "moderada_alta"
    assert classificar_faixa_dnbr(0.66) == "alta"
    assert classificar_faixa_dnbr(0.85) == "alta"


def test_gerar_relatorio_dnbr_factual_e_sem_instrucoes() -> None:
    sev = QuebraSeveridade(
        baixa_ha=12.5,
        moderada_baixa_ha=10.0,
        moderada_alta_ha=8.0,
        alta_ha=4.5,
        total_queimado_ha=35.0,
        dnbr_medio=0.38,
        dnbr_max=0.74,
        severidade_predominante="moderada_baixa",
    )
    relatorio = gerar_relatorio_dnbr(
        lat=-1.5,
        lon=-52.0,
        data_foco="2026-08-15",
        data_pre="2026-07-20 a 2026-08-10",
        data_pos="2026-08-18 a 2026-09-05",
        satelite="Sentinel-2 MSI",
        resolucao_m=20.0,
        area_avaliada_ha=2827.4,
        sev=sev,
        uc_nome="FLONA de Caxiuanã",
        zona_verbatim="ZP - Zona Primitiva",
    )

    assert "RELATÓRIO DE ÁREA QUEIMADA" in relatorio
    assert "FLONA de Caxiuanã" in relatorio
    assert "ZP - Zona Primitiva" in relatorio
    assert "SIRGAS 2000" in relatorio
    assert "35.0 ha" in relatorio
    assert "Key & Benson" in relatorio

    # Regra D-011: Instrumento, não instrução (sem orientações/imperativos)
    termos_proibidos = [
        "recomenda-se",
        "deve-se",
        "atenção",
        "verifique",
        "orientamos",
        "favor",
    ]
    for termo in termos_proibidos:
        assert termo not in relatorio.lower()


def test_calcular_dnbr_simulado_integridade() -> None:
    res = calcular_dnbr_simulado(
        lat=-2.5,
        lon=-54.5,
        data_foco="2026-09-01",
        raio_buffer_m=2000.0,
        area_estimada_ha=45.0,
        uc_nome="PES de Monte Alegre",
    )
    assert res.lat == -2.5
    assert res.lon == -54.5
    assert res.severidade.total_queimado_ha == 45.0
    assert res.geojson_cicatriz is not None
    assert res.geojson_cicatriz["type"] == "FeatureCollection"
    assert len(res.geojson_cicatriz["features"]) == 1
    feat = res.geojson_cicatriz["features"][0]
    assert feat["properties"]["tipo"] == "cicatriz_dnbr"
    assert feat["properties"]["area_ha"] == 45.0


def test_confirmar_area_queimada_fallback() -> None:
    # Sem GEE autenticado ou com exceção, o serviço recorre com elegância ao fallback simulado
    res = confirmar_area_queimada(
        lat=-1.0,
        lon=-50.0,
        data_foco="2026-08-20",
        raio_buffer_m=1500.0,
    )
    assert res.severidade.total_queimado_ha > 0
    assert res.relatorio_texto != ""


def test_api_dnbr_avaliar_post() -> None:
    app = create_app()
    client = TestClient(app)

    payload = {
        "lat": -1.5,
        "lon": -52.0,
        "data_foco": "2026-08-15",
        "raio_buffer_m": 2500.0,
    }
    r = client.post("/api/dnbr/avaliar", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert "severidade" in data
    assert "geojson_cicatriz" in data
    assert data["severidade"]["total_queimado_ha"] > 0


def test_api_alerta_dnbr_e_relatorio_get() -> None:
    app = create_app()
    fake_session = MagicMock()

    class FakeRow:
        id = "ALT-001"
        uc_nome = "APA Lago de Tucuruí"
        zona_sigla = "ZOC"
        zona_texto = "Zona de Ocupação Controlada"
        gerado_em = MagicMock(strftime=lambda fmt: "2026-08-10")
        n_focos = 3
        lat = -3.75
        lon = -49.65

    fake_session.execute.return_value.first.return_value = FakeRow()
    app.dependency_overrides[get_session] = lambda: fake_session

    client = TestClient(app)

    # 1. GET /api/alertas/{id}/dnbr
    r = client.get("/api/alertas/ALT-001/dnbr")
    assert r.status_code == 200
    res = r.json()
    assert "severidade" in res
    assert "relatorio_texto" in res
    assert "APA Lago de Tucuruí" in res["relatorio_texto"]

    # 2. GET /api/alertas/{id}/dnbr/relatorio
    r_txt = client.get("/api/alertas/ALT-001/dnbr/relatorio")
    assert r_txt.status_code == 200
    assert "text/plain" in r_txt.headers.get("content-type", "")
    assert "RELATÓRIO DE ÁREA QUEIMADA" in r_txt.text


def test_api_dnbr_resumo_lote_declara_ausencia() -> None:
    app = create_app()
    fake_session = MagicMock()

    class FakeRow:
        def __init__(self, id_alerta: str) -> None:
            self.id = id_alerta
            self.uc_nome = "APA Lago de Tucuruí"
            self.zona_sigla = "ZOC"
            self.zona_texto = "Zona de Ocupação Controlada"
            self.gerado_em = MagicMock(strftime=lambda fmt: "2026-08-10")
            self.n_focos = 3
            self.lat = -3.75
            self.lon = -49.65

    fake_session.execute.return_value.all.return_value = [FakeRow("a1"), FakeRow("a2")]
    app.dependency_overrides[get_session] = lambda: fake_session

    client = TestClient(app)
    r = client.get("/api/dnbr/resumo?ids=a1,a2,inexistente")
    assert r.status_code == 200
    data = r.json()
    # Ordem pedida preservada; id sem registro → dnbr null (ausência declarada).
    assert [x["alerta_id"] for x in data] == ["a1", "a2", "inexistente"]
    assert data[2]["dnbr"] is None

    for item in data[:2]:
        d = item["dnbr"]
        assert d["total_queimado_ha"] >= 0
        assert d["origem"] in ("gee", "simulado")
        assert d["severidade_predominante"] in (
            "baixa",
            "moderada_baixa",
            "moderada_alta",
            "alta",
            "nao_queimado",
        )
        assert d["alta_ha"] >= 0
        assert d["moderada_alta_ha"] >= 0


def test_resultado_dnbr_declara_origem() -> None:
    """D-010: estimativa analítica nunca se apresenta como medição de satélite."""
    res = calcular_dnbr_simulado(
        lat=-1.0,
        lon=-50.0,
        data_foco="2026-08-20",
        raio_buffer_m=1500.0,
    )
    assert res.origem == "simulado"
    assert res.to_dict()["origem"] == "simulado"
