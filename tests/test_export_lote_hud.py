"""Contrato do HUD para exportação em lote do recorte (#65).

A exportação individual existe na ficha de cada alerta; o lote exporta
**os alertas do recorte atual** (todos os filtros aplicados, ex.: município)
na barra do resumo. Este teste fixa a estrutura e impede que os botões
sobrevivam com dados indisponíveis ou recorte vazio.
"""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
HUD_HTML = FRONTEND / "index.html"
MAIN_JS = FRONTEND / "src" / "main.js"


def test_botoes_de_lote_estao_na_barra_do_recorte() -> None:
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    barra = html[html.index('<div class="resumo-barra">') : html.index('id="btn-toggle-filtros"')]
    assert 'id="lote-export"' in barra
    for fmt in ("txt", "geojson", "kml"):
        assert f'id="btn-lote-{fmt}"' in barra
    # Os botões nascem desabilitados: sem dados, não há lote.
    assert 'type="button" disabled' in barra
    assert "<select" not in barra


def test_lote_exporta_o_recorte_e_nao_o_total() -> None:
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "function exportarLote(" in main
    assert "filtrarAlertas(todosAlertas, filtrosAtuais())" in main
    # Nome do arquivo descreve o recorte, não um alerta.
    assert "alertas_${slugRecorte()}" in main
    assert "function slugRecorte(" in main


def test_lote_reusa_a_ficha_individual() -> None:
    """Ficha única e lote vêm do mesmo construtor — sem divergência de conteúdo."""
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "function fichaAlerta(" in main
    assert main.count("fichaAlerta(") >= 2  # definição + uso individual + uso em lote
    assert "function kmlPlacemark(" in main
    assert main.count("kmlPlacemark(") >= 2


def test_botoes_desabilitados_sem_dados_ou_recorte_vazio() -> None:
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "lote-export" in main
    assert "b.disabled" in main


def test_lote_inclui_area_queimada_com_origem_declarada() -> None:
    """dNBR no lote com procedência (D-010): GEE vs estimativa analítica."""
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "AREA QUEIMADA (dNBR):" in main
    assert "ORIGEM dNBR:" in main
    assert "estimativa analitica" in main
    assert "dnbr/resumo?ids=" in main
    # Ausência declarada, nunca linha sumida em silêncio.
    assert "sem avaliacao" in main
    # O painel também declara a origem: fallback nunca se rotula como satélite.
    assert 'data.origem === "simulado" ? "estimativa analítica"' in main
