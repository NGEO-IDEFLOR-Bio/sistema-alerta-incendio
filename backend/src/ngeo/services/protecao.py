"""Proteção cirúrgica dos endpoints expostos ao túnel público (#28).

Duas ferramentas, nada além delas:

- ``exigir_auditor``: HTTP Basic (credencial em ``ADMIN_BASIC_AUTH``) para
  ``GET /api/inscricoes``  -  lista nomes e contatos de inscritos (PII). Vazio
  no ``.env`` **fecha** o endpoint, nunca o abre.
- ``limitar_taxa``: janela fixa de 60 s por IP para os POSTs mutáveis/caro
  (criar inscrição, simular WhatsApp, dNBR sob demanda). Mitigação de abuso,
  não fronteira de segurança: o IP vem do primeiro salto de
  ``X-Forwarded-For`` (setado pelo nginx/cloudflared) quando presente.

O mapa, a leitura e o modal do gestor continuam sem login (D-011).
"""

from __future__ import annotations

import base64
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from ngeo.core.config import get_settings

#: Tamanho da janela fixa do limitador, em segundos.
JANELA_SEG = 60.0

_janelas: dict[str, deque[float]] = defaultdict(deque)
_trava = threading.Lock()


def reset_limites() -> None:
    """Limpa o estado do limitador (isolamento entre testes)."""
    with _trava:
        _janelas.clear()


def ip_cliente(request: Request) -> str:
    """IP do cliente: primeiro salto de ``X-Forwarded-For`` ou o par direto."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        primeiro = xff.split(",")[0].strip()
        if primeiro:
            return primeiro
    return request.client.host if request.client else "desconhecido"


def limitar_taxa(nome: str, limite_setting: str):
    """Fábrica de dependência: janela fixa por IP lida do Settings a cada chamada.

    ``limite_setting`` nomeia o campo inteiro de ``Settings`` (ex.
    ``limite_inscricoes_por_minuto``); ``<= 0`` desabilita o limite.
    """

    def dependencia(request: Request) -> None:
        maximo = int(getattr(get_settings(), limite_setting, 0))
        if maximo <= 0:
            return
        chave = f"{nome}|{ip_cliente(request)}"
        agora = time.monotonic()
        with _trava:
            janela = _janelas[chave]
            while janela and agora - janela[0] > JANELA_SEG:
                janela.popleft()
            if len(janela) >= maximo:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="limite de tentativas atingido; aguarde um instante",
                    headers={"Retry-After": "60"},
                )
            janela.append(agora)

    return dependencia


def _401() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="acesso restrito",
        headers={"WWW-Authenticate": 'Basic realm="ngeo-auditoria"'},
    )


def exigir_auditor(request: Request) -> None:
    """HTTP Basic contra ``ADMIN_BASIC_AUTH`` (``usuario:senha``).

    Sem credencial configurada o acesso fica fechado (401), nunca aberto.
    """
    esperado = get_settings().admin_basic_auth
    cabecalho = request.headers.get("authorization", "")
    if not esperado or not cabecalho.startswith("Basic "):
        raise _401()
    try:
        decodificado = base64.b64decode(cabecalho[len("Basic ") :]).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 - base64 inválido é só 401
        raise _401() from None
    if not secrets.compare_digest(decodificado, esperado):
        raise _401()


__all__ = ["JANELA_SEG", "exigir_auditor", "ip_cliente", "limitar_taxa", "reset_limites"]
