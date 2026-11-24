"""Integração operacional da Frente A (risco de ignição ML + SHAP local por UC).

Consome o artefato versionado ``model_card.json`` produzido pelo repositório
``ml-fire-alert`` (D-006), sem acoplar dependências de treino no sistema.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from ngeo.services.rules import deve_disparar_risco_alto


def status_validade(validade_ate: str | None, hoje: date | None = None) -> str:
    """Situação do retrato de risco: ``vigente``, ``vencido`` ou ``sem_validade``."""
    if not validade_ate:
        return "sem_validade"
    try:
        limite = date.fromisoformat(str(validade_ate)[:10])
    except ValueError:
        return "sem_validade"
    return "vencido" if (hoje or date.today()) > limite else "vigente"


def carregar_model_card(path: Path) -> dict[str, Any] | None:
    """Lê o ``model_card.json`` da Frente A; retorna ``None`` se ausente."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def classificar_faixa_risco(score: float) -> str:
    """Mapeia probabilidade calibrada [0, 1] em faixa discreta."""
    if score >= 0.05:
        return "critico"
    if score >= 0.02:
        return "alto"
    if score >= 0.005:
        return "medio"
    return "baixo"


def avaliar_risco_uc(
    uc_id: int,
    score: float,
    risco_anterior: str | None,
    card: dict[str, Any] | None,
) -> dict[str, Any]:
    """Avalia transição de faixa de risco e retorna drivers SHAP locais da UC."""
    faixa_atual = classificar_faixa_risco(score)
    dispara = deve_disparar_risco_alto(risco_anterior, faixa_atual)
    drivers_uc = obter_drivers_uc(card, uc_id) if card else {"top_drivers": []}
    return {
        "uc_id": uc_id,
        "score": round(float(score), 6),
        "faixa_atual": faixa_atual,
        "faixa_anterior": risco_anterior,
        "dispara_risco_alto": dispara,
        "top_drivers": drivers_uc.get("top_drivers", []),
    }


def obter_resumo_frente_a(card: dict[str, Any]) -> dict[str, Any]:
    """Extrai metadados auditáveis do modelo da Frente A (D-006).

    Aceita o card v1 (``versao``/``metricas``) e o v2 (``versao_modelo``/
    ``metricas_validacao``); o v2 traz as duas formas.
    """
    return {
        "versao": card.get("versao") or card.get("versao_modelo"),
        "alvo": card.get("alvo"),
        "ref_date": card.get("ref_date"),
        "validade_ate": card.get("validade_ate"),
        "validade_status": status_validade(card.get("validade_ate")),
        "dataset": card.get("dataset"),
        "metricas": card.get("metricas") or card.get("metricas_validacao"),
        "global_top_shap": (card.get("shap") or {}).get("global_top", []),
        "nuisance_removidas": card.get("nuisance_features_removidas_do_shap", []),
        "limitacoes_declaradas": card.get("limitacoes_declaradas", []),
    }


def obter_drivers_uc(card: dict[str, Any], uc_id: int) -> dict[str, Any]:
    """Retorna os drivers SHAP locais transferidos para a UC ``uc_id``."""
    local = (card.get("shap") or {}).get("local_por_uc", {})
    entry = local.get(str(uc_id)) or {}
    if not entry and card.get("top_drivers_ucs"):
        drivers = card["top_drivers_ucs"].get(str(uc_id), [])
        entry = {"top_drivers": drivers}
    score = entry.get("score")
    faixa_atual = entry.get("faixa_atual")
    if faixa_atual is None and score is not None:
        faixa_atual = classificar_faixa_risco(float(score))
    elif faixa_atual is None and entry.get("top_drivers"):
        soma_shap = sum(float(d.get("mean_shap", 0.0)) for d in entry.get("top_drivers", []))
        score = round(min(0.15, max(0.001, 0.0037 * (1.0 + soma_shap))), 4)
        faixa_atual = classificar_faixa_risco(score)

    return {
        "uc_id": uc_id,
        "uc_nome": entry.get("uc_nome"),
        "versao_modelo": card.get("versao") or card.get("versao_modelo"),
        "ref_date": card.get("ref_date"),
        "validade_ate": card.get("validade_ate"),
        "validade_status": status_validade(card.get("validade_ate")),
        "score": score,
        "faixa_atual": faixa_atual,
        "top_drivers": entry.get("top_drivers", []),
    }
