"""Paridade entre o dicionário canônico, o model card e a documentação.

O dicionário de ``ngeo.core.features_frente_a`` é a fonte única das tabelas
publicadas. Este teste reprova a build quando:

- o card traz uma variável sem descrição (ou o dicionário descreve uma que sumiu);
- a variável de controle deixa de ser a única expurgada;
- as tabelas da nota e do dicionário técnico divergem do gerador;
- uma variável removida na v2 volta a aparecer na documentação pública.
"""

from __future__ import annotations

import json
from pathlib import Path

from ngeo.core.features_frente_a import (
    MARCADOR_FIM,
    MARCADOR_INICIO,
    chaves_explicativas,
    chaves_modelo,
    substituir_bloco,
    tabela_html,
    tabela_markdown,
)
from ngeo.core.figura_shap import render_figura
from ngeo.core.figura_shap import substituir_bloco as substituir_figura

RAIZ = Path(__file__).resolve().parents[1]
CARD = RAIZ / "backend" / "artifacts" / "frente_a_model_card.json"
NOTA = RAIZ / "frontend" / "docs.html"
DOC_TECNICO = RAIZ / "docs" / "INTERPRETABILIDADE.md"


def _card() -> dict:
    return json.loads(CARD.read_text(encoding="utf-8"))


def _bloco_gerado(caminho: Path) -> str:
    texto = caminho.read_text(encoding="utf-8")
    inicio = texto.find(MARCADOR_INICIO)
    fim = texto.find(MARCADOR_FIM)
    assert inicio != -1 and fim > inicio, f"marcadores ausentes em {caminho.name}"
    return texto[inicio : fim + len(MARCADOR_FIM)]


def test_dicionario_cobre_exatamente_as_features_do_card() -> None:
    card = _card()
    assert chaves_modelo() == set(card["features"])
    assert chaves_explicativas() == set(card["features_utilizadas"])


def test_apenas_a_nuisance_e_controle() -> None:
    card = _card()
    removidas = set(card["nuisance_features_removidas_do_shap"])
    assert removidas == chaves_modelo() - chaves_explicativas()
    assert removidas == {"nuvem_fracao_30d"}


def test_card_nao_declara_fonte_indisponivel_para_variavel_usada() -> None:
    """O card não pode listar a variável e negar a fonte na mesma seção (#55)."""
    card = _card()
    limitacoes = " ".join(card.get("limitacoes_declaradas", []))
    if "frac_sobreposicao_car" in card["features_utilizadas"]:
        assert "SICAR/SEMAS nao acessivel" not in limitacoes
        assert "SICAR/SEMAS não acessível" not in limitacoes


def test_toda_variavel_tem_metadados_auditaveis() -> None:
    from ngeo.core.features_frente_a import FEATURES_FRENTE_A

    for f in FEATURES_FRENTE_A:
        for campo in (f.nome_social, f.fonte, f.unidade, f.resolucao, f.mecanica):
            assert campo.strip(), f"{f.chave}: campo vazio"


def test_blocos_publicados_sao_identicos_ao_gerador() -> None:
    for caminho, gerar in ((NOTA, tabela_html), (DOC_TECNICO, tabela_markdown)):
        texto = caminho.read_text(encoding="utf-8")
        assert substituir_bloco(texto, gerar()) == texto, (
            f"{caminho.name} desatualizado: rode `python scripts/gerar_docs_features.py`"
        )


def test_docs_publica_todas_as_variaveis_do_modelo() -> None:
    from ngeo.core.features_frente_a import FEATURES_FRENTE_A

    bloco = _bloco_gerado(NOTA)
    for f in FEATURES_FRENTE_A:
        assert f.nome_social in bloco, f"nome ausente na nota: {f.nome_social}"
        assert f"<code>{f.chave}</code>" not in bloco, (
            f"chave técnica vazada na nota pública: {f.chave}"
        )


def test_variaveis_removidas_na_v2_nao_voltam_a_nota() -> None:
    nota = NOTA.read_text(encoding="utf-8")
    for fantasma in ("dist_concessao_m", "frac_pastagem_arbustiva"):
        assert fantasma not in nota, f"variável fora do modelo na nota: {fantasma}"


def test_figura_6_esta_sincronizada_com_o_card() -> None:
    texto = NOTA.read_text(encoding="utf-8")
    esperado = substituir_figura(texto, render_figura(_card()))
    assert esperado == texto, "Figura 6 desatualizada: rode `python scripts/gerar_figura_shap.py`"


def test_figura_6_mostra_todas_as_variaveis_da_uc() -> None:
    card = _card()
    completo = card["shap"]["por_uc_completo"]["8"]
    texto = NOTA.read_text(encoding="utf-8")
    inicio = texto.find("GERADO:INICIO figura-shap-uc8")
    fim = texto.find("GERADO:FIM figura-shap-uc8")
    bloco = texto[inicio:fim]
    assert bloco.count('class="shap-fator"') == len(completo) == 11
    for driver in completo:
        assert f"{driver['mean_shap']:+.3f}" in bloco, f"valor ausente: {driver['feature']}"
