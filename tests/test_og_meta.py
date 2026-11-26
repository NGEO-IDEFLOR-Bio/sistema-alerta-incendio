"""Contrato da prévia para redes sociais (og/twitter) (T26).

O scraper de WhatsApp/Facebook/Slack não resolve caminho relativo: `og:image`
tem de ser **absoluto** e o arquivo tem de existir com as dimensões declaradas.
Este teste trava os dois lados — meta e asset — para a prévia não virar uma
imagem quebrada quando o link for compartilhado.
"""

from __future__ import annotations

import re
import struct
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
PAGINAS = ("index.html", "docs.html")
BASE_ROTEADOR = "https://router-apps.samuelsantosambiental.workers.dev/alerta-fogo"
LARGURA_ESPERADA = 1200
ALTURA_ESPERADA = 630


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _meta(html: str, atributo: str, nome: str) -> str | None:
    """Lê o valor de `<meta atributo="nome" content="...">`."""
    padrao = rf'<meta\s+{atributo}="{re.escape(nome)}"\s+content="([^"]+)"'
    achado = re.search(padrao, html)
    if achado:
        return achado.group(1)
    # Ordem invertida (content antes do atributo) também vale.
    padrao_inv = rf'<meta\s+content="([^"]+)"\s+{atributo}="{re.escape(nome)}"'
    achado_inv = re.search(padrao_inv, html)
    return achado_inv.group(1) if achado_inv else None


def _dimensoes_png(caminho: Path) -> tuple[int, int]:
    bytes_png = caminho.read_bytes()
    assert bytes_png[:8] == b"\x89PNG\r\n\x1a\n", f"{caminho.name} não é PNG"
    assert bytes_png[12:16] == b"IHDR", "chunk IHDR ausente"
    return struct.unpack(">II", bytes_png[16:24])


def test_paginas_declaram_og_image_absoluto() -> None:
    for pagina in PAGINAS:
        html = _ler(FRONTEND / pagina)
        for propriedade in ("og:image", "twitter:image"):
            valor = _meta(html, "property" if propriedade == "og:image" else "name", propriedade)
            assert valor, f"{pagina}: {propriedade} ausente"
            assert valor.startswith("https://"), (
                f"{pagina}: {propriedade} é caminho relativo ({valor}) - "
                "scraper de rede social não resolve"
            )
            assert valor == f"{BASE_ROTEADOR}/og-image.png", f"{pagina}: {propriedade} = {valor}"


def test_paginas_declaram_og_url_e_dimensoes() -> None:
    for pagina in PAGINAS:
        html = _ler(FRONTEND / pagina)
        url = _meta(html, "property", "og:url")
        assert url and url.startswith(BASE_ROTEADOR), f"{pagina}: og:url ausente/errado ({url})"
        if pagina == "docs.html":
            assert url.endswith("/docs.html"), f"og:url da nota aponta para {url}"

        assert _meta(html, "property", "og:image:width") == str(LARGURA_ESPERADA), pagina
        assert _meta(html, "property", "og:image:height") == str(ALTURA_ESPERADA), pagina
        assert _meta(html, "property", "og:title"), f"{pagina}: og:title ausente"
        assert _meta(html, "property", "og:description"), f"{pagina}: og:description ausente"
        assert _meta(html, "name", "twitter:card") == "summary_large_image", pagina


def test_asset_existe_com_as_dimensoes_declaradas() -> None:
    asset = FRONTEND / "public" / "og-image.png"
    largura, altura = _dimensoes_png(asset)
    assert (largura, altura) == (LARGURA_ESPERADA, ALTURA_ESPERADA), (
        f"og-image.png é {largura}x{altura}, mas as meta tags declaram "
        f"{LARGURA_ESPERADA}x{ALTURA_ESPERADA}"
    )


def test_gerador_da_og_image_versionado() -> None:
    """A imagem é gerada, não desenhada à mão: o script tem de estar no repo."""
    gerador = FRONTEND / "scripts" / "gerar-og.mjs"
    conteudo = _ler(gerador)
    for trecho in ("1200px", "630px", "og-image.png", "chromium"):
        assert trecho in conteudo, f"gerador sem o trecho {trecho!r}"
