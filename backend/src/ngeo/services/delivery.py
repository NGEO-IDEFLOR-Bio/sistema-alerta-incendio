"""Entrega multi-canal (F4) — registry de canais.

Cada canal implementa a interface `CanalEntrega`. Toda tentativa de entrega é
registrada em `entregas` (append-only) pelo orquestrador; aqui fica só o envio.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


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
