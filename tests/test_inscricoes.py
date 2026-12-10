"""Testes do auto-cadastro de destinatários e da simulação de WhatsApp.

Rodam **sem Postgres**: a API usa as funções de `services.inscricoes`, que são
substituídas por stubs; a lógica de normalização, elegibilidade e entrega é
exercitada de verdade.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient
from ngeo.api import inscricoes as api_inscricoes
from ngeo.core.config import get_settings
from ngeo.db.orm import Entrega, InscricaoAlerta
from ngeo.main import create_app
from ngeo.services import inscricoes as svc
from ngeo.services import protecao
from ngeo.services.delivery import TERMOS_PROIBIDOS, ResultadoEntrega, entregar_alerta
from ngeo.services.inscricoes import (
    SEVERIDADE_ORDEM,
    inscritos_elegiveis,
    normalizar_contato,
    numero_whatsapp,
)

# --------------------------------------------------------------------------- #
# Stubs de sessão (sem banco)
# --------------------------------------------------------------------------- #


class _SessaoFalsa:
    def __init__(self) -> None:
        self.entregas: list[Entrega] = []
        self.commits = 0
        self.inscricoes: list[InscricaoAlerta] = []

    def query(self, modelo):  # noqa: ANN001, ANN201
        return _QueryFalsa(self, modelo)

    def add(self, obj: object) -> None:
        if isinstance(obj, Entrega):
            self.entregas.append(obj)

    def commit(self) -> None:
        self.commits += 1

    def close(self) -> None:
        pass


class _QueryFalsa:
    def __init__(self, sessao: _SessaoFalsa, modelo) -> None:  # noqa: ANN001
        self.sessao = sessao
        self.modelo = modelo

    def filter(self, *args: object, **kwargs: object) -> _QueryFalsa:
        return self

    def order_by(self, *args: object) -> _QueryFalsa:
        return self

    def all(self) -> list:
        if self.modelo is InscricaoAlerta:
            return list(self.sessao.inscricoes)
        return []

    def first(self):
        if self.modelo is Entrega:
            return self.sessao.entregas[0] if self.sessao.entregas else None
        return None


class _CanalFalso:
    nome = "whatsapp"

    def __init__(self) -> None:
        self.envios: list[tuple[str, str, str]] = []

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega:
        self.envios.append((destinatario, assunto, corpo))
        return ResultadoEntrega("enviado", resposta_http=200)


def _cliente(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    app = create_app()
    app.dependency_overrides[api_inscricoes.get_session] = lambda: _SessaoFalsa()
    return TestClient(app)


@pytest.fixture(autouse=True)
def _protecao_desligada(monkeypatch: pytest.MonkeyPatch):
    """Estes testes cobrem a lógica de inscrição: limites de taxa fora e
    auditoria sem credencial (o GET protegido é testado em test_protecao.py)."""
    protecao.reset_limites()
    monkeypatch.setenv("LIMITE_INSCRICOES_POR_MINUTO", "0")
    monkeypatch.setenv("LIMITE_SIMULACAO_POR_MINUTO", "0")
    monkeypatch.delenv("ADMIN_BASIC_AUTH", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _inscricao(**overrides: object) -> InscricaoAlerta:
    base = {
        "id": 7,
        "nome": "Maria Gestora",
        "contato": "91999999999",
        "canal": "whatsapp",
        "ucs_ids": [1, 2],
        "gerencias_ids": [],
        "severidade_min": "alta",
        "ativo": True,
        "criado_em": datetime.now(UTC),
    }
    base.update(overrides)
    return InscricaoAlerta(**base)


# --------------------------------------------------------------------------- #
# 1. Criação válida
# --------------------------------------------------------------------------- #


def test_cria_inscricao_valida(monkeypatch: pytest.MonkeyPatch) -> None:
    persistido: dict = {}

    monkeypatch.setattr(svc, "ucs_inexistentes", lambda session, ids: [])

    def _criar(session, dados):  # noqa: ANN001, ANN202
        persistido.update(dados)
        return _inscricao(**dados)

    monkeypatch.setattr(svc, "criar_inscricao", _criar)

    with _cliente(monkeypatch) as client:
        resposta = client.post(
            "/api/inscricoes",
            json={
                "nome": "  Maria   Gestora ",
                "contato": "(91) 99999-9999",
                "canal": "whatsapp",
                "ucs_ids": [2, 1, 1],
                "severidade_min": "media",
            },
        )

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["contato"] == "91999999999"
    assert corpo["ucs_ids"] == [1, 2]
    assert corpo["ativo"] is True
    assert persistido["nome"] == "Maria Gestora"
    assert persistido["severidade_min"] == "media"


def test_lista_inscricoes_ativas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "listar_ativas", lambda session: [_inscricao(id=3)])
    monkeypatch.setenv("ADMIN_BASIC_AUTH", "auditor:segredo-teste")
    get_settings.cache_clear()
    try:
        with _cliente(monkeypatch) as client:
            credencial = base64.b64encode(b"auditor:segredo-teste").decode("ascii")
            resposta = client.get(
                "/api/inscricoes", headers={"Authorization": f"Basic {credencial}"}
            )
        assert resposta.status_code == 200
        assert resposta.json()[0]["id"] == 3
    finally:
        get_settings.cache_clear()


# --------------------------------------------------------------------------- #
# 2. Contato inválido / sem UCs
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "payload",
    [
        {
            "nome": "Ana",
            "contato": "1234",
            "canal": "whatsapp",
            "ucs_ids": [1],
        },
        {
            "nome": "Ana",
            "contato": "sem-arroba.example.com",
            "canal": "email",
            "ucs_ids": [1],
        },
        {
            "nome": "Ana",
            "contato": "91999999999",
            "canal": "whatsapp",
            "ucs_ids": [],
        },
        {
            "nome": "A",
            "contato": "91999999999",
            "canal": "whatsapp",
            "ucs_ids": [1],
        },
    ],
)
def test_rejeita_dados_invalidos(payload: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    # Se a validação falhar antes da rota, o banco nunca é tocado.
    monkeypatch.setattr(
        svc,
        "ucs_inexistentes",
        lambda session, ids: pytest.fail("nao deveria consultar UCs"),
    )
    with _cliente(monkeypatch) as client:
        resposta = client.post("/api/inscricoes", json=payload)
    assert resposta.status_code == 422


# --------------------------------------------------------------------------- #
# 3. UC inexistente
# --------------------------------------------------------------------------- #


def test_rejeita_uc_inexistente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "ucs_inexistentes", lambda session, ids: [999])
    with _cliente(monkeypatch) as client:
        resposta = client.post(
            "/api/inscricoes",
            json={
                "nome": "Carlos Brigadista",
                "contato": "91988887777",
                "canal": "whatsapp",
                "ucs_ids": [999],
            },
        )
    assert resposta.status_code == 422
    assert resposta.json()["detail"]["ucs_ids_inexistentes"] == [999]


class _ResultadoUcs:
    def __init__(self, valores: list[int]) -> None:
        self._valores = valores

    def scalars(self) -> _ResultadoUcs:
        return self

    def all(self) -> list[int]:
        return self._valores


class _SessaoUcs:
    def execute(self, *args: object, **kwargs: object) -> _ResultadoUcs:
        return _ResultadoUcs([1, 2])


def test_ucs_inexistentes_consulta_real() -> None:
    assert svc.ucs_inexistentes(_SessaoUcs(), [2, 1, 999]) == [999]


# --------------------------------------------------------------------------- #
# 4. Simulação de WhatsApp
# --------------------------------------------------------------------------- #


def _alerta_dict(**overrides: object) -> dict:
    base = {
        "id": "11111111-2222-3333-4444-555555555555",
        "tipo": "FOCO_EM_UC",
        "gerencia_id": "GRCN-I",
        "uc_id": 1,
        "uc_nome": "UC Teste",
        "severidade": "alta",
        "confianca": "media",
        "possivel_falso_positivo": False,
        "n_focos": 2,
        "fontes_concordantes": ["FIRMS_VIIRS"],
        "zona_sigla": "ZA",
        "zona_texto": "Zona de amortecimento",
        "zona_disponivel": True,
        "gerado_em": datetime(2026, 11, 17, 12, 0, tzinfo=UTC),
        "lat": -1.5,
        "lon": -52.0,
    }
    base.update(overrides)
    return base


def test_simulacao_whatsapp_gera_link_e_mensagem_factual(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        svc,
        "alerta_para_simulacao",
        lambda session, alerta_id: _alerta_dict(),
    )
    with _cliente(monkeypatch) as client:
        resposta = client.post(
            "/api/inscricoes/simular-whatsapp",
            json={"contato": "+55 (91) 99999-9999"},
        )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["wa_link"].startswith("https://wa.me/5591999999999?text=")

    mensagem = corpo["mensagem"]
    assert "FOCO DETECTADO" in mensagem
    assert "UC Teste" in mensagem

    # Nada instrutivo no corpo nem no texto do link (D-011).
    texto_link = unquote(corpo["wa_link"].split("text=", 1)[1])
    for termo in TERMOS_PROIBIDOS:
        assert termo not in mensagem.lower()
        assert termo not in texto_link.lower()


def test_simulacao_sem_alerta_retorna_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "alerta_para_simulacao", lambda session, alerta_id: None)
    with _cliente(monkeypatch) as client:
        resposta = client.post(
            "/api/inscricoes/simular-whatsapp",
            json={"contato": "91999999999"},
        )
    assert resposta.status_code == 404


def test_numero_whatsapp_nao_duplica_ddi() -> None:
    assert numero_whatsapp("(91) 99999-9999") == "91999999999"
    assert numero_whatsapp("+55 91 99999-9999") == "91999999999"
    assert normalizar_contato("(91) 99999-9999", "whatsapp") == "91999999999"
    assert normalizar_contato("  Fulano@Example.COM ", "email") == "fulano@example.com"


# --------------------------------------------------------------------------- #
# 5. Entrega ao inscrito
# --------------------------------------------------------------------------- #


def test_entregar_alerta_para_inscrito_registra_entrega() -> None:
    sessao = _SessaoFalsa()
    sessao.inscricoes = [_inscricao(severidade_min="alta", contato="(91) 99999-9999", ucs_ids=[1])]
    canal = _CanalFalso()
    from ngeo.services.delivery import RegistroCanais

    registro = RegistroCanais()
    registro.registrar(canal)

    alerta = _alerta_dict(severidade="alta", uc_id=1, gerencia_id="GRCN-I")
    resultado = entregar_alerta(sessao, alerta, registro)

    assert len(resultado) == 1
    entrega = sessao.entregas[0]
    assert entrega.canal == "whatsapp"
    assert entrega.destinatario == "5591999999999"  # DDI para a Meta Cloud API
    assert entrega.status == "enviado"
    assert entrega.alerta_id == alerta["id"]
    assert canal.envios[0][0] == "5591999999999"

    # Idempotência: novo despacho não duplica (mesmo alerta/canal/contato).
    segundo = entregar_alerta(sessao, alerta, registro)
    assert segundo == []
    assert len(sessao.entregas) == 1


def test_inscrito_abaixo_da_severidade_nao_recebe() -> None:
    sessao = _SessaoFalsa()
    sessao.inscricoes = [_inscricao(severidade_min="critica", ucs_ids=[1])]
    elegiveis = inscritos_elegiveis(sessao, _alerta_dict(severidade="alta", uc_id=1))
    assert elegiveis == []
    assert SEVERIDADE_ORDEM["critica"] > SEVERIDADE_ORDEM["alta"]


def test_inscrito_por_gerencia_e_por_uc() -> None:
    sessao = _SessaoFalsa()
    sessao.inscricoes = [
        _inscricao(id=1, ucs_ids=[1], gerencias_ids=[], severidade_min="baixa"),
        _inscricao(id=2, ucs_ids=[], gerencias_ids=["GRCN-I"], severidade_min="baixa"),
    ]
    elegiveis = inscritos_elegiveis(
        sessao, _alerta_dict(severidade="baixa", uc_id=1, gerencia_id="GRCN-I")
    )
    assert {i.id for i in elegiveis} == {1, 2}
