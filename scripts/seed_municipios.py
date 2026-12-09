"""Carga da malha IBGE de municípios do Pará no PostGIS.

    python scripts/seed_municipios.py

Fonte: `visualizador/data/municipios.geojson` (144 municípios, `CD_MUN` e
nome oficial). Idempotente por `codigo_ibge`. Usado por `/api/alertas`
(recorte operacional por município, issue #63).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from ngeo.core.config import get_settings  # noqa: E402
from ngeo.db.base import build_engine, build_session_factory  # noqa: E402
from ngeo.services.municipios import seed_municipios, verificar_carga_municipios  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo", type=Path, default=None, help="caminho do geojson")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    settings = get_settings()
    caminho = args.arquivo or settings.referencia_municipios
    if not caminho.exists():
        print(f"ERRO: malha de municipios nao encontrada: {caminho}", file=sys.stderr)
        return 2

    engine = build_engine()
    factory = build_session_factory(engine)
    with factory() as session:
        if args.dry_run:
            print(f"[dry-run] {caminho}")
        else:
            resultado = seed_municipios(session, caminho)
            session.commit()
            print(
                f"municipios: {resultado['municipios_criados']} criados, "
                f"{resultado['municipios_atualizados']} atualizados, "
                f"{resultado['municipios_total']} lidos"
            )
        checagem = verificar_carga_municipios(session)
    if checagem["problemas"]:
        print("FALHA de integridade:", file=sys.stderr)
        for problema in checagem["problemas"]:
            print(f"  - {problema}", file=sys.stderr)
        return 1
    print("integridade OK:", checagem["contagens"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
