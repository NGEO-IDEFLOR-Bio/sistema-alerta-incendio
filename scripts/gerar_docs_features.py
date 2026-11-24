"""Gera as tabelas de variáveis da Frente A a partir do dicionário canônico.

Uso::

    python scripts/gerar_docs_features.py          # reescreve os blocos
    python scripts/gerar_docs_features.py --check  # falha se o arquivo divergir

Os arquivos-alvo têm marcadores ``GERADO:INICIO/FIM dicionario-features``.
A fonte é ``backend/src/ngeo/core/features_frente_a.py``; o teste
``tests/test_features_frente_a.py`` reprova a build quando o card e o
dicionário divergem.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend" / "src"))

from ngeo.core.features_frente_a import (  # noqa: E402
    substituir_bloco,
    tabela_html,
    tabela_markdown,
)

ALVOS = (
    (RAIZ / "frontend" / "docs.html", tabela_html),
    (RAIZ / "docs" / "INTERPRETABILIDADE.md", tabela_markdown),
)


def _atualizar(caminho: Path, gerar) -> bool:
    texto = caminho.read_text(encoding="utf-8")
    novo = substituir_bloco(texto, gerar())
    if novo == texto:
        return False
    caminho.write_text(novo, encoding="utf-8", newline="\n")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="não escreve; falha se divergir")
    args = parser.parse_args(argv)

    divergentes: list[str] = []
    for caminho, gerar in ALVOS:
        if not caminho.is_file():
            print(f"ausente: {caminho}", file=sys.stderr)
            return 2
        if args.check:
            texto = caminho.read_text(encoding="utf-8")
            esperado = substituir_bloco(texto, gerar())
            if texto != esperado:
                divergentes.append(str(caminho.relative_to(RAIZ)))
        elif _atualizar(caminho, gerar):
            print(f"atualizado: {caminho.relative_to(RAIZ)}")
        else:
            print(f"sem mudanças: {caminho.relative_to(RAIZ)}")

    if divergentes:
        print(
            "tabelas desatualizadas (rode `python scripts/gerar_docs_features.py`): "
            + ", ".join(divergentes),
            file=sys.stderr,
        )
        return 1
    if args.check:
        print("tabelas de variáveis em dia")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
