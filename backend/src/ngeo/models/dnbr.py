"""Esquemas de requisição e resposta para confirmação dNBR (F8)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RequisicaoDnbr(BaseModel):
    """Parâmetros de entrada para cálculo de dNBR sob demanda."""

    lat: float = Field(..., description="Latitude central da ocorrência")
    lon: float = Field(..., description="Longitude central da ocorrência")
    data_foco: str = Field(..., description="Data estimada do fogo (YYYY-MM-DD)")
    raio_buffer_m: float = Field(
        3000.0, ge=500.0, le=20000.0, description="Raio de análise em torno do foco (metros)"
    )
    janela_pre_dias: int = Field(30, ge=5, le=90, description="Dias anteriores para mosaico pré")
    janela_pos_dias: int = Field(30, ge=2, le=90, description="Dias posteriores para mosaico pós")
    limite_nuvem_pct: float = Field(
        40.0, ge=0.0, le=100.0, description="Teto de cobertura de nuvem"
    )
