"""Contrato comum dos adapters de fonte de focos (PLANO_ARQUITETURA.md §6).

Um adapter sabe falar com **uma** fonte e devolve focos no **schema canônico**
(`FocoCanonico`). Nenhum consumidor deve saber de onde veio o foco além de
`fonte`/`produto`/`satelite`/`sensor`  -  e o `raw` preserva o payload original.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol


class AdapterError(RuntimeError):
    """Falha de um adapter (rede, chave ausente, payload inválido)."""


@dataclass(frozen=True)
class FocoCanonico:
    """Uma leitura de sensor no schema canônico (espelho de `focos`  -  §5.1)."""

    fonte: str
    produto: str
    acquisition_time: datetime
    lat: float
    lon: float
    raio_pixel_m: float

    sensor: str | None = None
    satelite: str | None = None
    satelite_codigo: str | None = None
    versao_produto: str | None = None

    bright_ti_k: float | None = None
    bright_ti_banda: str | None = None
    bright_ti2_k: float | None = None
    bright_ti2_banda: str | None = None

    frp_mw: float | None = None
    confianca: str | None = None  # canônico: low | nominal | high
    confianca_crua: str | None = None
    dia_noite: str | None = None  # 'D' | 'N'

    scan_angle: float | None = None
    track_angle: float | None = None
    posicao_terreno_corrigida: bool = True

    raw: dict[str, Any] = field(default_factory=dict)


class AdapterFocos(Protocol):
    """Contrato: fetch() devolve a lista de focos canônicos da fonte."""

    fonte: str

    def fetch(self) -> list[FocoCanonico]:
        """Coleta e normaliza. Levanta `AdapterError` em caso de falha."""
        ...
