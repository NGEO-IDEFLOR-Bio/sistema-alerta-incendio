"""Contrato da simbologia e do papel das fontes na nota (T23).

A nota (`frontend/docs.html`) precisa explicar dois pontos que o HUD usa o tempo
todo e que não estavam documentados: (a) a diferença entre leitura/foco, grupo,
evento, alerta e entrega; (b) o papel de cada fonte orbital (D-012). Este teste
trava o conteúdo e a consistência com o que o painel realmente desenha.

Regras verificadas:

- a Figura 4 existe, tem rótulo acessível e texto ≥ 14 px;
- a seção 6 distingue os cinco níveis e mantém a simbologia igual à legenda do HUD;
- a seção 3.1 declara o papel das quatro fontes;
- os limiares de severidade da nota batem com `services/rules.py`.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NOTA = RAIZ / "frontend" / "docs.html"
HUD = RAIZ / "frontend" / "index.html"
DOCS_CSS = RAIZ / "frontend" / "src" / "docs.css"
REGRAS = RAIZ / "backend" / "src" / "ngeo" / "services" / "rules.py"

SIMBOLOS_SEVERIDADE = ("◇", "◈", "▲", "◆")
NOMES_SEVERIDADE = ("baixa", "média", "alta", "crítica")
TERMOS_NIVEIS = (
    "Leitura / foco",
    "Grupo",
    "Evento",
    "Alerta",
    "Entrega",
    "Sinal isolado",
)
FONTES = ("FIRMS VIIRS", "FIRMS MODIS", "GOES-16 ABI", "INPE Queimadas")
PAPEIS = ("Detecção primária", "Confirmação de persistência", "Recência", "Salvaguarda")


def _ler(caminho: Path) -> str:
    assert caminho.is_file(), f"arquivo ausente: {caminho}"
    return caminho.read_text(encoding="utf-8")


def _secao(numero: int) -> str:
    """Recorta o HTML de uma seção `sec-N` até a próxima `sec-(N+1)` ou o fim."""
    nota = _ler(NOTA)
    inicio = nota.find(f'<h2 id="sec-{numero}">')
    assert inicio != -1, f"seção {numero} ausente"
    proximo = nota.find(f'<h2 id="sec-{numero + 1}">', inicio)
    return nota[inicio:] if proximo == -1 else nota[inicio:proximo]


def _figura(numero: int) -> str:
    nota = _ler(NOTA)
    marcador = f"<strong>Figura {numero}.</strong>"
    indice = nota.find(marcador)
    assert indice != -1, f"caption da Figura {numero} ausente"
    inicio = nota.rfind('<figure class="fig"', 0, indice)
    assert inicio != -1, f"<figure> da Figura {numero} ausente"
    fim = nota.find("</figure>", indice)
    assert fim != -1, f"fechamento da Figura {numero} ausente"
    return nota[inicio : fim + len("</figure>")]


def test_figura_4_existe_com_rotulo_e_texto_legivel() -> None:
    bloco = _figura(4)
    assert 'class="fig-rolagem"' in bloco
    assert 'aria-label="Figura 4:' in bloco
    svg = re.search(r"<svg\b.*?</svg>", bloco, re.DOTALL)
    assert svg, "Figura 4 sem SVG"
    rotulo = re.search(r'aria-label="([^"]+)"', svg.group(0))
    assert rotulo and len(rotulo.group(1)) > 40, "aria-label da Figura 4 muito curto"
    tamanhos = [float(t) for t in re.findall(r'font-size="([\d.]+)"', svg.group(0))]
    assert tamanhos and min(tamanhos) >= 14, "Figura 4 com texto abaixo de 14 px"


def test_secao_6_distingue_os_niveis() -> None:
    secao = _secao(6)
    for termo in TERMOS_NIVEIS:
        assert f"<strong>{termo}</strong>" in secao, f"nível ausente na seção 6: {termo}"
    # Tabelas do banco citadas como rastro de auditoria.
    for tabela in ("focos", "focos_grupos", "eventos_fogo", "alertas", "entregas"):
        assert f"<code>{tabela}</code>" in secao, f"tabela não citada na seção 6: {tabela}"


def test_secao_6_tem_as_tres_subsecoes() -> None:
    secao = _secao(6)
    for titulo in (
        "6.1 Leitura, foco, grupo, evento, alerta e entrega",
        "6.2 Simbologia do mapa e da fila",
        "6.3 Leitura do painel e coordenadas de campo",
    ):
        assert f"<h3>{titulo}</h3>" in secao, f"subseção ausente: {titulo}"


def test_simbologia_da_nota_igual_a_legenda_do_hud() -> None:
    """Os quatro glifos e a ordem têm de ser os mesmos do painel."""
    hud = _ler(HUD)
    legenda = re.findall(r'<i class="sev-ico">([^<]+)</i>\s*([a-zçáéíóúãõ]+)', hud)
    assert [g for g, _ in legenda] == list(SIMBOLOS_SEVERIDADE), legenda
    assert [n for _, n in legenda] == list(NOMES_SEVERIDADE), legenda

    secao = _secao(6)
    for glifo, nome in legenda:
        padrao = (
            rf'<span class="simbolo simbolo-\w+">{glifo}</span></td>\s*'
            rf"<td><strong>severidade [^<]+</strong>"
        )
        assert re.search(padrao, secao), f"símbolo {glifo} sem linha de severidade na nota"
        assert f"severidade {nome}" in secao or nome in secao


def test_secao_6_mantem_anel_circulo_e_recencia() -> None:
    secao = _secao(6)
    for classe in (
        "anel-simbolo",
        "circulo-simbolo",
        "heat-simbolo",
        "uc-simbolo",
        "etiqueta-simbolo",
    ):
        assert classe in secao, f"elemento gráfico ausente: {classe}"
    assert "possivel_falso_positivo" in secao
    assert "≤ 3 h" in secao
    assert "avanço previsto" in secao


def test_secao_3_declara_o_papel_de_cada_fonte() -> None:
    secao = _secao(3)
    assert "<h3>3.1 Papel de cada fonte no sistema</h3>" in secao
    for fonte in FONTES:
        assert f"<strong>{fonte}" in secao, f"fonte ausente: {fonte}"
    for papel in PAPEIS:
        assert f"<strong>{papel}" in secao, f"papel ausente: {papel}"
    # Independência parcial do INPE é fato declarado (D-012), não pode sumir.
    assert "não é 100% independente" in secao
    # Endpoints que sustentam a afirmação.
    assert "/api/fontes" in secao
    assert "/api/frescor" in secao


def test_limiares_de_severidade_batem_com_o_motor_de_regras() -> None:
    regras = _ler(REGRAS)
    assert 'if n == 1:\n        return "media"' in regras
    assert 'if n < 5:\n        return "alta"' in regras
    assert 'return "critica"' in regras

    secao = _secao(6)
    assert "1 foco consolidado" in secao
    assert "2 a 4 focos" in secao
    assert "5 ou mais focos" in secao


def test_tabelas_rolam_no_mobile_e_voltam_a_ser_tabela_no_papel() -> None:
    """Quatro colunas não cabem em 390 px: a tabela rola dentro do quadro."""
    css = _ler(DOCS_CSS)
    regra = re.search(r"@media \(max-width: 720px\) \{\s*table \{([^}]*)\}", css)
    assert regra, "regra de tabela para o recorte estreito ausente"
    assert "display: block" in regra.group(1)
    assert "overflow-x: auto" in regra.group(1)

    impressao = css.split("@media print", 1)[1]
    assert re.search(r"table \{\s*display: table;", impressao), (
        "no papel a tabela precisa voltar a display: table"
    )
