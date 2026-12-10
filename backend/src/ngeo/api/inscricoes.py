"""Auto-cadastro de destinatários de alerta e simulação de WhatsApp."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ngeo.db.base import build_engine, build_session_factory
from ngeo.models.inscricoes import (
    InscricaoCreate,
    InscricaoResponse,
    SimulacaoWhatsAppRequest,
)
from ngeo.services import inscricoes as svc
from ngeo.services.delivery import renderizar_alerta
from ngeo.services.protecao import exigir_auditor, limitar_taxa

router = APIRouter()


def get_session() -> Session:
    engine = build_engine()
    factory = build_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@router.post(
    "/inscricoes",
    status_code=status.HTTP_201_CREATED,
    response_model=InscricaoResponse,
)
def criar_inscricao(
    dados: InscricaoCreate,
    session: Annotated[Session, Depends(get_session)],
    _: Annotated[None, Depends(limitar_taxa("inscricao", "limite_inscricoes_por_minuto"))],
) -> InscricaoResponse:
    """Registra a inscrição do próprio destinatário."""
    ucs_faltantes = svc.ucs_inexistentes(session, dados.ucs_ids)
    cpas_faltantes = svc.cpas_inexistentes(session, dados.cpas_ids)
    if ucs_faltantes or cpas_faltantes:
        detalhe: dict[str, list[int]] = {}
        if ucs_faltantes:
            detalhe["ucs_ids_inexistentes"] = ucs_faltantes
        if cpas_faltantes:
            detalhe["cpas_ids_inexistentes"] = cpas_faltantes
        raise HTTPException(
            status_code=422,
            detail=detalhe,
        )
    inscricao = svc.criar_inscricao(session, dados.dados_persistencia())
    return InscricaoResponse.model_validate(inscricao)


@router.get("/inscricoes", response_model=list[InscricaoResponse])
def listar_inscricoes(
    session: Annotated[Session, Depends(get_session)],
    _: Annotated[None, Depends(exigir_auditor)],
) -> list[InscricaoResponse]:
    """Inscrições ativas (auditoria). PII: só com credencial de auditoria."""
    return [InscricaoResponse.model_validate(inscricao) for inscricao in svc.listar_ativas(session)]


@router.post("/inscricoes/simular-whatsapp")
def simular_whatsapp(
    pedido: SimulacaoWhatsAppRequest,
    session: Annotated[Session, Depends(get_session)],
    _: Annotated[None, Depends(limitar_taxa("simulacao", "limite_simulacao_por_minuto"))],
) -> dict[str, str]:
    """Gera o link `wa.me` com o mesmo corpo factual da entrega (D-011)."""
    alerta = svc.alerta_para_simulacao(session, pedido.alerta_id)
    if alerta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="nenhum alerta com UC disponivel para simulacao",
        )

    _, corpo = renderizar_alerta(alerta)
    numero = svc.numero_whatsapp(pedido.contato)
    wa_link = f"https://wa.me/55{numero}?text={quote(corpo)}"
    return {"mensagem": corpo, "wa_link": wa_link}
