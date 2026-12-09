"""Contrato do HUD para filtros de estado com contagem (#53, T19).

Os `<select>` de filtro foram substituídos por chips (radiogroup) e por um
listbox de gerência em popover. Este teste impede a volta do select e fixa a
estrutura de acessibilidade que o teste de unidade de `src/filtros.js` não vê:

- zero `<select>` dentro de `.filtros`; só restam o basemap e o modal;
- quatro grupos `role="radiogroup"` com legenda própria;
- gerência com `aria-haspopup="listbox"` e lista `role="listbox"`;
- a linha factual do recorte existe e o resumo duplicado de severidade sumiu.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
HUD_HTML = FRONTEND / "index.html"
MAIN_JS = FRONTEND / "src" / "main.js"
FILTROS_JS = FRONTEND / "src" / "filtros.js"


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _bloco_filtros() -> str:
    html = _ler(HUD_HTML)
    bloco = re.search(
        r'<div class="filtros" id="filtros".*?(?=<div class="resumo-recorte")',
        html,
        re.DOTALL,
    )
    assert bloco, "bloco .filtros não encontrado"
    return bloco.group(0)


def test_zero_select_dentro_dos_filtros() -> None:
    assert "<select" not in _bloco_filtros()


def test_selects_restantes_sao_basemap_e_modal() -> None:
    html = _ler(HUD_HTML)
    ids = re.findall(r'<select[^>]*\bid="([^"]+)"', html)
    assert sorted(ids) == ["basemap", "cad-canal", "cad-severidade"], ids


def test_grupos_de_chips_sao_radiogroups_com_legenda() -> None:
    bloco = _bloco_filtros()
    assert bloco.count('role="radiogroup"') == 4
    for legenda in ("severidade", "abrangência", "fonte", "ordem"):
        assert f">{legenda}</legend>" in bloco, f"legenda ausente: {legenda}"
    assert bloco.count('aria-labelledby="legend-') == 4
    assert "aria-checked" in _ler(MAIN_JS)


def test_gerencia_e_listbox_em_popover() -> None:
    bloco = _bloco_filtros()
    assert 'aria-haspopup="listbox"' in bloco
    assert 'aria-expanded="false"' in bloco
    assert 'role="listbox"' in bloco
    assert 'id="f-gerencia-popover" hidden' in bloco
    assert "aria-selected" in _ler(MAIN_JS)


def test_municipio_e_listbox_em_popover_com_busca() -> None:
    """Issue #63: recorte operacional de campo por município (IBGE)."""
    bloco = _bloco_filtros()
    assert 'id="f-municipio-popover" hidden' in bloco
    assert 'id="f-municipio-busca"' in bloco
    assert 'aria-controls="f-municipio-lista"' in bloco
    main = _ler(MAIN_JS)
    assert "municipiosDisponiveis" in _ler(FILTROS_JS)
    assert "municipiosDisponiveis" in main
    assert "estadoFiltros.municipio" in main
    # A busca do popover não é um <select> e não pode reabrir buraco de select.
    assert "<select" not in bloco


def test_resumo_do_recorte_substitui_contagem_duplicada() -> None:
    html = _ler(HUD_HTML)
    assert 'id="resumo-recorte"' in html
    assert "focos no recorte" in html
    assert "resumo-sev" not in html
    assert "resumoSevEl" not in _ler(MAIN_JS)


def test_main_consome_o_modulo_de_filtros() -> None:
    main = _ler(MAIN_JS)
    assert 'from "./filtros.js"' in main
    for simbolo in ("filtrarAlertas", "filtrarFocos", "contarFacetas", "contarResumo"):
        assert simbolo in main, f"main.js não usa {simbolo}"
    assert 'getElementById("f-gerencia")' not in main
    assert "contagem facetada" in _ler(FILTROS_JS)
