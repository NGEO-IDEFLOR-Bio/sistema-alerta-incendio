"""Testes da entrega multi-canal (F4)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from ngeo.services.delivery import (
    TERMOS_PROIBIDOS,
    EmailCanal,
    RegistroCanais,
    WebhookCanal,
    WhatsAppCanal,
    entregar_alerta,
    renderizar_alerta,
)
from test_inscricoes import _SessaoFalsa


def _alerta(**overrides):
    base = {
        "id": "11111111-2222-3333-4444-555555555555",
        "tipo": "FOCO_EM_UC",
        "gerencia_id": "GRCN-I",
        "uc_nome": "UC Teste",
        "severidade": "alta",
        "confianca": "media",
        "n_focos": 3,
        "fontes_concordantes": ["FIRMS_VIIRS"],
        "zona_sigla": "ZA",
        "zona_texto": "Zona de amortecimento",
        "zona_disponivel": True,
        "possivel_falso_positivo": False,
        "lat": -1.5,
        "lon": -52.0,
        "gerado_em": None,
    }
    base.update(overrides)
    return base


def test_registro_canais() -> None:
    r = RegistroCanais()
    assert r.listar() == []
    r.registrar(EmailCanal(host="smtp.example.com"))
    assert r.obter("email") is not None
    assert "email" in r.listar()


def test_email_canal_sucesso() -> None:
    canal = EmailCanal(host="smtp.example.com", port=587, user="u", password="p")
    fake_server = MagicMock()
    with patch("ngeo.services.delivery.smtplib.SMTP", return_value=fake_server):
        # SMTP usado como context manager
        fake_server.__enter__.return_value = fake_server
        res = canal.enviar("dest@example.com", "assunto", "corpo")
    assert res.status == "enviado"
    assert fake_server.send_message.called


def test_email_canal_erro() -> None:
    canal = EmailCanal(host="smtp.example.com")
    with patch("ngeo.services.delivery.smtplib.SMTP", side_effect=RuntimeError("boom")):
        res = canal.enviar("dest@example.com", "assunto", "corpo")
    assert res.status == "erro"
    assert "boom" in (res.erro or "")


def test_email_nao_configurado() -> None:
    canal = EmailCanal(host="")
    res = canal.enviar("dest@example.com", "a", "b")
    assert res.status == "erro"


def test_whatsapp_socket_pronto() -> None:
    res = WhatsAppCanal().enviar("5591999999999", "a", "b")
    assert res.status == "erro"
    assert "nao configurado" in (res.erro or "")


def test_whatsapp_meta_cloud_sucesso() -> None:
    canal = WhatsAppCanal(token="tok", phone_number_id="123456")
    fake_resp = MagicMock()
    fake_resp.status = 200
    fake_resp.__enter__.return_value = fake_resp
    with patch("ngeo.services.delivery.urllib.request.urlopen", return_value=fake_resp) as m:
        res = canal.enviar("5591999999999", "FOCO DETECTADO", "UC Teste")
    assert res.status == "enviado"
    assert res.resposta_http == 200
    assert m.called


def test_renderizar_alerta_fatos_e_utm() -> None:
    assunto, corpo = renderizar_alerta(_alerta())
    assert "FOCO DETECTADO" in assunto
    assert "UC Teste" in corpo
    assert "ZA" in corpo
    assert "Posição" in corpo
    assert "EPSG:" in corpo
    # termos proibidos ausentes
    low = corpo.lower()
    for termo in TERMOS_PROIBIDOS:
        assert termo not in low, termo


def test_renderizar_alerta_com_municipio() -> None:
    _, corpo = renderizar_alerta(_alerta(municipio="Cachoeira do Arari"))
    assert "Município .. Cachoeira do Arari" in corpo
    low = corpo.lower()
    for termo in TERMOS_PROIBIDOS:
        assert termo not in low, termo


def test_renderizar_alerta_sem_municipio_omite_linha() -> None:
    _, corpo = renderizar_alerta(_alerta())
    assert "Município" not in corpo


class _ResultadoMunicipio:
    def __init__(self, nome: str | None):
        self._nome = nome

    def scalar(self):
        return self._nome


class _SessaoMunicipio(_SessaoFalsa):
    """`_SessaoFalsa` (configs/inscritos emulados) + `execute` do município."""

    def __init__(self, nome: str | None = None, inscricao=None):
        super().__init__()
        if inscricao is not None:
            self.inscricoes = [inscricao]
        self._nome = nome

    def execute(self, *args: object, **kwargs: object):
        return _ResultadoMunicipio(self._nome)


class _CanalGravador:
    nome = "whatsapp"

    def __init__(self):
        self.envios: list[tuple[str, str, str]] = []

    def enviar(self, destinatario, assunto, corpo):  # noqa: ANN001, ANN202
        from ngeo.services.delivery import ResultadoEntrega

        self.envios.append((destinatario, assunto, corpo))
        return ResultadoEntrega("enviado", resposta_http=200)


def _registro_com_canal(canal) -> RegistroCanais:
    registro = RegistroCanais()
    registro.registrar(canal)
    return registro


def test_entregar_alerta_inclui_municipio_resolvido_da_sessao() -> None:
    from shapely.geometry import Point
    from test_inscricoes import _inscricao

    sessao = _SessaoMunicipio("Cachoeira do Arari", _inscricao(ucs_ids=[1], severidade_min="baixa"))
    canal = _CanalGravador()
    alerta = _alerta(geom=Point(-52.0, -1.5), uc_id=1, severidade="alta")

    resultado = entregar_alerta(sessao, alerta, _registro_com_canal(canal))

    assert resultado
    corpo = canal.envios[0][2]
    assert "Município .. Cachoeira do Arari" in corpo
    low = corpo.lower()
    for termo in TERMOS_PROIBIDOS:
        assert termo not in low, termo


def test_entregar_alerta_sem_municipio_omite_linha_e_nao_quebra() -> None:
    """Sessão sem `execute` (testes sem PostGIS) omite a linha e entrega normal."""
    from shapely.geometry import Point
    from test_inscricoes import _inscricao

    sessao = _SessaoFalsa()
    sessao.inscricoes = [_inscricao(ucs_ids=[1], severidade_min="baixa")]
    canal = _CanalGravador()
    alerta = _alerta(geom=Point(-52.0, -1.5), uc_id=1, severidade="alta")

    resultado = entregar_alerta(sessao, alerta, _registro_com_canal(canal))

    assert resultado
    assert "Município" not in canal.envios[0][2]


def test_renderizar_alerta_sem_termos_proibidos() -> None:
    assunto, corpo = renderizar_alerta(
        _alerta(possivel_falso_positivo=True, link_mapa="https://ngeo.local/alerta/1")
    )
    low = (assunto + "\n" + corpo).lower()
    for termo in TERMOS_PROIBIDOS:
        assert termo not in low
    assert "ref_plano" not in low


def test_renderizar_alerta_propagacao() -> None:
    alerta_prop = _alerta(
        tipo="PROPAGACAO",
        tempo_impacto_horas=6,
        severidade="critica",
    )
    assunto, corpo = renderizar_alerta(alerta_prop)
    assert "PROPAGAÇÃO ESTIMADA" in assunto
    assert "CRITICA" in assunto
    assert "impacto estimado em ~6 h" in corpo


def test_webhook_canal_erro_url_invalida() -> None:
    canal = WebhookCanal(timeout=1)
    res = canal.enviar("http://127.0.0.1:1/nao-existe", "a", "b")
    assert res.status == "erro"
