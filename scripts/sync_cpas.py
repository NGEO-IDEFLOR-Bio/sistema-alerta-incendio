"""Sincronização diária das CPAs vendidas (``ngeo.cotas_vendidas`` -> ``cpas_areas``).

python scripts/sync_cpas.py
python scripts/sync_cpas.py --geojson
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from ngeo.core.config import get_settings  # noqa: E402
from ngeo.db.base import build_engine, build_session_factory  # noqa: E402
from ngeo.services.cpas import (  # noqa: E402
    exportar_cpas_geojson,
    extrair_cpas_dissolvidas,
    gravar_cpas_locais,
)
from sqlalchemy import create_engine  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-url", default=None, help="URL do banco de origem (ngeo)")
    parser.add_argument(
        "--geojson",
        action="store_true",
        help="tambem exporta GeoJSON dissolvido em REFERENCIA_CPAS",
    )
    parser.add_argument("--dry-run", action="store_true", help="nao grava no banco local")
    args = parser.parse_args(argv)

    settings = get_settings()
    source_url = args.source_url or settings.cpas_database_url
    if not source_url:
        print(
            "ERRO: CPAS_DATABASE_URL nao configurada no .env (ou passe --source-url).",
            file=sys.stderr,
        )
        return 2

    source_engine = create_engine(source_url, pool_pre_ping=True)
    registros = extrair_cpas_dissolvidas(source_engine)
    total_cotas = sum(int(r["n_cotas"]) for r in registros)
    print(f"Extraidas {len(registros)} areas dissolvidas ({total_cotas} cotas).")

    if args.geojson:
        destino = Path(settings.referencia_cpas)
        exportar_cpas_geojson(registros, destino)
        print(f"GeoJSON exportado para {destino}")

    if args.dry_run:
        return 0

    local_engine = build_engine()
    session_factory = build_session_factory(local_engine)
    with session_factory() as session:
        gravadas = gravar_cpas_locais(session, registros)
    print(f"Gravadas {gravadas} areas em cpas_areas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
