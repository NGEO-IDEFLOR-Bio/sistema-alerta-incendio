"""Contrato do alvo de banco exposto pelo health."""

from __future__ import annotations

from ngeo.core.config import Settings


def test_database_target_le_a_url() -> None:
    settings = Settings(
        database_url="postgresql+psycopg2://u:p@db.local:6543/alerta",
        postgres_port=5433,
        postgres_db="outro",
    )
    assert settings.database_target == {
        "host": "db.local",
        "porta": 6543,
        "banco": "alerta",
    }


def test_database_target_usa_fallback_quando_url_invalida() -> None:
    settings = Settings(
        database_url="url-invalida",
        postgres_port=5433,
        postgres_db="alerta_fogo",
    )
    assert settings.database_target == {
        "host": "localhost",
        "porta": 5433,
        "banco": "alerta_fogo",
    }
