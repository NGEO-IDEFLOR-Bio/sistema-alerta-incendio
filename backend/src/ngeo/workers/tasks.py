"""Tasks Celery com isolamento de falha por adapter."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from ngeo.adapters.base import AdapterError, FocoCanonico
from ngeo.services.pipeline import (
    coletar_firms_modis,
    coletar_firms_viirs,
    coletar_fontes,
    coletar_goes,
    coletar_inpe,
    persistir_pipeline,
)
from ngeo.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _executar_coletor_isolado(nome: str, fn: Callable[[], list[FocoCanonico]]) -> dict[str, Any]:
    try:
        focos = fn()
        return {"fonte": nome, "status": "ok", "n_focos": len(focos)}
    except AdapterError as exc:
        logger.warning("Adapter %s falhou: %s", nome, exc)
        return {"fonte": nome, "status": "erro", "n_focos": 0, "erro": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Erro inesperado no adapter %s", nome)
        return {
            "fonte": nome,
            "status": "erro",
            "n_focos": 0,
            "erro": f"{type(exc).__name__}: {exc}",
        }


@celery_app.task(name="ngeo.workers.tasks.coletar_firms_viirs")
def coletar_firms_viirs_task() -> dict[str, Any]:
    return _executar_coletor_isolado("FIRMS VIIRS", coletar_firms_viirs)


@celery_app.task(name="ngeo.workers.tasks.coletar_firms_modis")
def coletar_firms_modis_task() -> dict[str, Any]:
    return _executar_coletor_isolado("FIRMS MODIS", coletar_firms_modis)


@celery_app.task(name="ngeo.workers.tasks.coletar_inpe")
def coletar_inpe_task() -> dict[str, Any]:
    return _executar_coletor_isolado("INPE Queimadas", coletar_inpe)


@celery_app.task(name="ngeo.workers.tasks.coletar_goes")
def coletar_goes_task() -> dict[str, Any]:
    return _executar_coletor_isolado("GOES-16 ABI", coletar_goes)


@celery_app.task(name="ngeo.workers.tasks.executar_pipeline")
def executar_pipeline(incluir_goes: bool = True, entregar: bool = True) -> dict[str, Any]:
    """Executa coleta multi-fonte isolada + dedup + regras + persistência + entrega."""
    focos, status_fontes = coletar_fontes(incluir_goes=incluir_goes)
    resumo = persistir_pipeline(focos, entregar=entregar, limpar_anterior=False)
    return {"fontes": status_fontes, "resumo": resumo}
