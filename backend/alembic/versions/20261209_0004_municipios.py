"""Tabela municipios (malha IBGE) para recorte operacional por município

O relato de campo (09/12/2026, GRM/Marajó) mostrou que o recorte operacional
dos gestores é o **município** (IBGE), não a UC. A malha oficial do Pará
(144 municípios, `visualizador/data/municipios.geojson`) já serve o mapa como
camada; aqui ela entra no PostGIS para o join espacial de `/api/alertas`.

Revision ID: 20261209_0004
Revises: 20261201_0003
Create Date: 2026-12-09

"""

from __future__ import annotations

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision: str = "20261209_0004"
down_revision: str | None = "20261201_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "municipios",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("codigo_ibge", sa.String(7), nullable=False, unique=True),
        sa.Column("nome", sa.Text(), nullable=False),
        sa.Column("uf", sa.String(2), nullable=False, server_default="PA"),
        sa.Column("area_ha", sa.Float(), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.Geometry("MULTIPOLYGON", srid=4326, spatial_index=True),
            nullable=False,
        ),
    )
    op.create_index("ix_municipios_nome", "municipios", ["nome"])


def downgrade() -> None:
    op.drop_index("ix_municipios_nome", table_name="municipios")
    op.drop_table("municipios")
