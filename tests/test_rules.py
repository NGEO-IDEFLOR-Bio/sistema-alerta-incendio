from __future__ import annotations

from ngeo.services.rules import (
    avaliar_foco_contra_uc,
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
