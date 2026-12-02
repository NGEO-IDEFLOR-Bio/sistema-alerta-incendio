"""Testes das áreas de CPAs dissolvidas e da inscrição de alertas por CPA."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from ngeo.api import dados as api_dados
from ngeo.api import inscricoes as api_inscricoes
from ngeo.db.orm import InscricaoAlerta
from ngeo.main import create_app
from ngeo.models.inscricoes import InscricaoCreate
from ngeo.services.cpas import exportar_cpas_geojson, registros_para_geojson
from ngeo.services.inscricoes import inscritos_elegiveis
from pydantic import ValidationError


class _SessaoCpaFalsa:
    def __init__(self, inscricoes: list[InscricaoAlerta] | None = None) -> None:
        self.inscricoes = inscricoes or []

    def query(self, modelo):  # noqa: ANN001, ANN201
        return _QueryCpaFalsa(self, modelo)

    def close(self) -> None:
        pass


class _QueryCpaFalsa:
    def __init__(self, sessao: _SessaoCpaFalsa, modelo) -> None:  # noqa: ANN001
        self.sessao = sessao
        self.modelo = modelo

    def filter(self, *args: object, **kwargs: object) -> _QueryCpaFalsa:
        return self

    def all(self) -> list:
        if self.modelo is InscricaoAlerta:
            return list(self.sessao.inscricoes)
        return []


def test_inscricao_create_aceita_somente_cpas_e_rejeita_vazio() -> None:
    sem_alvo = None
    with pytest.raises(ValidationError):
        sem_alvo = InscricaoCreate(
            nome="Gestor CPA",
            contato="91999990000",
            canal="whatsapp",
            ucs_ids=[],
            cpas_ids=[],
        )
    assert sem_alvo is None

    somente_cpa = InscricaoCreate(
        nome="Gestor CPA",
        contato="91999990000",
        canal="whatsapp",
        ucs_ids=[],
        cpas_ids=[3, 1, 3],
    )
    assert somente_cpa.ucs_ids == []
    assert somente_cpa.cpas_ids == [1, 3]
    assert somente_cpa.dados_persistencia()["cpas_ids"] == [1, 3]


def test_inscritos_elegiveis_considera_cpas_ids() -> None:
    insc = InscricaoAlerta(
        id=10,
        nome="Gestor CPA",
        contato="91999990000",
        canal="whatsapp",
        ucs_ids=[],
        cpas_ids=[2],
        gerencias_ids=[],
        severidade_min="media",
        ativo=True,
    )
    sessao = _SessaoCpaFalsa([insc])
    alerta = {"uc_id": None, "gerencia_id": None, "cpas_ids": [2], "severidade": "alta"}
    elegiveis = inscritos_elegiveis(sessao, alerta)
    assert [i.id for i in elegiveis] == [10]


def test_registros_para_geojson_e_exportacao(tmp_path: Path) -> None:
    geom_dict = {
        "type": "MultiPolygon",
        "coordinates": [[[[-55.5, 0.5], [-55.4, 0.5], [-55.4, 0.6], [-55.5, 0.6], [-55.5, 0.5]]]],
    }
    registros = [
        {
            "uc": "Estação Ecológica do Grão-Pará",
            "n_cotas": 47759,
            "area_ha": 47759.0,
            "atualizado_em": datetime(2026, 12, 1, 19, 15, tzinfo=UTC),
            "geojson_4326": geom_dict,
        }
    ]
    fc = registros_para_geojson(registros)
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 1
    assert fc["features"][0]["properties"]["uc"] == "Estação Ecológica do Grão-Pará"
    assert fc["features"][0]["properties"]["n_cotas"] == 47759

    destino = tmp_path / "cpas.geojson"
    exportar_cpas_geojson(registros, destino)
    assert destino.exists()


def test_endpoints_cpas_usam_fallback_geojson(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fc_path = tmp_path / "cpas.geojson"
    exportar_cpas_geojson(
        [
            {
                "id": 1,
                "uc": "Reserva Biológica do Maicuru",
                "n_cotas": 25635,
                "area_ha": 25635.0,
                "atualizado_em": "2026-12-01T19:15:35-03:00",
                "geojson_4326": {"type": "MultiPolygon", "coordinates": []},
            }
        ],
        fc_path,
    )
    monkeypatch.setattr(
        api_dados,
        "get_settings",
        lambda: type("S", (), {"referencia_cpas": fc_path})(),
    )
    monkeypatch.setattr(
        api_dados,
        "carregar_cpas_geojson",
        lambda session, fallback_path=None: __import__("json").loads(
            fc_path.read_text(encoding="utf-8")
        ),
    )
    monkeypatch.setattr(
        api_dados,
        "listar_cpas_resumo",
        lambda session, fallback_path=None: [
            {"id": 1, "uc": "Reserva Biológica do Maicuru", "n_cotas": 25635, "area_ha": 25635.0}
        ],
    )

    app = create_app()
    app.dependency_overrides[api_dados.get_session] = lambda: _SessaoCpaFalsa()
    app.dependency_overrides[api_inscricoes.get_session] = lambda: _SessaoCpaFalsa()
    client = TestClient(app)

    r_geo = client.get("/api/cpas/geojson")
    assert r_geo.status_code == 200
    assert r_geo.json()["features"][0]["properties"]["uc"] == "Reserva Biológica do Maicuru"

    r_list = client.get("/api/cpas")
    assert r_list.status_code == 200
    assert r_list.json()[0]["n_cotas"] == 25635
