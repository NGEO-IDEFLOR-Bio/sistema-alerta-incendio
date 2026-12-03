"""Testes do endpoint de distribuição temporal de focos (/api/focos/distribuicao)."""

from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient
from ngeo.api import dados as api_dados
from ngeo.main import create_app


class _ResultFalso:
    def __init__(self, rows: list[SimpleNamespace]) -> None:
        self._rows = rows

    def all(self) -> list[SimpleNamespace]:
        return self._rows


class _SessaoDistFalsa:
    def __init__(self, rows: list[SimpleNamespace]) -> None:
        self._rows = rows

    def execute(self, stmt: object) -> _ResultFalso:  # noqa: ARG002
        return _ResultFalso(self._rows)

    def close(self) -> None:
        pass


def test_distribuicao_focos_agrega_em_ordem_cronologica_e_por_fonte() -> None:
    # idx=0 eh o bucket mais recente (pos=27); idx=27 eh o mais antigo (pos=0).
    rows = [
        SimpleNamespace(idx=0, fonte="FIRMS_VIIRS", qtd=120),
        SimpleNamespace(idx=0, fonte="INPE_QUEIMADAS", qtd=30),
        SimpleNamespace(idx=27, fonte="FIRMS_MODIS", qtd=50),
    ]
    app = create_app()
    app.dependency_overrides[api_dados.get_session] = lambda: _SessaoDistFalsa(rows)
    client = TestClient(app)

    resp = client.get("/api/focos/distribuicao?horas=168&buckets=28")
    assert resp.status_code == 200
    body = resp.json()
    assert body["horas"] == 168
    assert body["buckets"] == 28
    assert body["bucket_horas"] == 6.0
    assert body["total"] == 200
    assert len(body["contagens"]) == 28
    assert body["contagens"][0] == 50
    assert body["contagens"][27] == 150
    assert body["por_fonte"]["FIRMS_VIIRS"][27] == 120
    assert body["por_fonte"]["INPE_QUEIMADAS"][27] == 30
    assert body["por_fonte"]["FIRMS_MODIS"][0] == 50
