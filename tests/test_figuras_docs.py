"""Contrato tipografico e de conteudo das figuras da nota (#53, T18).

A nota (`frontend/docs.html`) precisa ser legivel em tela e em papel sem perder
conteudo cientifico. Este teste trava quatro regras:

- nenhum texto de figura em SVG abaixo de 13 px autorais;
- a Figura 2 tem wrapper de rolagem com largura minima que preserva 12 px na tela;
- as Figuras 5 e 6 sao HTML/CSS (texto real), nao SVG de texto;
- numeros, fontes e explicacoes obrigatorias continuam presentes.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"

NOTA_HTML = FRONTEND / "docs.html"
DOCS_CSS = FRONTEND / "src" / "docs.css"
TOKENS_CSS = FRONTEND / "src" / "tokens.css"

EXPLICACOES_SHAP = (
    "Déficit severo nos 30 dias (ressecamento de serrapilheira)",
    "Vias de acesso e histórico antrópico em contratos de manejo",
    "Estresse hídrico e pico térmico diurno das copas",
    "Pressão de queima externa oriunda da Zona de Amortecimento",
    "Dossel contínuo retém umidade (fator natural atenuante)",
    "Déficit de pressão de vapor (ar seco desidratando o solo)",
)

FONTES_SHAP = (
    "[CHIRPS] = 14 mm",
    "[SEMAS] = 450 m",
    "[MODIS] = 39.8 °C",
    "[DGMUC] = 620 m",
    "[MapBiomas] = 82%",
    "[ERA5-Land] = 3.2 kPa",
)

VALORES_SHAP = ("+0.537", "+0.420", "+0.380", "+0.210", "-0.180", "+0.165")


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _nota() -> str:
    return _ler(NOTA_HTML)


def _bloco_figura(numero: int) -> str:
    """Recorta o <figure> que contem o caption 'Figura N.'."""
    nota = _nota()
    marcador = f"<strong>Figura {numero}.</strong>"
    indice = nota.find(marcador)
    assert indice != -1, f"caption da Figura {numero} ausente"
    inicio = nota.rfind('<figure class="fig"', 0, indice)
    assert inicio != -1, f"<figure> da Figura {numero} ausente"
    fim = nota.find("</figure>", indice)
    assert fim != -1, f"fechamento da Figura {numero} ausente"
    return nota[inicio : fim + len("</figure>")]


# ---------------------------------------------------------------------------
# Tipografia dos SVGs (figuras 1, 2, 3 e 6)
# ---------------------------------------------------------------------------


def test_nenhum_svg_de_figura_usa_fonte_abaixo_de_13() -> None:
    nota = _nota()
    svgs = re.findall(r"<svg\b.*?</svg>", nota, re.DOTALL)
    assert svgs, "nenhum SVG encontrado na nota"
    for svg in svgs:
        tamanhos = [float(t) for t in re.findall(r'font-size="([\d.]+)"', svg)]
        assert tamanhos, "SVG de figura sem font-size declarado"
        menor = min(tamanhos)
        assert menor >= 13, f"SVG de figura com font-size {menor} px (< 13 px)"


def test_figuras_svg_tem_texto_em_16_ou_mais() -> None:
    """As figuras 1-3 autoram corpo em 16 px para render >= 12 px."""
    for numero in (1, 2, 3):
        tamanhos = [float(t) for t in re.findall(r'font-size="([\d.]+)"', _bloco_figura(numero))]
        assert tamanhos
        assert min(tamanhos) >= 14, f"Figura {numero} com texto abaixo de 14 px"


# ---------------------------------------------------------------------------
# Mobile: rolagem controlada apenas onde o SVG nao reflui
# ---------------------------------------------------------------------------


def test_figura_2_tem_wrapper_de_rolagem_com_largura_minima() -> None:
    bloco = _bloco_figura(2)
    assert 'class="fig-rolagem"' in bloco, "Figura 2 sem wrapper de rolagem"
    assert 'viewBox="0 0 880 320"' in bloco

    css = _ler(DOCS_CSS)
    regra = re.search(r"\.fig-rolagem\s*\{([^}]*)\}", css)
    assert regra, "regra .fig-rolagem ausente em src/docs.css"
    assert "overflow-x: auto" in regra.group(1)

    regra_svg = re.search(r"\.fig-rolagem svg\s*\{([^}]*)\}", css)
    assert regra_svg, "regra .fig-rolagem svg ausente"
    assert "min-width: 780px" in regra_svg.group(1)


def test_impressao_remove_a_rolagem_das_figuras() -> None:
    css = _ler(DOCS_CSS)
    impressao = css.split("@media print", 1)[1]
    assert re.search(r"\.fig-rolagem\s*\{[^}]*overflow:\s*visible", impressao)
    assert re.search(r"\.fig-rolagem svg\s*\{[^}]*min-width:\s*0", impressao)


# ---------------------------------------------------------------------------
# Figuras 5 e 6 em HTML/CSS (texto real, nao SVG)
# ---------------------------------------------------------------------------


def test_figura_5_e_html_com_barras_e_notas() -> None:
    bloco = _bloco_figura(5)
    assert "<svg" not in bloco, "Figura 5 ainda contem SVG"
    assert 'class="cobertura"' in bloco
    assert bloco.count('class="cobertura-trilho"') == 2
    assert 'class="fig-notas"' in bloco
    assert bloco.count("<li") >= 5, "notas/legendas da Figura 5 ausentes"


def test_figura_6_grafico_em_html_e_explicacoes_fora_do_svg() -> None:
    bloco = _bloco_figura(6)
    assert 'class="shap-linhas"' in bloco
    assert 'class="shap-explicacoes"' in bloco
    assert bloco.count('class="shap-fator"') == 6

    lista = re.search(r'<ul class="shap-explicacoes">.*?</ul>', bloco, re.DOTALL)
    assert lista, "lista HTML de explicacoes ausente"
    for texto in EXPLICACOES_SHAP:
        assert texto in lista.group(0), f"explicacao ausente: {texto!r}"

    svgs = "\n".join(re.findall(r"<svg\b.*?</svg>", bloco, re.DOTALL))
    for texto in EXPLICACOES_SHAP:
        assert texto not in svgs, "explicacao longa ainda dentro do SVG"


def test_figuras_html_herdam_piso_tipografico_de_13() -> None:
    css = _ler(DOCS_CSS)
    tokens = _ler(TOKENS_CSS)
    assert "--fs-xs: 13px" in tokens
    assert "--fs-sm: 14px" in tokens
    assert re.search(r"\.fig\s*\{[^}]*font-size:\s*var\(--fs-sm\)", css)
    assert re.search(r"\.fig-notas li\s*\{[^}]*font-size:\s*var\(--fs-xs\)", css)
    assert re.search(r"\.shap-explicacoes li\s*\{[^}]*font-size:\s*var\(--fs-xs\)", css)


# ---------------------------------------------------------------------------
# Conteudo cientifico obrigatorio
# ---------------------------------------------------------------------------


def test_figura_5_preserva_numeros_e_notas() -> None:
    bloco = _bloco_figura(5)
    for texto in (
        "UCs Estaduais (29)",
        "20 UCs",
        "69%",
        "9 UCs",
        "31%",
        "Polígonos de Zona (252)",
        "243 zonas",
        "96,4%",
        "3,6%",
        "9 zonas em vermelho (3,6%)",
        "9 UCs sem zona",
    ):
        assert texto in bloco, f"texto ausente na Figura 5: {texto!r}"


def test_figura_6_preserva_valores_fontes_e_cabecalho() -> None:
    bloco = _bloco_figura(6)
    for texto in (*FONTES_SHAP, *VALORES_SHAP):
        assert texto in bloco, f"texto ausente na Figura 6: {texto!r}"
    for texto in (
        "FATORES EXPLICATIVOS DE RISCO (TreeSHAP) · APA TRIUNFO DO XINGU",
        "Modelo Frente A v1 (Base Agosto/2026)",
        "Risco f(x) = 0.038 ▲",
        "Base = 0.0037",
        "Reduz risco (atenuante)",
        "Impacto no risco de ignição (TreeSHAP)",
    ):
        assert texto in bloco, f"texto ausente na Figura 6: {texto!r}"


def test_figuras_1_2_3_preservam_conteudo() -> None:
    obrigatorios = {
        1: (
            "PAPEL DO SISTEMA NGEO (INSTRUMENTO DE DETECÇÃO)",
            "Coleta multi-sensor",
            "Gerência Regional",
            "Protocolo de resposta e combate",
        ),
        2: (
            "NOAA GOES-16 ABI (~2 km)",
            "NASA FIRMS MODIS (1 km)",
            "NASA FIRMS VIIRS (375 m)",
            "INPE Queimadas",
            "Resolução espacial nominal (m)",
            "Latência operacional observada para o estado do Pará",
            "Complementaridade operacional",
        ),
        3: (
            "Sensor A (MODIS, raio 1000 m)",
            "Sensor B (VIIRS, raio 375 m)",
            "d ≤ max(rA, rB)",
            "|Δt| ≤ 6 h",
            "Resultado da Consolidação",
            "Leituras originais preservadas no banco.",
            "375 m a 2 km",
        ),
    }
    for numero, textos in obrigatorios.items():
        bloco = _bloco_figura(numero)
        for texto in textos:
            assert texto in bloco, f"texto ausente na Figura {numero}: {texto!r}"
