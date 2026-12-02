"""Esquemas de auto-cadastro de destinatários e simulação de WhatsApp."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ngeo.services.inscricoes import normalizar_contato

Canal = Literal["whatsapp", "email", "telegram"]
SeveridadeMin = Literal["baixa", "media", "alta", "critica"]

_RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RE_WHATSAPP = re.compile(r"^\d{10,13}$")


class InscricaoCreate(BaseModel):
    """Dados que o próprio destinatário informa no dashboard."""

    nome: str = Field(..., min_length=2, max_length=200)
    contato: str = Field(..., min_length=3, max_length=200)
    canal: Canal = "whatsapp"
    ucs_ids: list[int] = Field(default_factory=list)
    cpas_ids: list[int] = Field(default_factory=list)
    gerencias_ids: list[str] = Field(default_factory=list)
    severidade_min: SeveridadeMin = "baixa"

    @field_validator("nome")
    @classmethod
    def _nome_limpo(cls, valor: str) -> str:
        nome = " ".join(valor.split())
        if len(nome) < 2:
            raise ValueError("nome deve ter ao menos 2 caracteres")
        return nome

    @field_validator("ucs_ids", "cpas_ids")
    @classmethod
    def _ids_sem_duplicata(cls, valores: list[int]) -> list[int]:
        return sorted({int(v) for v in valores})

    @model_validator(mode="after")
    def _ao_menos_um_alvo(self) -> InscricaoCreate:
        if not self.ucs_ids and not self.cpas_ids:
            raise ValueError("selecione ao menos uma unidade de conservacao ou area de CPA")
        return self

    @field_validator("gerencias_ids")
    @classmethod
    def _gerencias_normalizadas(cls, valores: list[str]) -> list[str]:
        return sorted({v.strip() for v in valores if v and v.strip()})

    @model_validator(mode="after")
    def _contato_valido(self) -> InscricaoCreate:
        contato = normalizar_contato(self.contato, self.canal)
        if self.canal == "whatsapp" and not _RE_WHATSAPP.match(contato):
            raise ValueError("whatsapp deve ter de 10 a 13 digitos (DDD + numero)")
        if self.canal == "email" and not _RE_EMAIL.match(contato):
            raise ValueError("email invalido")
        if self.canal == "telegram" and not contato:
            raise ValueError("informe o chat_id ou @usuario do Telegram")
        self.contato = contato
        return self

    def dados_persistencia(self) -> dict:
        """Campos da tabela `inscricoes_alertas`."""
        return {
            "nome": self.nome,
            "contato": self.contato,
            "canal": self.canal,
            "ucs_ids": self.ucs_ids,
            "cpas_ids": self.cpas_ids,
            "gerencias_ids": self.gerencias_ids,
            "severidade_min": self.severidade_min,
        }


class InscricaoResponse(BaseModel):
    """Inscrição como fica registrada (auditoria técnica)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    contato: str
    canal: str
    ucs_ids: list[int]
    cpas_ids: list[int] = Field(default_factory=list)
    gerencias_ids: list[str]
    severidade_min: str
    ativo: bool
    criado_em: datetime

    @field_validator("cpas_ids", mode="before")
    @classmethod
    def _cpas_none_para_lista(cls, valor: list[int] | None) -> list[int]:
        return [] if valor is None else list(valor)


class SimulacaoWhatsAppRequest(BaseModel):
    """Pedido de link `wa.me` com o template oficial já formatado."""

    contato: str = Field(..., min_length=3, max_length=200)
    alerta_id: UUID | None = None

    @field_validator("contato")
    @classmethod
    def _whatsapp_valido(cls, valor: str) -> str:
        numero = normalizar_contato(valor, "whatsapp")
        if not _RE_WHATSAPP.match(numero):
            raise ValueError("whatsapp deve ter de 10 a 13 digitos (DDD + numero)")
        return numero
