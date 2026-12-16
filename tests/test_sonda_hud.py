"""Contrato do HUD para a sonda por coordenada (#66).

O gestor cola "lat, lon" na busca da UC; o Enter roda a análise de
proximidade (onde caiu + focos/alertas próximos) em vez de abrir sugestão.
O parser é testado em `frontend/tests/sonda.test.mjs`; aqui é a estrutura:

- a busca da UC reconhece coordenada antes das sugestões;
- o painel de detalhe tem os blocos factuais (onde caiu, focos, alertas);
- a incerteza posicional aparece junto da distância (D-010), nunca escondida;
- zero texto instrutivo (D-011).
"""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FRONTEND = RAIZ / "frontend"
MAIN_JS = FRONTEND / "src" / "main.js"
SONDA_JS = FRONTEND / "src" / "sonda.js"


def test_main_consome_o_parser_da_sonda() -> None:
    main = MAIN_JS.read_text(encoding="utf-8")
    assert 'from "./sonda.js"' in main
    assert "parsearCoordenada(" in main
    # O Enter da busca testa a coordenada antes das sugestões de UC.
    ordem = main.index("const coordenada = parsearCoordenada"), main.index("const uc = sugestoesUc")
    assert ordem[0] < ordem[1], "coordenada tem de vir antes das sugestões de UC"


def test_painel_da_sonda_e_factual() -> None:
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "Onde caiu" in main
    assert "Focos próximos" in main
    assert "Alertas próximos" in main
    # Incerteza declarada por linha de foco (raio_pixel_m), não escondida.
    assert "raio_pixel_m" in main
    assert "±" in main
    # Sem tutorial: nada de "digite", "instruções", "como usar".
    for proibido in ("Digite", "instruç", "tutorial"):
        assert proibido not in main, f"texto instrutivo proibido (D-011): {proibido}"


def test_endpoint_de_proximidade_e_chamado_com_janela_e_raio() -> None:
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "/proximidade?lat=" in main
    assert "raio_km=" in main
    assert "horas=" in main
    assert SONDA_JS.read_text(encoding="utf-8").count("export function parsearCoordenada") == 1


def test_focos_da_sonda_tem_exportacao_em_lote() -> None:
    """Os focos listados no painel saem em txt/geojson/kml (mesmo padrão do #65)."""
    main = MAIN_JS.read_text(encoding="utf-8")
    assert "function exportarFocosSonda(" in main
    for fmt in ("txt", "geojson", "kml"):
        assert f"sonda-export-{fmt}" in main
    # O arquivo descreve a referência (coordenada) e carrega a incerteza (D-010).
    assert "FOCOS PROXIMOS DA COORDENADA" in main
    assert "pixel de sensor" in main
    # Sem focos, sem botões de exportação (recorte vazio não baixa arquivo).
    assert 'focos.length === 0 ? "hidden" : ""' in main
