"""Testes da integração operacional da Frente A (D-006)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from ngeo.core.config import get_settings
from ngeo.main import create_app
from ngeo.services.delivery import renderizar_alerta
from ngeo.services.frente_a import (
    avaliar_risco_uc,
    carregar_model_card,
    classificar_faixa_risco,
    obter_drivers_uc,
    status_validade,
)


def test_status_validade_do_retrato() -> None:
    assert status_validade("2026-09-30", hoje=date(2026, 9, 30)) == "vigente"
    assert status_validade("2026-09-30", hoje=date(2026, 10, 1)) == "vencido"
    assert status_validade(None) == "sem_validade"
    assert status_validade("data-invalida") == "sem_validade"


def test_classificar_e_avaliar_risco_uc() -> None:
    assert classificar_faixa_risco(0.001) == "baixo"
    assert classificar_faixa_risco(0.01) == "medio"
    assert classificar_faixa_risco(0.03) == "alto"
    assert classificar_faixa_risco(0.08) == "critico"

    card = {
        "versao": "v1",
        "ref_date": "2026-08-31",
        "validade_ate": "2026-09-30",
        "shap": {
            "local_por_uc": {
                "1": {
                    "uc_nome": "UC Teste",
                    "top_drivers": [{"feature": "lst_dia_c", "mean_shap": 0.42}],
                }
            }
        },
    }
    res = avaliar_risco_uc(uc_id=1, score=0.03, risco_anterior="medio", card=card)
    assert res["faixa_atual"] == "alto"
    assert res["dispara_risco_alto"] is True
    assert res["top_drivers"][0]["feature"] == "lst_dia_c"

    # Não dispara de novo se já estava em alto (issue #36)
    res_rep = avaliar_risco_uc(uc_id=1, score=0.04, risco_anterior="alto", card=card)
    assert res_rep["dispara_risco_alto"] is False


def test_model_card_e_endpoints_risco() -> None:
    settings = get_settings()
    card = carregar_model_card(Path(settings.frente_a_model_card))
    assert card is not None
    versao = card.get("versao") or card.get("versao_modelo")
    assert versao in {"v1", "v2"}
    drv = obter_drivers_uc(card, 1)
    assert drv["uc_id"] == 1
    assert len(drv["top_drivers"]) > 0
    assert drv["faixa_atual"] in {"baixo", "medio", "alto", "critico"}
    assert drv["score"] is not None
    assert drv["validade_status"] in {"vigente", "vencido", "sem_validade"}

    client = TestClient(create_app())
    r_mod = client.get("/api/risco/modelo")
    assert r_mod.status_code == 200
    assert r_mod.json()["versao"] == versao
    assert r_mod.json()["validade_status"] in {"vigente", "vencido", "sem_validade"}

    r_uc = client.get("/api/risco/ucs/1")
    assert r_uc.status_code == 200
    res_uc = r_uc.json()
    assert res_uc["uc_id"] == 1
    assert res_uc["faixa_atual"] in {"baixo", "medio", "alto", "critico"}
    assert res_uc["score"] is not None
    assert res_uc["validade_status"] in {"vigente", "vencido", "sem_validade"}


def test_renderizar_alerta_com_shap_drivers() -> None:
    _, corpo = renderizar_alerta(
        {
            "uc_nome": "UC Teste",
            "severidade": "alta",
            "confianca": "alta",
            "n_focos": 1,
            "fontes_concordantes": ["FIRMS_VIIRS"],
            "shap_drivers": [{"feature": "lst_dia_c", "mean_shap": 0.38}],
        }
    )
    assert "Drivers .... lst_dia_c (+0.380)" in corpo
