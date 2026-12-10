"""Entrega multi-canal (F4)  -  registry, canais e template.

Cada canal implementa a interface `CanalEntrega`. Toda tentativa de entrega é
registrada em `entregas` (append-only) pelo orquestrador; aqui ficam o envio e
o template do alerta (só fatos, D-011).
"""

from __future__ import annotations

import json
import smtplib
import ssl
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from typing import Any, Protocol

from pyproj import Transformer

from ngeo.core.config import get_settings
from ngeo.services.inscricoes import SEVERIDADE_ORDEM, inscritos_elegiveis, numero_whatsapp
from ngeo.services.municipios import nome_municipio_da_geom

# Termos proibidos no corpo do alerta (D-011). Contrato testado em test_delivery.
TERMOS_PROIBIDOS: tuple[str, ...] = (
    "verifique antes de agir",
    "atenção",
    "recomenda-se",
    "recomendamos",
    "saiba mais",
    "quem é o responsável",
    "lembrete",
    "tutorial",
    "instrução",
)


@dataclass
class ResultadoEntrega:
    status: str  # 'enviado' | 'erro'
    resposta_http: int | None = None
    erro: str | None = None


class CanalEntrega(Protocol):
    nome: str

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega: ...


class RegistroCanais:
    def __init__(self) -> None:
        self._canais: dict[str, CanalEntrega] = {}

    def registrar(self, canal: CanalEntrega) -> None:
        self._canais[canal.nome] = canal

    def obter(self, nome: str) -> CanalEntrega | None:
        return self._canais.get(nome)

    def listar(self) -> list[str]:
        return sorted(self._canais)


class EmailCanal:
    nome = "email"

    def __init__(
        self,
        host: str = "",
        port: int = 587,
        user: str = "",
        password: str = "",
        from_addr: str = "",
        use_tls: bool = True,
        timeout: int = 30,
    ) -> None:
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.from_addr = from_addr or user
        self.use_tls = use_tls
        self.timeout = timeout

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega:
        if not self.host:
            return ResultadoEntrega("erro", erro="smtp nao configurado")
        msg = EmailMessage()
        msg["From"] = self.from_addr
        msg["To"] = destinatario
        msg["Subject"] = assunto
        msg.set_content(corpo)
        try:
            if self.use_tls:
                with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                    server.starttls(context=ssl.create_default_context())
                    if self.user:
                        server.login(self.user, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
                    if self.user:
                        server.login(self.user, self.password)
                    server.send_message(msg)
            return ResultadoEntrega("enviado")
        except Exception as exc:  # noqa: BLE001
            return ResultadoEntrega("erro", erro=str(exc))


class WebhookCanal:
    nome = "webhook"

    def __init__(self, timeout: int = 30) -> None:
        self.timeout = timeout

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega:
        # `destinatario` = URL do webhook.
        payload = json.dumps({"assunto": assunto, "corpo": corpo}).encode("utf-8")
        req = urllib.request.Request(
            destinatario,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return ResultadoEntrega("enviado", resposta_http=getattr(resp, "status", None))
        except Exception as exc:  # noqa: BLE001
            return ResultadoEntrega("erro", erro=str(exc))


class TelegramCanal:
    nome = "telegram"

    def __init__(self, bot_token: str = "", timeout: int = 30) -> None:
        self.bot_token = bot_token
        self.timeout = timeout

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega:
        if not self.bot_token:
            return ResultadoEntrega("erro", erro="telegram nao configurado")
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = json.dumps({"chat_id": destinatario, "text": f"{assunto}\n\n{corpo}"}).encode(
            "utf-8"
        )
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return ResultadoEntrega("enviado", resposta_http=getattr(resp, "status", None))
        except Exception as exc:  # noqa: BLE001
            return ResultadoEntrega("erro", erro=str(exc))


class WhatsAppCanal:
    """Canal WhatsApp via Meta Cloud API (pronto para receber token/numero)."""

    nome = "whatsapp"

    def __init__(
        self,
        token: str = "",
        phone_number_id: str = "",
        api_version: str = "v20.0",
        timeout: int = 30,
    ) -> None:
        self.token = token
        self.phone_number_id = phone_number_id
        self.api_version = api_version
        self.timeout = timeout

    def enviar(self, destinatario: str, assunto: str, corpo: str) -> ResultadoEntrega:
        if not self.token or not self.phone_number_id:
            return ResultadoEntrega("erro", erro="whatsapp nao configurado")
        url = f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/messages"
        payload = json.dumps(
            {
                "messaging_product": "whatsapp",
                "to": destinatario,
                "type": "text",
                "text": {"body": f"{assunto}\n\n{corpo}"},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.token}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return ResultadoEntrega("enviado", resposta_http=getattr(resp, "status", None))
        except Exception as exc:  # noqa: BLE001
            return ResultadoEntrega("erro", erro=str(exc))


def criar_registro_padrao() -> RegistroCanais:
    """Instancia o registry com todos os canais a partir das settings."""
    settings = get_settings()
    reg = RegistroCanais()
    reg.registrar(
        EmailCanal(
            host=settings.smtp_host,
            port=settings.smtp_port,
            user=settings.smtp_user,
            password=settings.smtp_password,
            from_addr=settings.smtp_from,
            use_tls=settings.smtp_use_tls,
        )
    )
    reg.registrar(WebhookCanal())
    reg.registrar(TelegramCanal(bot_token=settings.telegram_bot_token))
    reg.registrar(
        WhatsAppCanal(
            token=settings.whatsapp_token,
            phone_number_id=settings.whatsapp_phone_number_id,
        )
    )
    return reg


def _attr(obj: Any, nome: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(nome, default)
    return getattr(obj, nome, default)


def _utm(lat: float, lon: float) -> tuple[int, float, float]:
    zone = int((lon + 180.0) / 6.0) + 1
    epsg = (32700 if lat < 0 else 32600) + zone
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    easting, northing = transformer.transform(lon, lat)
    return epsg, float(easting), float(northing)


def _posicao(alerta: Any) -> tuple[float | None, float | None]:
    lat = _attr(alerta, "lat", None)
    lon = _attr(alerta, "lon", None)
    if lat is None or lon is None:
        geom = _attr(alerta, "geom", None)
        if geom is not None:
            # geoalchemy2 WKB / shapely-like
            try:
                lat = float(geom.y) if hasattr(geom, "y") else None
                lon = float(geom.x) if hasattr(geom, "x") else None
            except (TypeError, ValueError):
                lat, lon = None, None
    return lat, lon


def renderizar_alerta(alerta: Any) -> tuple[str, str]:
    """Gera (assunto, corpo)  -  só fatos (D-011). Coordenada decimal + UTM."""
    uc_nome = _attr(alerta, "uc_nome", None) or "UC nao informada"
    severidade = str(_attr(alerta, "severidade", "")).upper()
    confianca = str(_attr(alerta, "confianca", "")).upper()
    n_focos = _attr(alerta, "n_focos", 0)
    fontes = _attr(alerta, "fontes_concordantes", None) or []
    zona_sigla = _attr(alerta, "zona_sigla", None)
    zona_texto = _attr(alerta, "zona_texto", None)
    zona_disponivel = bool(_attr(alerta, "zona_disponivel", False))
    pfp = bool(_attr(alerta, "possivel_falso_positivo", False))
    tipo = _attr(alerta, "tipo", None)
    gerado_em = _attr(alerta, "gerado_em", None)
    if isinstance(gerado_em, datetime):
        data_txt = gerado_em.strftime("%d/%m/%Y %H:%M")
    else:
        data_txt = str(gerado_em) if gerado_em else ""

    rotulo_cabecalho = "PROPAGAÇÃO ESTIMADA" if tipo == "PROPAGACAO" else "FOCO DETECTADO"
    assunto = f"{rotulo_cabecalho}  -  {uc_nome}  -  {severidade}"

    linhas: list[str] = []
    linhas.append(f"{rotulo_cabecalho}  -  {data_txt} BRT".strip())
    linhas.append(f"UC ........ {uc_nome}")
    if zona_disponivel and (zona_sigla or zona_texto):
        linhas.append(f"Zona ....... {zona_sigla or ''} {zona_texto or ''}".rstrip())
    municipio = _attr(alerta, "municipio", None)
    if municipio:
        linhas.append(f"Município .. {municipio}")
    lat, lon = _posicao(alerta)
    if lat is not None and lon is not None:
        epsg, e, n = _utm(lat, lon)
        linhas.append(f"Posição .... {lat:.5f}, {lon:.5f}  (EPSG:{epsg} E={e:.0f} N={n:.0f})")
    else:
        linhas.append("Posição .... (indisponivel)")
    linhas.append(f"Severidade . {severidade}   Confiança: {confianca}")
    tempo_impacto = _attr(alerta, "tempo_impacto_horas", None)
    if tempo_impacto:
        linhas.append(f"Alcance .... impacto estimado em ~{tempo_impacto} h")
    if pfp:
        linhas.append("Possível falso positivo: sim")
    linhas.append(f"Focos ...... {n_focos}   Fontes: {', '.join(fontes) if fontes else '-'}")
    drivers = _attr(alerta, "shap_drivers", None) or []
    if drivers:
        drv_txt = ", ".join(
            f"{d.get('feature')} ({float(d.get('mean_shap', 0.0)):+.3f})" for d in drivers[:3]
        )
        linhas.append(f"Drivers .... {drv_txt}")
    link = _attr(alerta, "link_mapa", None)
    if link:
        linhas.append(f"[ abrir no mapa ] {link}")

    corpo = "\n".join(linhas)
    return assunto, corpo


def registrar_canais_padrao(registro: RegistroCanais) -> RegistroCanais:
    """Registra os canais conhecidos. Email só se configurado (pode ficar vazio)."""
    settings = get_settings()
    registro.registrar(
        EmailCanal(
            host=settings.smtp_host,
            port=settings.smtp_port,
            user=settings.smtp_user,
            password=settings.smtp_password,
            from_addr=settings.smtp_from,
            use_tls=settings.smtp_use_tls,
        )
    )
    registro.registrar(WebhookCanal())
    registro.registrar(TelegramCanal())
    registro.registrar(WhatsAppCanal())
    return registro


def _despachar(
    session: Any,
    alerta_id: Any,
    canal_nome: str,
    destinatario: str,
    assunto: str,
    corpo: str,
    registro: RegistroCanais,
) -> Any | None:
    """Envia e registra uma entrega. `None` quando já houve envio com sucesso."""
    from ngeo.db.orm import Entrega

    existente = (
        session.query(Entrega)
        .filter(Entrega.alerta_id == alerta_id)
        .filter(Entrega.canal == canal_nome)
        .filter(Entrega.destinatario == destinatario)
        .filter(Entrega.status == "enviado")
        .first()
    )
    if existente is not None:
        return None

    canal = registro.obter(canal_nome)
    if canal is None:
        entrega = Entrega(
            alerta_id=alerta_id,
            canal=canal_nome,
            destinatario=destinatario,
            status="erro",
            erro="canal nao registrado",
        )
    else:
        res = canal.enviar(destinatario, assunto, corpo)
        entrega = Entrega(
            alerta_id=alerta_id,
            canal=canal_nome,
            destinatario=destinatario,
            status=res.status,
            resposta_http=res.resposta_http,
            erro=res.erro,
        )
    session.add(entrega)
    session.commit()
    return entrega


def entregar_alerta(session: Any, alerta: Any, registro: RegistroCanais) -> list[Any]:
    """Orquestra a entrega de um alerta.

    Duas origens de destinatário:
    - protocolos por gerência em `config_alerta` (D-007);
    - auto-cadastro em `inscricoes_alertas` (UC/gerência + severidade mínima).

    Registra toda tentativa em `entregas` (append-only). Idempotente para o par
    (alerta_id, canal, destinatário): não reenvia se já houver `enviado`.
    """
    from ngeo.db.orm import ConfigAlerta

    configs = (
        session.query(ConfigAlerta)
        .filter(ConfigAlerta.gerencia_id == _attr(alerta, "gerencia_id"))
        .filter(ConfigAlerta.tipo_alerta == _attr(alerta, "tipo"))
        .filter(ConfigAlerta.ativo.is_(True))
        .all()
    )

    resultados: list[Any] = []
    municipio = nome_municipio_da_geom(session, _attr(alerta, "geom", None))
    if municipio is not None:
        if isinstance(alerta, dict):
            alerta["municipio"] = municipio
        else:
            # Atributo transitório: o ORM não mapeia município; o template o lê.
            alerta.municipio = municipio  # type: ignore[union-attr]
    assunto, corpo = renderizar_alerta(alerta)
    alerta_id = _attr(alerta, "id")

    for cfg in configs:
        sev_min = str(getattr(cfg, "severidade_min", "") or "").lower()
        sev_alerta = str(_attr(alerta, "severidade", "") or "").lower()
        abaixo = SEVERIDADE_ORDEM.get(sev_alerta, 0) < SEVERIDADE_ORDEM.get(sev_min, 0)
        if sev_min and sev_alerta and abaixo:
            continue

        canal_nome = str(getattr(cfg, "canal", "email"))
        for dest in list(getattr(cfg, "destinatarios", []) or []):
            if not dest:
                continue
            entrega = _despachar(session, alerta_id, canal_nome, dest, assunto, corpo, registro)
            if entrega is not None:
                resultados.append(entrega)

    for insc in inscritos_elegiveis(session, alerta):
        canal_nome = str(insc.canal)
        contato = str(insc.contato)
        # WhatsApp/Meta exige o número em formato internacional.
        destinatario = f"55{numero_whatsapp(contato)}" if canal_nome == "whatsapp" else contato
        if not destinatario:
            continue
        entrega = _despachar(session, alerta_id, canal_nome, destinatario, assunto, corpo, registro)
        if entrega is not None:
            resultados.append(entrega)

    return resultados
