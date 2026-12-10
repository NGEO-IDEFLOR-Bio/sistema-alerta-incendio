"""Contrato da proteção cirúrgica dos endpoints públicos (#28).

- ``GET /api/inscricoes`` (PII de inscritos): fechado sem credencial, fechado
  com credencial errada, aberto só com ``ADMIN_BASIC_AUTH`` correto.
- Limites de taxa por IP (janela fixa 60 s): a (N+1)ª chamada em um minuto
  recebe 429; IP diferente tem janela própria; ``0`` no limite desabilita.

Rodam **sem Postgres** (stubs de sessão, como em ``test_inscricoes.py``).
"""

from __future__ import annotations

import base64

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from ngeo.api import inscricoes as api_inscricoes
from ngeo.core.config import get_settings
from ngeo.main import create_app
from ngeo.services import inscricoes as svc
from ngeo.services import protecao
from test_inscricoes import _SessaoFalsa  # noqa: F401  (usa o mesmo stub)


@pytest.fixture()
def _limpar():
    protecao.reset_limites()
    get_settings.cache_clear()
    yield
    protecao.reset_limites()
    get_settings.cache_clear()


def _cliente() -> TestClient:
    app = create_app()
    app.dependency_overrides[api_inscricoes.get_session] = lambda: _SessaoFalsa()
    return TestClient(app)


def _credencial(usuario: str, senha: str) -> dict[str, str]:
    bruto = base64.b64encode(f"{usuario}:{senha}".encode()).decode("ascii")
    return {"Authorization": f"Basic {bruto}"}


# --------------------------------------------------------------------------- #
# GET /api/inscricoes atrás de credencial
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("cabecalho", "descricao"),
    [
        (None, "sem credencial"),
        (_credencial("auditor", "errada"), "senha errada"),
        (_credencial("outro", "segredo-auditoria"), "usuario errado"),
        ({"Authorization": "Basic !!!nao-base64!!!"}, "base64 invalido"),
    ],
)
def test_get_inscricoes_fechado_sem_credencial_valida(cabecalho, descricao, monkeypatch, _limpar):
    monkeypatch.setenv("ADMIN_BASIC_AUTH", "auditor:segredo-auditoria")
    get_settings.cache_clear()
    monkeypatch.setattr(svc, "listar_ativas", lambda session: [])
    with _cliente() as client:
        resposta = client.get("/api/inscricoes", headers=cabecalho or {})
    assert resposta.status_code == 401, descricao
    assert resposta.headers.get("www-authenticate", "").startswith("Basic ")


def test_get_inscricoes_aberto_com_credencial_correta(monkeypatch, _limpar):
    monkeypatch.setenv("ADMIN_BASIC_AUTH", "auditor:segredo-auditoria")
    get_settings.cache_clear()
    monkeypatch.setattr(svc, "listar_ativas", lambda session: [])
    with _cliente() as client:
        resposta = client.get(
            "/api/inscricoes", headers=_credencial("auditor", "segredo-auditoria")
        )
    assert resposta.status_code == 200
    assert resposta.json() == []


def test_get_inscricoes_sem_configuracao_fica_fechado(monkeypatch, _limpar):
    """Sem ADMIN_BASIC_AUTH o endpoint fecha (nunca abre por omissão)."""
    monkeypatch.delenv("ADMIN_BASIC_AUTH", raising=False)
    get_settings.cache_clear()
    with _cliente() as client:
        resposta = client.get("/api/inscricoes", headers=_credencial("x", "y"))
    assert resposta.status_code == 401


# --------------------------------------------------------------------------- #
# Limite de taxa por IP
# --------------------------------------------------------------------------- #


def _post_inscricao(client: TestClient, **overrides) -> object:
    payload = {
        "nome": "Ana Teste",
        "contato": "91999999999",
        "canal": "whatsapp",
        "ucs_ids": [1],
    }
    payload.update(overrides)
    return client.post("/api/inscricoes", json=payload)


def test_limite_de_taxa_429_na_chamada_excedente(monkeypatch, _limpar):
    """Com limite 2, as duas primeiras passam (422 por UC inválida) e a 3ª é 429."""
    monkeypatch.setenv("LIMITE_INSCRICOES_POR_MINUTO", "2")
    get_settings.cache_clear()
    with _cliente() as client:
        assert client.post("/api/inscricoes", json={"contato": "x"}).status_code == 422
        assert client.post("/api/inscricoes", json={"contato": "x"}).status_code == 422
        terceira = client.post("/api/inscricoes", json={"contato": "x"})
    assert terceira.status_code == 429
    assert terceira.headers.get("retry-after") == "60"


def test_limite_de_taxa_por_ip_independente(monkeypatch, _limpar):
    monkeypatch.setenv("LIMITE_INSCRICOES_POR_MINUTO", "1")
    get_settings.cache_clear()
    with _cliente() as client:
        primeira = client.post("/api/inscricoes", json={"contato": "x"})
        segunda = client.post(
            "/api/inscricoes",
            json={"contato": "x"},
            headers={"X-Forwarded-For": "203.0.113.7"},
        )
        terceira = client.post(
            "/api/inscricoes",
            json={"contato": "x"},
            headers={"X-Forwarded-For": "203.0.113.7"},
        )
    assert primeira.status_code == 422
    assert segunda.status_code == 422
    assert terceira.status_code == 429


def test_limite_zero_desabilita(monkeypatch, _limpar):
    monkeypatch.setenv("LIMITE_INSCRICOES_POR_MINUTO", "0")
    get_settings.cache_clear()
    with _cliente() as client:
        for _ in range(8):
            assert client.post("/api/inscricoes", json={"contato": "x"}).status_code == 422


def test_limite_de_simulacao(monkeypatch, _limpar):
    monkeypatch.setenv("LIMITE_SIMULACAO_POR_MINUTO", "1")
    get_settings.cache_clear()
    with _cliente() as client:
        assert client.post(
            "/api/inscricoes/simular-whatsapp", json={"contato": "x"}
        ).status_code in (422, 404)
        segunda = client.post("/api/inscricoes/simular-whatsapp", json={"contato": "x"})
    assert segunda.status_code == 429


def test_limite_de_dnbr(monkeypatch, _limpar):
    monkeypatch.setenv("LIMITE_DNBR_POR_MINUTO", "1")
    get_settings.cache_clear()
    with _cliente() as client:
        primeira = client.post("/api/dnbr/avaliar", json={})
        segunda = client.post("/api/dnbr/avaliar", json={})
    # payload vazio pode ser 422 (validação), mas a 2ª chamada bate no limite
    assert segunda.status_code == 429
    assert primeira.status_code in (422, 500, 429)


def test_ip_cliente_prefere_primeiro_xff(_limpar):
    scope = {
        "type": "http",
        "headers": [(b"x-forwarded-for", b"198.51.100.9, 10.0.0.1")],
        "client": ("127.0.0.1", 1234),
    }
    assert protecao.ip_cliente(Request(scope)) == "198.51.100.9"


def test_ip_cliente_usa_par_direto_sem_xff(_limpar):
    scope = {"type": "http", "headers": [], "client": ("172.16.0.9", 5555)}
    assert protecao.ip_cliente(Request(scope)) == "172.16.0.9"


def test_ip_cliente_sem_origem(_limpar):
    scope = {"type": "http", "headers": [], "client": None}
    assert protecao.ip_cliente(Request(scope)) == "desconhecido"
