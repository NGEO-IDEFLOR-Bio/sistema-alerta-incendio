"""Gera a Figura 6 da nota a partir do ``por_uc_completo`` do model card.

Uso::

    python scripts/gerar_figura_shap.py          # reescreve o bloco
    python scripts/gerar_figura_shap.py --check  # falha se divergir

O bloco fica entre os marcadores ``figura-shap-uc8`` em ``frontend/docs.html``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend" / "src"))

from ngeo.core.figura_shap import render_figura, substituir_bloco  # noqa: E402

CARD = RAIZ / "backend" / "artifacts" / "frente_a_model_card.json"
NOTA = RAIZ / "frontend" / "docs.html"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="não escreve; falha se divergir")
    parser.add_argument("--uc", type=int, default=8)
    args = parser.parse_args(argv)

    card = json.loads(CARD.read_text(encoding="utf-8"))
    bloco = render_figura(card, uc_id=args.uc)
    texto = NOTA.read_text(encoding="utf-8")
    esperado = substituir_bloco(texto, bloco)

    if args.check:
        if esperado != texto:
            print(
                "figura 6 desatualizada: rode `python scripts/gerar_figura_shap.py`",
                file=sys.stderr,
            )
            return 1
        print("figura 6 em dia")
        return 0

    if esperado == texto:
        print("sem mudanças: figura 6")
        return 0
    NOTA.write_text(esperado, encoding="utf-8", newline="\n")
    print("atualizado: figura 6")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
