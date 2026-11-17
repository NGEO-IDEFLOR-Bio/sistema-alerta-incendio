"""Esquemas de requisição e resposta para nowcast de propagação (F7)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SimulacaoPropagacaoRequest(BaseModel):
    """Parâmetros de entrada para simulação de propagação."""

    lat: float = Field(..., description="Latitude do foco/ignição")
    lon: float = Field(..., description="Longitude do foco/ignição")
    vento_ms: float = Field(3.5, ge=0.0, le=50.0, description="Velocidade do vento (m/s)")
    vento_origem_deg: float = Field(
        90.0, ge=0.0, le=360.0, description="Direção de onde o vento sopra (graus azimute)"
    )
    taxa_base_kmh: float = Field(
        0.25, ge=0.01, le=10.0, description="Taxa de avanço base sem vento (km/h)"
    )
    frp_mw: float | None = Field(None, ge=0.0, description="Potência radiativa (MW)")
    horizontes_horas: list[int] = Field(
        default_factory=lambda: [6, 12, 24], description="Horizontes de projeção em horas"
    )
