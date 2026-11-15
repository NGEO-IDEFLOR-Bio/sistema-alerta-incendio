from __future__ import annotations

from types import SimpleNamespace

from ngeo.services.rules import (
    RegraConfig,
    avaliar_foco_contra_uc,
    carregar_regra_config,
    deve_disparar_risco_alto,
    possivel_falso_positivo,
    severidade_por_n_focos,
)
from shapely.geometry import box


def test_avaliar_dentro_uc():
    uc = box(-48, -4, -47, -3)
    r = avaliar_foco_contra_uc(-3.5, -47.5, uc)
    assert r.dentro_uc is True
    assert r.tipo == "FOCO_EM_UC"
    assert r.distancia_m == 0.0


def test_avaliar_proximo():
    uc = box(-48, -4, -47, -3)
    r = avaliar_foco_contra_uc(-3.5, -46.5, uc, buffer_m=200000)
    assert r.dentro_uc is False
    assert r.tipo == "FOCO_PROXIMO_UC"


def test_severidade():
    assert severidade_por_n_focos(1) == "media"
    assert severidade_por_n_focos(3) == "alta"
    assert severidade_por_n_focos(10) == "critica"


def test_possivel_falso_positivo():
    assert possivel_falso_positivo(1, 1, False) is True
    assert possivel_falso_positivo(5, 2, True) is False


def test_novidade_risco_alto():
    assert deve_disparar_risco_alto(None, "alto") is True
    assert deve_disparar_risco_alto("medio", "alto") is True
    assert deve_disparar_risco_alto("alto", "alto") is False
    assert deve_disparar_risco_alto("medio", "baixo") is False


def test_carregar_regra_config():
    configs = [
        SimpleNamespace(
            uc_id=None,
            ativo=True,
            buffer_m=3000.0,
            min_focos=1,
            canais=["email"],
            destinatarios=["global@ideflor.pa.gov.br"],
        ),
        SimpleNamespace(
            uc_id=42,
            ativo=True,
            buffer_m=10000.0,
            min_focos=2,
            canais=["email", "telegram"],
            destinatarios=["uc42@ideflor.pa.gov.br"],
        ),
        SimpleNamespace(
            uc_id=99,
            ativo=False,
            buffer_m=1000.0,
            min_focos=5,
            canais=["webhook"],
            destinatarios=["inativa@ideflor.pa.gov.br"],
        ),
    ]
    assert carregar_regra_config([], uc_id=10) == RegraConfig()
    cfg_uc42 = carregar_regra_config(configs, uc_id=42)
    assert cfg_uc42.buffer_m == 10000.0
    assert cfg_uc42.min_focos == 2
    assert cfg_uc42.canais == ("email", "telegram")
    assert cfg_uc42.destinatarios == ("uc42@ideflor.pa.gov.br",)

    cfg_uc99 = carregar_regra_config(configs, uc_id=99)
    assert cfg_uc99.buffer_m == 3000.0
    assert cfg_uc99.destinatarios == ("global@ideflor.pa.gov.br",)
