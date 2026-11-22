"""Contrato de conteúdo do HUD: símbolo, ícones e glossário (#53, T17).

O glossário de `docs/DESIGN.md` §7 não é texto de ajuda (D-011): é o conjunto de
rótulos canônicos que a interface usa. Este teste garante que:

- foco, evento e alerta nunca se confundem no HUD;
- um sinônimo aposentado ("baixa confirmação", "sem dados") não volta;
- o chrome não usa glifo Unicode solto  -  todo ícone vem de `src/icones.js`;
- o símbolo de 16-24 px (`brand-simbolo.svg`) é de fato mais simples que o detalhado;
- a nota (`docs.html`) usa o mesmo vocabulário do HUD.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"

HUD_HTML = FRONTEND / "index.html"
NOTA_HTML = FRONTEND / "docs.html"
MAIN_JS = FRONTEND / "src" / "main.js"
ICONES_JS = FRONTEND / "src" / "icones.js"
GLOSSARIO_JS = FRONTEND / "src" / "glossario.js"
SIMBOLO = FRONTEND / "public" / "brand-simbolo.svg"
SIMBOLO_DETALHADO = FRONTEND / "public" / "brand-mark.svg"

GLIFOS_DE_NAVEGACAO = ("‹", "›", "↺", "▾", "▶", "×")
# Na nota, "×" é sinal de multiplicação em prosa ("Resolução × Latência"), não botão.
GLIFOS_DE_NAVEGACAO_NOTA = tuple(g for g in GLIFOS_DE_NAVEGACAO if g != "×")
SIMBOLOS_DE_SEVERIDADE = ("◇", "◈", "▲", "◆")
SINONIMOS_APOSENTADOS = ("baixa confirmação", "Unidade / Evento", "sem dados", "ocorrência")


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _hud() -> str:
    return _ler(HUD_HTML) + "\n" + _ler(MAIN_JS)


# ---------------------------------------------------------------------------
# Glossário  -  foco ≠ evento ≠ alerta
# ---------------------------------------------------------------------------


def test_glossario_declara_os_termos_canonicos() -> None:
    glossario = _ler(GLOSSARIO_JS)
    for termo in (
        "foco",
        "evento",
        "alerta",
        "sinal_isolado",
        "incerteza",
        "severidade",
        "confianca",
    ):
        assert re.search(rf"^\s+{termo}: \{{", glossario, re.MULTILINE), (
            f"termo '{termo}' ausente em src/glossario.js"
        )
    assert "definicao" in glossario and "rotulo" in glossario


def test_hud_usa_rotulos_canonicos() -> None:
    hud = _hud()
    assert "Fila de alertas" in hud
    assert "UC / evento" in hud
    assert "sinal isolado" in hud
    assert "abrangência" in hud


def test_hud_nao_usa_sinonimos_aposentados() -> None:
    hud = _hud()
    for sinonimo in SINONIMOS_APOSENTADOS:
        assert sinonimo not in hud, f"sinônimo aposentado no HUD: {sinonimo!r}"


def test_estado_inicial_da_fila_e_desenhado() -> None:
    html = _ler(HUD_HTML)
    fila = re.search(r'id="lista-alertas"[^>]*>(.*?)</div>\s*</aside>', html, re.DOTALL)
    assert fila, "bloco #lista-alertas não encontrado"
    assert "estado-lista" in fila.group(1)
    assert "Carregando alertas" in fila.group(1)


def test_nota_usa_o_mesmo_vocabulario() -> None:
    nota = _ler(NOTA_HTML)
    assert "sinal isolado" in nota
    assert "baixa confirmação" not in nota


# ---------------------------------------------------------------------------
# Símbolos de severidade são DADO: sempre com rótulo
# ---------------------------------------------------------------------------


def test_quatro_simbolos_de_severidade_com_rotulo() -> None:
    hud = _hud()
    html = _ler(HUD_HTML)
    for simbolo in SIMBOLOS_DE_SEVERIDADE:
        assert simbolo in html, f"símbolo {simbolo} ausente da legenda do HUD"
        assert simbolo in hud
    for rotulo in ("baixa", "media", "alta", "critica"):
        assert f'label: "{rotulo}"' in _ler(MAIN_JS), f"rótulo {rotulo} ausente de SEV_META"


# ---------------------------------------------------------------------------
# Conjunto único de ícones
# ---------------------------------------------------------------------------


def _nomes_de_icones_usados() -> set[str]:
    usados: set[str] = set()
    for caminho in (HUD_HTML, NOTA_HTML):
        usados.update(re.findall(r'data-icone="([a-z-]+)"', _ler(caminho)))
    return usados


def test_todo_data_icone_existe_no_conjunto() -> None:
    icones = _ler(ICONES_JS)
    usados = _nomes_de_icones_usados()
    assert usados, "nenhum data-icone encontrado"
    for nome in sorted(usados):
        assert re.search(rf'^\s+"?{re.escape(nome)}"?: \{{', icones, re.MULTILINE), (
            f"ícone '{nome}' usado no HTML mas ausente de src/icones.js"
        )


def test_chrome_sem_glifo_unicode_solto() -> None:
    for glifo in GLIFOS_DE_NAVEGACAO:
        assert glifo not in _ler(HUD_HTML), f"glifo de navegação no HUD: {glifo!r}"
        assert glifo not in _ler(MAIN_JS), f"glifo de navegação no main.js: {glifo!r}"
    for glifo in GLIFOS_DE_NAVEGACAO_NOTA:
        assert glifo not in _ler(NOTA_HTML), f"glifo de navegação na nota: {glifo!r}"


def test_conjunto_unico_tem_um_traco() -> None:
    icones = _ler(ICONES_JS)
    larguras = set(re.findall(r"stroke-width=\"([\d.]+)\"", icones))
    assert larguras == {"1.5"}, f"traço do conjunto deve ser único (1.5): {larguras}"
    assert "hidratarIcones" in icones and "export function icone" in icones


# ---------------------------------------------------------------------------
# Símbolo simplificado 16-24 px
# ---------------------------------------------------------------------------


def test_simbolo_simplificado_e_mais_simples_que_o_detalhado() -> None:
    simples = _ler(SIMBOLO)
    detalhado = _ler(SIMBOLO_DETALHADO)
    assert 'viewBox="0 0 40 40"' in simples
    assert simples.count("<path ") == 1, "o símbolo 16-24 px deve ter um único caminho"
    assert detalhado.count("<path ") == 5, "o símbolo detalhado deve manter os cinco caminhos"


def test_simbolo_e_favicon_em_ambas_as_superficies() -> None:
    for caminho in (HUD_HTML, NOTA_HTML):
        html = _ler(caminho)
        assert 'href="/brand-simbolo.svg"' in html, f"favicon ausente em {caminho.name}"
        assert 'srcset="/brand-simbolo.svg"' in html, f"logo responsivo ausente em {caminho.name}"
