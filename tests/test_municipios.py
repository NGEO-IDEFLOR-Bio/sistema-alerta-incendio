"""Municípios (malha IBGE)  -  carga, seed e join espacial do alerta (#63).

O recorte operacional de campo é o município (relato GRM/Marajó de 09/12/2026):
o gestor fala "Cachoeira do Arari", não "UC X". Este teste garante que:

- a malha oficial do IBGE (144 municípios) é lida e validada sem banco;
- o seed é idempotente por `codigo_ibge` e a verificação de carga falha se
  divergir;
- o município do alerta em `/api/alertas` é o **contido** na posição, conferido
  contra o ponto-em-polígono da própria malha (nada de aposta).
"""

from __future__ import annotations

import json

import pytest
from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.services.municipios import (
    N_ESPERADO,
    carregar_municipios_geojson,
    seed_municipios,
    verificar_carga_municipios,
)
from shapely.geometry import Point, shape
from sqlalchemy import text

SETTINGS = get_settings()


def _banco_disponivel() -> bool:
    try:
        engine = build_engine()
        factory = build_session_factory(engine)
        with factory() as session:
            session.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False


BANCO_DISPONIVEL = _banco_disponivel()
precisa_banco = pytest.mark.skipif(not BANCO_DISPONIVEL, reason="Postgres local indisponivel")
precisa_malha = pytest.mark.skipif(
    not SETTINGS.referencia_municipios.exists(),
    reason="malha IBGE de municipios ausente",
)


# ---------------------------------------------------------------------------
# Leitura da malha (sem rede, sem banco)
# ---------------------------------------------------------------------------


@precisa_malha
def test_malha_oficial_tem_144_municipios_do_para() -> None:
    municipios = carregar_municipios_geojson(SETTINGS.referencia_municipios)
    assert len(municipios) == N_ESPERADO
    for ref in municipios:
        assert len(ref["codigo_ibge"]) == 7
        assert ref["nome"]
        assert ref["geom"]["type"] == "MultiPolygon"


def test_carregar_rejeita_arquivo_ausente(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        carregar_municipios_geojson(tmp_path / "nada.geojson")


def test_carregar_rejeita_feature_incompleta(tmp_path) -> None:
    fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"CD_MUN": "1500107"},  # sem nome
                "geometry": {"type": "MultiPolygon", "coordinates": []},
            }
        ],
    }
    arquivo = tmp_path / "municipios.geojson"
    arquivo.write_text(json.dumps(fc), encoding="utf-8")
    with pytest.raises(ValueError, match="incompleta"):
        carregar_municipios_geojson(arquivo)


# ---------------------------------------------------------------------------
# Banco: seed idempotente e conferência da carga
# ---------------------------------------------------------------------------


@precisa_banco
@precisa_malha
def test_seed_municipios_e_idempotente() -> None:
    engine = build_engine()
    factory = build_session_factory(engine)
    with factory() as session:
        primeira = seed_municipios(session, SETTINGS.referencia_municipios)
        session.commit()
        segunda = seed_municipios(session, SETTINGS.referencia_municipios)
        session.commit()

        assert primeira["municipios_total"] == N_ESPERADO
        assert segunda["municipios_total"] == N_ESPERADO
        assert segunda["municipios_criados"] == 0
        assert segunda["municipios_atualizados"] == N_ESPERADO

        checagem = verificar_carga_municipios(session)
        assert checagem["problemas"] == []
        assert checagem["contagens"]["municipios"] == N_ESPERADO


# ---------------------------------------------------------------------------
# Join espacial: o município do alerta é o contido na posição
# ---------------------------------------------------------------------------


@precisa_banco
@precisa_malha
def test_join_alerta_municipio_confere_com_ponto_em_poligono() -> None:
    engine = build_engine()
    factory = build_session_factory(engine)
    with factory() as session:
        linha = (
            session.execute(
                text(
                    """
                SELECT a.id, ST_Y(a.geom) AS lat, ST_X(a.geom) AS lon, m.nome AS municipio
                FROM alertas a
                LEFT JOIN municipios m ON ST_Contains(m.geom, a.geom)
                WHERE a.geom IS NOT NULL
                LIMIT 1
                """
                )
            )
            .mappings()
            .first()
        )
        if linha is None:
            pytest.skip("nenhum alerta com geometria no banco local")
        if linha["municipio"] is None:
            pytest.skip("alerta de amostra fora da malha do Pará")

        municipios = carregar_municipios_geojson(SETTINGS.referencia_municipios)
        ponto = Point(linha["lon"], linha["lat"])
        esperados = [ref["nome"] for ref in municipios if shape(ref["geom"]).intersects(ponto)]
        assert esperados, f"join diz {linha['municipio']} mas a malha não contém o ponto"
        assert linha["municipio"] in esperados


@precisa_banco
def test_api_alertas_expoem_municipio() -> None:
    from fastapi.testclient import TestClient
    from ngeo.main import create_app

    with TestClient(create_app()) as client:
        resposta = client.get("/api/alertas", params={"horas": 2000})
    assert resposta.status_code == 200
    alertas = resposta.json()
    if not alertas:
        pytest.skip("nenhum alerta no banco local")
    for item in alertas[:20]:
        assert "municipio" in item
