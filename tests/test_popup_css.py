"""Contrato do popup do mapa nos temas claro/escuro.

A folha default do MapLibre (`.maplibregl-popup-content { background: #fff }`)
entra DEPOIS no bundle Vite (import do `main.js` é injetado após os <link> do
HTML). Empate de especificidade favorece o MapLibre  -  por isso o tema escuro
saiava com fundo branco e texto claro apagado. Este teste garante que:

- a regra de conteúdo é escopada em `.maplibregl-popup` (0-2-0 > 0-1-0 do
  MapLibre) e pinta fundo/texto por tokens do tema (`--painel`, `--texto`);
- o tip (seta) é pintado apenas no lado visível de cada âncora, como o
  MapLibre v6 desenha (`border-top: none; border-bottom-color: #fff` etc.),
  senão o triângulo vira trapézio;
- o botão de fechar herda a cor do tema.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
STYLE = RAIZ / "frontend" / "src" / "style.css"


def _css() -> str:
    assert STYLE.is_file(), f"arquivo ausente: {STYLE}"
    texto = STYLE.read_text(encoding="utf-8")
    # Sem comentários: eles citam seletores do MapLibre na explicação.
    return re.sub(r"/\*.*?\*/", "", texto, flags=re.DOTALL)


def _bloco(css: str, seletor: str) -> str:
    """Corpo `{ ... }` da primeira ocorrência de `seletor`."""
    indice = css.find(seletor)
    assert indice >= 0, f"seletor ausente no CSS: {seletor}"
    abre = css.find("{", indice)
    fecha = css.find("}", abre)
    assert abre > 0 and fecha > abre, f"bloco malformado para {seletor}"
    return css[abre + 1 : fecha]


def test_conteudo_do_popup_e_escopado_e_usa_tokens_do_tema() -> None:
    bloco = _bloco(_css(), ".maplibregl-popup .maplibregl-popup-content")
    assert "background: var(--painel)" in bloco
    assert "color: var(--texto)" in bloco
    assert "border: 1px solid var(--borda)" in bloco


def test_regra_de_conteudo_vence_a_especificidade_do_maplibre() -> None:
    css = _css()
    assert ".maplibregl-popup .maplibregl-popup-content" in css
    # A regra solta (0-1-0), que perdia para a folha do MapLibre, não pode voltar.
    assert not re.search(r"(?m)^\.maplibregl-popup-content\s*\{", css)


def test_tip_pinta_apenas_o_lado_visivel_de_cada_ancora() -> None:
    css = _css()
    lados = {
        "anchor-top": "border-bottom-color",
        "anchor-top-left": "border-bottom-color",
        "anchor-top-right": "border-bottom-color",
        "anchor-bottom": "border-top-color",
        "anchor-bottom-left": "border-top-color",
        "anchor-bottom-right": "border-top-color",
        "anchor-left": "border-right-color",
        "anchor-right": "border-left-color",
    }
    for ancora, lado in lados.items():
        seletor = f".maplibregl-popup-{ancora} .maplibregl-popup-tip"
        indice = css.find(seletor)
        assert indice >= 0, f"seletor do tip ausente: {ancora}"
        abre = css.find("{", indice)
        fecha = css.find("}", abre)
        bloco = css[abre:fecha]
        assert f"{lado}: var(--painel)" in bloco, f"tip sem {lado} para {ancora}"


def test_tip_nao_pinta_todos_os_lados_de_uma_vez() -> None:
    # Regra global que pinta top+bottom com !important distorcia as âncoras
    # laterais (o triângulo virava trapézio).
    css = _css()
    global_lado = re.search(r"(?m)^\.maplibregl-popup-tip\s*\{", css)
    assert global_lado is None, "regra global do tip (todos os lados) voltou"


def test_botao_fechar_usa_a_cor_do_tema() -> None:
    bloco = _bloco(_css(), ".maplibregl-popup .maplibregl-popup-close-button")
    assert "var(--texto-suave)" in bloco
