"""Dicionário canônico das variáveis da Frente A (risco de ignição).

Fonte única da verdade para a documentação pública e o dicionário técnico.
O teste ``tests/test_features_frente_a.py`` garante que este dicionário cobre
exatamente as features do ``frente_a_model_card.json``: nenhuma variável do
modelo pode ficar sem descrição, e nenhuma variável descrita pode sobrar.

Os nomes sociais e as fontes seguem ``docs/INTERPRETABILIDADE.md`` e
``docs/PLANO_FRENTE_A_V2.md``. Alterações aqui exigem regenerar as tabelas::

    python scripts/gerar_docs_features.py

e conferir com::

    python scripts/gerar_docs_features.py --check
"""

from __future__ import annotations

from dataclasses import dataclass

MARCADOR_INICIO = "<!-- GERADO:INICIO dicionario-features -->"
MARCADOR_FIM = "<!-- GERADO:FIM dicionario-features -->"


@dataclass(frozen=True, slots=True)
class FeatureFrenteA:
    """Metadados auditáveis de uma variável entregue ao gestor."""

    chave: str
    nome_social: str
    fonte: str
    unidade: str
    resolucao: str
    mecanica: str
    papel: str = "modelo"  # "modelo" (entra no SHAP) ou "controle" (expurgada)
    observacao: str = ""


FEATURES_FRENTE_A: tuple[FeatureFrenteA, ...] = (
    FeatureFrenteA(
        chave="chuva_30d_mm",
        nome_social="Déficit de Chuva",
        fonte="CHIRPS Daily (UCSB)",
        unidade="mm (acumulado em 30 dias)",
        resolucao="5 km, diário",
        mecanica=(
            "Precipitação acumulada nos 30 dias anteriores. O déficit resseca a "
            "serrapilheira e amplia a combustibilidade."
        ),
    ),
    FeatureFrenteA(
        chave="vpd_kpa",
        nome_social="Secura do Ar (VPD)",
        fonte="ERA5-Land (ECMWF)",
        unidade="kPa",
        resolucao="9 km, horário",
        mecanica=(
            "Déficit de pressão de vapor d'água. Ar seco retira umidade da vegetação "
            "viva e acelera a propagação do fogo."
        ),
    ),
    FeatureFrenteA(
        chave="lst_dia_c",
        nome_social="Temperatura da Superfície",
        fonte="MODIS LST (MOD11A1)",
        unidade="°C",
        resolucao="1 km, diário",
        mecanica=(
            "Pico térmico diurno da superfície (Land Surface Temperature). Anomalia "
            "indica estresse hídrico das copas florestais."
        ),
    ),
    FeatureFrenteA(
        chave="frac_floresta",
        nome_social="Cobertura Florestal Nativa",
        fonte="MapBiomas Amazônia",
        unidade="proporção (0 a 1)",
        resolucao="30 m",
        mecanica=(
            "Fração de dossel florestal contínuo. Atua como fator atenuante ao manter "
            "a umidade do sub-bosque."
        ),
    ),
    FeatureFrenteA(
        chave="dist_pastagem_m",
        nome_social="Proximidade de Pastagem",
        fonte="MapBiomas, Coleção 11, classe 15",
        unidade="metros",
        resolucao="30 m (máscara 250 m)",
        mecanica=(
            "Distância à borda de pastagem consolidada: combustível fino contínuo, de "
            "ignição e propagação rápidas."
        ),
    ),
    FeatureFrenteA(
        chave="tempo_desde_fogo_anos",
        nome_social="Tempo desde a Última Queima",
        fonte="MapBiomas Fogo, Coleção 5",
        unidade="anos",
        resolucao="30 m (agregado a 1 km)",
        mecanica=(
            "Anos desde a última cicatriz de queima; 40 indica ausência de queima na "
            "série de 1985 a 2025. Mata queimada recente acumula combustível morto."
        ),
    ),
    FeatureFrenteA(
        chave="declividade_deg",
        nome_social="Declividade do Terreno",
        fonte="Copernicus DEM GLO-30 (ESA)",
        unidade="graus",
        resolucao="30 m",
        mecanica=(
            "Inclinação do relevo. Encostas favorecem o pré-aquecimento convectivo e a "
            "subida do fogo."
        ),
    ),
    FeatureFrenteA(
        chave="dist_borda_uc_m",
        nome_social="Proximidade da Borda da UC",
        fonte="DGMUC / IDEFLOR-Bio",
        unidade="metros",
        resolucao="vetorial",
        mecanica=(
            "Distância ao perímetro legal da unidade. Faixas periféricas recebem pressão "
            "de queima externa oriunda da Zona de Amortecimento."
        ),
    ),
    FeatureFrenteA(
        chave="dist_estradas_m",
        nome_social="Proximidade de Estradas e Ramais",
        fonte="OpenStreetMap (Geofabrik, ODbL)",
        unidade="metros",
        resolucao="vetorial (máscara 250 m)",
        mecanica=(
            "Distância à malha viária oficial e a ramais. Via primária de acesso e "
            "circulação humana."
        ),
    ),
    FeatureFrenteA(
        chave="dist_deter_60d_m",
        nome_social="Desmatamento Recente (DETER)",
        fonte="INPE / TerraBrasilis (DETER-Amz)",
        unidade="metros",
        resolucao="vetorial (máscara 250 m)",
        mecanica=(
            "Distância a alertas de corte raso nos 60 dias anteriores à referência. "
            "Mata abatida seca e passa a alimentar o fogo."
        ),
    ),
    FeatureFrenteA(
        chave="frac_sobreposicao_car",
        nome_social="Sobreposição com Imóveis Rurais (CAR)",
        fonte="SICAR / SEMAS-PA",
        unidade="proporção (0 a 1)",
        resolucao="vetorial",
        mecanica=(
            "Fração da célula coberta por imóveis rurais declarados no CAR; pressão de "
            "uso da terra e conflito fundiário."
        ),
        observacao=(
            "O card v2 lista a variável em `features_utilizadas` e, ao mesmo tempo, "
            "declara a base SICAR/SEMAS indisponível em `limitacoes_declaradas`."
        ),
    ),
    FeatureFrenteA(
        chave="nuvem_fracao_30d",
        nome_social="Cobertura de Nuvens",
        fonte="MODIS / VIIRS",
        unidade="proporção (0 a 1)",
        resolucao="1 km, diário",
        mecanica=(
            "Controle estatístico de detectabilidade dos satélites ópticos. Não é fator "
            "ecológico e é expurgada da camada explicativa entregue ao gestor."
        ),
        papel="controle",
    ),
)


def chaves_modelo() -> set[str]:
    """Chaves que entram no modelo (inclui o controle expurgado do SHAP)."""
    return {f.chave for f in FEATURES_FRENTE_A}


def chaves_explicativas() -> set[str]:
    """Chaves efetivamente explicadas ao gestor (sem a nuisance feature)."""
    return {f.chave for f in FEATURES_FRENTE_A if f.papel != "controle"}


def _escapar(valor: str) -> str:
    return valor.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tabela_html() -> str:
    """Tabela HTML da nota pública, gerada a partir do dicionário."""
    linhas = [
        "<table>",
        "  <thead>",
        "    <tr>",
        "      <th>Indicador (nome social e chave técnica)</th>",
        "      <th>Fonte oficial e sensor</th>",
        "      <th>Unidade e resolução</th>",
        "      <th>Mecânica no território</th>",
        "    </tr>",
        "  </thead>",
        "  <tbody>",
    ]
    for f in FEATURES_FRENTE_A:
        selo = (
            ' <span class="selo-controle">controle · expurgada do SHAP</span>'
            if f.papel == "controle"
            else ""
        )
        linhas.extend(
            [
                "    <tr>",
                f"      <td><strong>{_escapar(f.nome_social)}</strong>{selo}"
                f"<br><code>{_escapar(f.chave)}</code></td>",
                f"      <td>{_escapar(f.fonte)}</td>",
                f"      <td>{_escapar(f.unidade)}<br>{_escapar(f.resolucao)}</td>",
                f"      <td>{_escapar(f.mecanica)}</td>",
                "    </tr>",
            ]
        )
    linhas.extend(["  </tbody>", "</table>"])
    return "\n".join(linhas)


def tabela_markdown() -> str:
    """Tabela Markdown do dicionário técnico, gerada a partir do dicionário."""
    linhas = [
        "| Variável Técnica (`feature`) | Nome Social | Unidade | Fonte / Sensor | "
        "Resolução | Mecânica |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in FEATURES_FRENTE_A:
        papel = " *(controle, expurgada)*" if f.papel == "controle" else ""
        obs = f" **Atenção:** {f.observacao}" if f.observacao else ""
        linhas.append(
            f"| `{f.chave}` | **{f.nome_social}**{papel} | {f.unidade} | {f.fonte} | "
            f"{f.resolucao} | {f.mecanica}{obs} |"
        )
    return "\n".join(linhas)


def substituir_bloco(texto: str, bloco: str) -> str:
    """Troca o conteúdo entre os marcadores gerados, preservando o resto do arquivo."""
    inicio = texto.find(MARCADOR_INICIO)
    fim = texto.find(MARCADOR_FIM)
    if inicio == -1 or fim == -1 or fim < inicio:
        raise ValueError("marcadores dicionario-features ausentes ou fora de ordem")
    return (
        f"{texto[:inicio]}{MARCADOR_INICIO}\n{bloco}\n{MARCADOR_FIM}"
        f"{texto[fim + len(MARCADOR_FIM) :]}"
    )
