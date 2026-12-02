"""Tabela cpas_areas e inscrição em alertas por CPA

Revision ID: 20261201_0003
Revises: 20261117_0002
Create Date: 2026-12-01

"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261201_0003"
down_revision: str | None = "20261117_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cpas_areas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uc", sa.Text(), nullable=False, unique=True),
        sa.Column("n_cotas", sa.Integer(), nullable=False),
        sa.Column("area_ha", sa.Float(), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "sincronizado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "geom",
            geoalchemy2.Geometry("MULTIPOLYGON", srid=4326, spatial_index=True),
            nullable=False,
        ),
    )
    op.add_column(
        "inscricoes_alertas",
        sa.Column(
            "cpas_ids",
            postgresql.ARRAY(sa.Integer()),
            nullable=False,
            server_default=sa.text("'{}'::integer[]"),
        ),
    )
    op.create_index(
        "ix_inscricoes_alertas_cpas_ids",
        "inscricoes_alertas",
        ["cpas_ids"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_inscricoes_alertas_cpas_ids", table_name="inscricoes_alertas")
    op.drop_column("inscricoes_alertas", "cpas_ids")
    op.drop_table("cpas_areas")
