"""Auto-cadastro de destinatários de alerta por UC

Revision ID: 20261117_0002
Revises: 20261021_0001
Create Date: 2026-11-17

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261117_0002"
down_revision: str | None = "20261021_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "inscricoes_alertas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nome", sa.Text(), nullable=False),
        sa.Column("contato", sa.Text(), nullable=False),
        sa.Column(
            "canal",
            sa.String(length=24),
            nullable=False,
            server_default=sa.text("'whatsapp'"),
        ),
        sa.Column(
            "ucs_ids",
            postgresql.ARRAY(sa.Integer()),
            nullable=False,
        ),
        sa.Column(
            "gerencias_ids",
            postgresql.ARRAY(sa.String(length=32)),
            nullable=False,
            server_default=sa.text("'{}'::varchar(32)[]"),
        ),
        sa.Column(
            "severidade_min",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'baixa'"),
        ),
        sa.Column(
            "ativo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    # GIN permite interseção eficiente (`ucs_ids @> ARRAY[...]` / `= ANY`).
    op.create_index(
        "ix_inscricoes_alertas_ucs_ids",
        "inscricoes_alertas",
        ["ucs_ids"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_inscricoes_alertas_ucs_ids", table_name="inscricoes_alertas")
    op.drop_table("inscricoes_alertas")
