"""Endpoint /api/proximidade (issue #66): coordenada -> onde caiu + o que está perto.

Integração com o Postgres local (mesmo padrão de `test_db_integration.py`):
usa um ponto real dentro de uma UC semeada e insere focos **transitórios**
(rollback no fim) para exercitar o KNN e o recorte de raio. Sem banco, pulado.
"""

from __future__ import annotations

import datetime as dt

import pytest
from ngeo.api.dados import proximidade
from ngeo.core.config import get_settings
from ngeo.db.base import build_engine, build_session_factory
from ngeo.db.orm import Foco, Uc
from sqlalchemy import func, select, text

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


precisa_banco = pytest.mark.skipif(not _banco_disponivel(), reason="Postgres local indisponivel")


@pytest.fixture(scope="module")
def sessao():
    engine = build_engine()
    factory = build_session_factory(engine)
    session = factory()
    yield session
    session.close()


@precisa_banco
def test_uc_com_ponto_interno_existe(sessao) -> None:
    """Referência do teste: alguma UC semeada com ponto interno computável."""
    linha = sessao.execute(
        select(Uc.id, Uc.nome, Uc.gerencia_id, func.ST_PointOnSurface(Uc.geom).label("p"))
        .order_by(Uc.id)
        .limit(1)
    ).first()
    assert linha is not None, "nenhuma UC semeada"
    assert linha.p is not None


@precisa_banco
def test_coordenada_dentro_da_uc_resolve_contida_e_zonas(sessao) -> None:
    linha = sessao.execute(
        select(
            Uc.id,
            Uc.nome,
            Uc.gerencia_id,
            func.ST_PointOnSurface(Uc.geom).label("p"),
            func.ST_Y(func.ST_PointOnSurface(Uc.geom)).label("lat"),
            func.ST_X(func.ST_PointOnSurface(Uc.geom)).label("lon"),
        ).order_by(Uc.id)
    ).first()

    dados = proximidade(session=sessao, lat=linha.lat, lon=linha.lon, raio_km=5.0, horas=168)

    assert dados["coordenada"] == {"lat": linha.lat, "lon": linha.lon}
    assert dados["raio_km"] == 5.0
    assert dados["horas"] == 168
    assert dados["uc"] is not None
    assert dados["uc"]["id"] == linha.id
    assert dados["uc"]["nome"] == linha.nome
    assert dados["uc"]["gerencia_id"] == linha.gerencia_id
    # ST_PointOnSurface -> contida; ST_DistanceSphere na geometria devolve 0.
    assert dados["uc"]["contida"] is True
    assert dados["uc"]["distancia_m"] == 0.0
    # O ponto está dentro da malha IBGE do Pará: município declarado.
    assert isinstance(dados["municipio"], str) and dados["municipio"]
    assert isinstance(dados["zonas"], list)


@precisa_banco
def test_focos_proximos_ordenados_por_distancia_e_raio(sessao) -> None:
    linha = sessao.execute(
        select(
            Uc.id,
            func.ST_Y(func.ST_PointOnSurface(Uc.geom)).label("lat"),
            func.ST_X(func.ST_PointOnSurface(Uc.geom)).label("lon"),
        ).order_by(Uc.id)
    ).first()
    lat = linha.lat
    lon = linha.lon
    agora = dt.datetime.now(dt.UTC)

    foco_proximo = Foco(
        fonte="FIRMS_VIIRS",
        produto="VIIRS_NOAA20_NRT",
        lat=lat + 0.0001,
        lon=lon,
        geom=func.ST_SetSRID(func.ST_MakePoint(lon, lat + 0.0001), 4326),
        acquisition_time=agora - dt.timedelta(hours=1),
        raio_pixel_m=375.0,
    )
    foco_distante = Foco(
        fonte="FIRMS_VIIRS",
        produto="VIIRS_NOAA20_NRT",
        lat=lat + 0.5,  # ~55 km do ponto: fora do raio de 5 km
        lon=lon,
        geom=func.ST_SetSRID(func.ST_MakePoint(lon, lat + 0.5), 4326),
        acquisition_time=agora - dt.timedelta(hours=2),
        raio_pixel_m=375.0,
    )
    foco_velho = Foco(
        fonte="FIRMS_VIIRS",
        produto="VIIRS_NOAA20_NRT",
        lat=lat,
        lon=lon + 0.0001,
        geom=func.ST_SetSRID(func.ST_MakePoint(lon + 0.0001, lat), 4326),
        acquisition_time=agora - dt.timedelta(hours=400),  # fora da janela 168h
        raio_pixel_m=375.0,
    )
    try:
        sessao.add_all([foco_proximo, foco_distante, foco_velho])
        # Flush (não commit): a query enxerga as linhas e o rollback no fim
        # descarta tudo  -  os focos de teste são transitórios.
        sessao.flush()

        dados = proximidade(session=sessao, lat=lat, lon=lon, raio_km=5.0, horas=168)
        ids = [f["id"] for f in dados["focos"]]
        assert foco_proximo.id in ids
        assert foco_distante.id not in ids  # fora do raio
        assert foco_velho.id not in ids  # fora da janela

        proximo = next(f for f in dados["focos"] if f["id"] == foco_proximo.id)
        # ~11 m a norte: distância em metros declarada + incerteza do pixel.
        assert 0 < proximo["distancia_m"] < 50
        assert proximo["raio_pixel_m"] == 375.0
        # focos fora do raio ficam de fora mesmo com limite de 20
        assert all(f["distancia_m"] <= 5_000.0 for f in dados["focos"])
    finally:
        sessao.rollback()


@precisa_banco
def test_fora_do_para_declara_ausencia(sessao) -> None:
    """Coordenada fora do estado: ausência declarada, não erro (D-010)."""
    dados = proximidade(session=sessao, lat=-22.9068, lon=-43.1729, raio_km=5.0, horas=168)
    assert dados["municipio"] is None
    assert dados["zonas"] == []
