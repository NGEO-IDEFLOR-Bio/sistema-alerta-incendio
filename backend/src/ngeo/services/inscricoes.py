"""Regras de auto-cadastro de destinatários de alerta.

Separa a persistência (ORM) da decisão de entrega: `entregar_alerta` consulta
`inscritos_elegiveis`, e a API usa as demais funções. Assim os testes exercitam
o contrato sem depender de Postgres.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from ngeo.db.orm import Alerta, CpaArea, InscricaoAlerta, Municipio, Uc

#: Ordem canônica de severidade (compartilhada com `services.delivery`).
SEVERIDADE_ORDEM: dict[str, int] = {
    "baixa": 0,
    "media": 1,
    "alta": 2,
    "critica": 3,
}


def normalizar_contato(contato: str, canal: str) -> str:
    """Retira formatação do contato, preservando o significado por canal."""
    valor = (contato or "").strip()
    if canal == "email":
        return valor.lower()
    if canal == "telegram":
        # `@usuario` ou chat_id numérico; só remove separadores visuais.
        return re.sub(r"[\s\-()]", "", valor)
    # WhatsApp: telefone com DDD  -  só dígitos (DDI opcional fica para o link).
    return re.sub(r"\D", "", valor)


def numero_whatsapp(contato: str) -> str:
    """Número nacional para `wa.me` (o DDI 55 é adicionado pelo chamador).

    Aceita o número já com DDI e evita o duplo `55` no link.
    """
    digitos = re.sub(r"\D", "", contato or "")
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    return digitos


def ucs_inexistentes(session: Session, ucs_ids: list[int]) -> list[int]:
    """IDs pedidos que não existem em `ucs` (ordem estável)."""
    pedidos = sorted({int(i) for i in ucs_ids})
    if not pedidos:
        return []
    existentes = set(session.execute(select(Uc.id).where(Uc.id.in_(pedidos))).scalars().all())
    return [i for i in pedidos if i not in existentes]


def cpas_inexistentes(session: Session, cpas_ids: list[int]) -> list[int]:
    """IDs pedidos que não existem em `cpas_areas` (ordem estável)."""
    pedidos = sorted({int(i) for i in cpas_ids})
    if not pedidos:
        return []
    existentes = set(
        session.execute(select(CpaArea.id).where(CpaArea.id.in_(pedidos))).scalars().all()
    )
    return [i for i in pedidos if i not in existentes]


def criar_inscricao(session: Session, dados: dict[str, Any]) -> InscricaoAlerta:
    """Persiste a inscrição e devolve o registro com `id`/`criado_em`."""
    inscricao = InscricaoAlerta(**dados)
    session.add(inscricao)
    session.commit()
    session.refresh(inscricao)
    return inscricao


def listar_ativas(session: Session) -> list[InscricaoAlerta]:
    """Inscrições ativas, mais recentes primeiro (conferência/auditoria)."""
    return (
        session.query(InscricaoAlerta)
        .filter(InscricaoAlerta.ativo.is_(True))
        .order_by(InscricaoAlerta.criado_em.desc())
        .all()
    )


def alerta_para_simulacao(session: Session, alerta_id: Any | None = None) -> dict | None:
    """Alerta indicado ou o mais recente/crítico com UC definida."""
    severidade_rank = case(
        (Alerta.severidade == "critica", 3),
        (Alerta.severidade == "alta", 2),
        (Alerta.severidade == "media", 1),
        else_=0,
    )
    stmt = select(
        Alerta.id,
        Alerta.tipo,
        Alerta.gerencia_id,
        Alerta.uc_id,
        Alerta.uc_nome,
        Alerta.severidade,
        Alerta.confianca,
        Alerta.possivel_falso_positivo,
        Alerta.n_focos,
        Alerta.fontes_concordantes,
        Alerta.zona_sigla,
        Alerta.zona_texto,
        Alerta.zona_disponivel,
        Alerta.gerado_em,
        Alerta.mensagem,
        func.ST_Y(Alerta.geom).label("lat"),
        func.ST_X(Alerta.geom).label("lon"),
        Municipio.nome.label("municipio"),
    ).outerjoin(
        Municipio,
        func.ST_Contains(Municipio.geom, Alerta.geom),
    )
    if alerta_id is not None:
        stmt = stmt.where(Alerta.id == alerta_id)
    else:
        stmt = (
            stmt.where(Alerta.uc_id.is_not(None), Alerta.uc_nome.is_not(None))
            .order_by(severidade_rank.desc(), Alerta.gerado_em.desc())
            .limit(1)
        )
    row = session.execute(stmt).first()
    if row is None:
        return None
    return dict(row._mapping)


def _attr(obj: Any, nome: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(nome, default)
    return getattr(obj, nome, default)


def _cpas_tocadas_pelo_alerta(session: Session, alerta: Any) -> list[int]:
    """IDs de `cpas_areas` associadas ao alerta (explícitos ou por interseção espacial)."""
    explicitos = _attr(alerta, "cpas_ids")
    if explicitos:
        return sorted({int(i) for i in explicitos})
    geom = _attr(alerta, "geom")
    if geom is None or not hasattr(session, "execute"):
        return []
    try:
        rows = (
            session.execute(select(CpaArea.id).where(func.ST_Intersects(CpaArea.geom, geom)))
            .scalars()
            .all()
        )
        return sorted({int(i) for i in rows})
    except Exception:  # noqa: BLE001 - sessões falsas em testes sem PostGIS
        return []


def inscritos_elegiveis(session: Session, alerta: Any) -> list[InscricaoAlerta]:
    """Inscrições ativas que cobrem a UC/gerência/CPA e aceitam a severidade.

    Não suprime nada (D-010): só decide quem recebe. Uma inscrição por UC, por
    gerência inteira, por área de CPA, ou combinação delas.
    """
    uc_id = _attr(alerta, "uc_id")
    gerencia_id = _attr(alerta, "gerencia_id")
    cpas_ids = _cpas_tocadas_pelo_alerta(session, alerta)
    condicoes = []
    if uc_id is not None:
        condicoes.append(InscricaoAlerta.ucs_ids.contains([uc_id]))
    if gerencia_id:
        condicoes.append(InscricaoAlerta.gerencias_ids.contains([gerencia_id]))
    if cpas_ids:
        condicoes.append(InscricaoAlerta.cpas_ids.overlap(cpas_ids))
    if not condicoes:
        return []

    candidatos = (
        session.query(InscricaoAlerta)
        .filter(InscricaoAlerta.ativo.is_(True))
        .filter(or_(*condicoes))
        .all()
    )

    sev_alerta = str(_attr(alerta, "severidade", "") or "").lower()
    ordem_alerta = SEVERIDADE_ORDEM.get(sev_alerta, 0)
    return [
        insc
        for insc in candidatos
        if ordem_alerta >= SEVERIDADE_ORDEM.get(str(insc.severidade_min or "baixa").lower(), 0)
    ]
