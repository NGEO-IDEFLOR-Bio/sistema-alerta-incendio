"""Execução pontual do pipeline real: adapters -> dedup/clustering -> regras -> PostGIS."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from ngeo.services.pipeline import coletar_fontes, persistir_pipeline

if __name__ == "__main__":
    limpar = "--limpar" in sys.argv
    focos, status = coletar_fontes(incluir_goes=False)
    for nome, resultado in status.items():
        print(f"[{nome}] {resultado}")
    resumo = persistir_pipeline(focos, limpar_anterior=limpar)
    print(f"[ok] {resumo}")
