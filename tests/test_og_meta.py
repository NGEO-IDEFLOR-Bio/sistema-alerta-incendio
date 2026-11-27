"""Contrato das meta tags de prévia (og) (T26, revisado em 27/11/2026).

O painel e a nota não têm URL pública definitiva: enquanto ela não existir,
as páginas declaram apenas identidade (og:site_name/title/description) e
**nenhum link externo** (og:url, og:image, twitter:*). Quando houver base
pública estável, og:url/og:image voltam como absolutos (scraper de rede
social não resolve caminho relativo).
"""

from __future__ import annotations

import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
PAGINAS = ("index.html", "docs.html")
LARGURA_OG_IMAGE = 1200
ALTURA_OG_IMAGE = 630


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _tem_meta(html: str, atributo: str, nome: str) -> bool:
    import re

    alvo = re.escape(f'{atributo}="{nome}"')
    padrao = rf'<meta\s+(?:{alvo}|content="[^"]+"\s+{alvo})'
    return re.search(padrao, html) is not None


def _dimensoes_png(caminho: Path) -> tuple[int, int]:
    bytes_png = caminho.read_bytes()
    assert bytes_png[:8] == b"\x89PNG\r\n\x1a\n", f"{caminho.name} não é PNG"
    assert bytes_png[12:16] == b"IHDR", "chunk IHDR ausente"
    return struct.unpack(">II", bytes_png[16:24])


def test_paginas_declaram_identidade_sem_link_externo() -> None:
    for pagina in PAGINAS:
        html = _ler(FRONTEND / pagina)
        assert _tem_meta(html, "property", "og:site_name"), pagina
        assert _tem_meta(html, "property", "og:title"), pagina
        assert _tem_meta(html, "property", "og:description"), pagina
        assert _tem_meta(html, "property", "og:type"), pagina
        # Sem URL pública estável, nada de link absoluto exposto no HTML.
        for proibida in ("og:url", "og:image", "twitter:card", "twitter:image"):
            assert not _tem_meta(html, "property", proibida) and not _tem_meta(
                html, "name", proibida
            ), f"{pagina}: {proibida} presente"
        assert "workers.dev" not in html, f"{pagina}: domínio do roteador exposto"


def test_asset_og_image_existe_versionado() -> None:
    """O asset e o gerador continuam no repo para quando houver base pública."""
    asset = FRONTEND / "public" / "og-image.png"
    largura, altura = _dimensoes_png(asset)
    assert (largura, altura) == (LARGURA_OG_IMAGE, ALTURA_OG_IMAGE), (
        f"og-image.png é {largura}x{altura}, esperado {LARGURA_OG_IMAGE}x{ALTURA_OG_IMAGE}"
    )
    gerador = FRONTEND / "scripts" / "gerar-og.mjs"
    conteudo = _ler(gerador)
    for trecho in ("1200px", "630px", "og-image.png", "chromium"):
        assert trecho in conteudo, f"gerador sem o trecho {trecho!r}"
