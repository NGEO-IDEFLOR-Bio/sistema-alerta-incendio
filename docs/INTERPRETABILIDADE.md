# Interpretabilidade do Modelo de Risco de Ignição (Frente A)

> Documento técnico de referência do Núcleo de Geotecnologias (NGEO / IDEFLOR-Bio).
> Modelo de referência: `model_v2.joblib` (`backend/artifacts/frente_a_model_card.json`,
> ref. 31/08/2026).

---

## 1. Princípio de Interpretabilidade no NGEO

O sistema de alerta do IDEFLOR-Bio adota **inteligência artificial explicável (XAI)** como requisito operacional mandatório ([D-006](file:///C:/Users/usuario/dev/sistema_alerta_incendio/DECISIONS.md)). 

Um índice de risco emitido como "caixa-preta" (apenas uma probabilidade de 0 a 1) não fornece subsídio técnico suficiente para a Gerência Regional. Ao mesmo tempo, em estrita observância à regra **D-011 (Instrumento, não instrução)**, a interpretabilidade não emite julgamentos, ordens ou recomendações de manejo; ela entrega a **decomposição matemática factual** dos fatores ambientais, climáticos e antrópicos que deslocaram a probabilidade de ignição naquela Unidade de Conservação.

---

## 2. Metodologia: TreeSHAP e Decomposição Aditiva

Utiliza-se o algoritmo **TreeSHAP** (Lundberg et al., 2020), projetado para modelos baseados em árvores de decisão empilhadas (*Gradient Boosted Decision Trees* - LightGBM).

O SHAP (*SHapley Additive exPlanations*) decompõe a predição do modelo no espaço de log-odds em uma soma linear da expectativa base com as contribuições individuais de cada feature:

$$f(x) = \phi_0 + \sum_{i=1}^{M} \phi_i(x)$$

Onde:
- $f(x)$ é a predição bruta (log-odds de ignição nos próximos 30 dias).
- $\phi_0$ é o valor base (*expected value* sobre a distribuição de treino).
- $\phi_i(x)$ é o valor de Shapley da feature $i$ para aquela célula ou recorte de UC.

A probabilidade calibrada $P(Y=1|x)$ é obtida pela aplicação da calibração isotônica sobre o somatório das contribuições.

---

## 3. Expurgo de *Nuisance Features* (Ruído Observacional)

Para treinar o modelo na Amazônia, é indispensável incluir a fração de cobertura de nuvens (`nuvem_fracao_30d`) como controle de detectabilidade: satélites ópticos (MODIS/VIIRS) não enxergam o solo sob nuvens densas, gerando falsos negativos no rótulo de queima se a variável não for controlada.

**Salvaguarda metodológica do NGEO:**
Embora `nuvem_fracao_30d` entre no ajuste do modelo para neutralizar viés de observação, ela é uma *nuisance feature* (variável de incômodo). **Ela é explicitamente expurgada da camada explicativa de SHAP entregue ao usuário.** 
O gestor da UC recebe apenas as variáveis com significado físico e ecológico real no território.

---

## 4. Dicionário Técnico de Variáveis e Nomes Sociais ("Family Friendly")

Para garantir que os gestores regionais e fiscais ambientais (que não possuem formação em ciência de dados ou física de sensores) compreendam de imediato a causa de uma elevação de risco, a camada de apresentação do sistema (painel HUD e documentação online) traduz as variáveis de código para **"Nomes Sociais"** autoexplicativos.

A tabela a seguir estabelece a equivalência canônica entre a nomenclatura interna do código/banco e os nomes acessíveis ao usuário. Ela é **gerada** a partir de `backend/src/ngeo/core/features_frente_a.py` e coberta por teste de paridade com o model card.

<!-- GERADO:INICIO dicionario-features -->
| Variável Técnica (`feature`) | Nome Social | Unidade | Fonte / Sensor | Resolução | Mecânica |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `chuva_30d_mm` | **Déficit de Chuva** | mm (acumulado em 30 dias) | CHIRPS Daily (UCSB) | 5 km, diário | Precipitação acumulada nos 30 dias anteriores. O déficit resseca a serrapilheira e amplia a combustibilidade. |
| `vpd_kpa` | **Secura do Ar (VPD)** | kPa | ERA5-Land (ECMWF) | 9 km, horário | Déficit de pressão de vapor d'água. Ar seco retira umidade da vegetação viva e acelera a propagação do fogo. |
| `lst_dia_c` | **Temperatura da Superfície** | °C | MODIS LST (MOD11A1) | 1 km, diário | Pico térmico diurno da superfície (Land Surface Temperature). Anomalia indica estresse hídrico das copas florestais. |
| `frac_floresta` | **Cobertura Florestal Nativa** | proporção (0 a 1) | MapBiomas Amazônia | 30 m | Fração de dossel florestal contínuo. Atua como fator atenuante ao manter a umidade do sub-bosque. |
| `dist_pastagem_m` | **Proximidade de Pastagem** | metros | MapBiomas, Coleção 11, classe 15 | 30 m (máscara 250 m) | Distância à borda de pastagem consolidada: combustível fino contínuo, de ignição e propagação rápidas. |
| `tempo_desde_fogo_anos` | **Tempo desde a Última Queima** | anos | MapBiomas Fogo, Coleção 5 | 30 m (agregado a 1 km) | Anos desde a última cicatriz de queima; 40 indica ausência de queima na série de 1985 a 2025. Mata queimada recente acumula combustível morto. |
| `declividade_deg` | **Declividade do Terreno** | graus | Copernicus DEM GLO-30 (ESA) | 30 m | Inclinação do relevo. Encostas favorecem o pré-aquecimento convectivo e a subida do fogo. |
| `dist_borda_uc_m` | **Proximidade da Borda da UC** | metros | DGMUC / IDEFLOR-Bio | vetorial | Distância ao perímetro legal da unidade. Faixas periféricas recebem pressão de queima externa oriunda da Zona de Amortecimento. |
| `dist_estradas_m` | **Proximidade de Estradas e Ramais** | metros | OpenStreetMap (Geofabrik, ODbL) | vetorial (máscara 250 m) | Distância à malha viária oficial e a ramais. Via primária de acesso e circulação humana. |
| `dist_deter_60d_m` | **Desmatamento Recente (DETER)** | metros | INPE / TerraBrasilis (DETER-Amz) | vetorial (máscara 250 m) | Distância a alertas de corte raso nos 60 dias anteriores à referência. Mata abatida seca e passa a alimentar o fogo. |
| `frac_sobreposicao_car` | **Sobreposição com Imóveis Rurais (CAR)** | proporção (0 a 1) | SICAR / SEMAS-PA | vetorial | Fração da célula coberta por imóveis rurais declarados no CAR; pressão de uso da terra e conflito fundiário. **Atenção:** Extrato estático do SICAR-PA (via ver-o-car-api, ~390 mil imóveis); imóveis não declarados não entram. |
| `nuvem_fracao_30d` | **Cobertura de Nuvens** *(controle, expurgada)* | proporção (0 a 1) | MODIS / VIIRS | 1 km, diário | Não é fator de risco. Usada apenas para controlar nuvens na leitura dos satélites ópticos. **Atenção:** Controle interno de detectabilidade; não é entregue na camada explicativa. |
<!-- GERADO:FIM dicionario-features -->

> **Nota Metodológica sobre Cobertura do Solo:** O sistema **não realiza classificação espectral automatizada ad-hoc de satélite** para rotular fitofisionomias de solo em tempo real. Essa abordagem é notadamente sujeita a ruídos e falsos positivos na Amazônia. Em vez disso, o modelo consome as classes consolidadas e auditadas da **Rede MapBiomas** (série histórica validada por especialistas) agregadas para a malha territorial de 1 km.

Além do top-5 usado no painel, o card v2 guarda `shap.por_uc_completo` com a média das 11 features por UC. A Figura 6 da nota pública consome esse bloco para mostrar a decomposição inteira, incluindo os fatores atenuantes que não cabem no recorte operacional do HUD.

### Visualização Oficial: SHAP Local Bar Plot

Em conformidade com a biblioteca oficial `shap` (`shap.plots.bar(shap_values[0], order=Explanation.argsort.flip)`), as contribuições locais são ordenadas por magnitude decrescente de impacto absoluto ($|\phi_i|$).

- **Barras em carmim/rosa (`#ff0051`)**: Fatores que aumentam a vulnerabilidade a fogo ($\phi_i > 0$).
- **Barras em azul (`#008bfb`)**: Fatores atenuantes ($\phi_i < 0$), notadamente a cobertura florestal nativa contínua.

---

## 5. Exibição no HUD do Frontend (Painel da UC)

Quando um alerta ou uma UC é selecionado no mapa, o frontend consulta:
`GET /api/risco/ucs/{uc_id}`

Os valores são apresentados de forma sintética no card **Risco ignição (SHAP local)**:
- Versão do modelo (`v1` ou `v2`) e data de referência do painel temporal.
- **Validade do retrato**: quando `validade_ate` já passou, o card declara "validade vencida em dd/mm/aaaa" em vez de apresentar o risco como corrente.
- Lista dos 3 a 5 fatores com maior valor absoluto de $\phi_i$, acompanhados da direção do impacto:
  - `+` (contribuição positiva: aumentou o risco de ignição).
  - `-` (contribuição negativa: reduziu o risco de ignição, ex.: chuva recente).
- Valor normalizado da feature no local (ex.: *Chuva 30d: 12.4 mm* ou *Distância concessão: 450 m*).

---

## 6. Integridade e Prevenção de Vazamento Espacial (Spatial Block CV)

O card da v1 mediu o custo do vazamento: `AUC-PR = 0.4046` com split aleatório de pixels contra `0.0083` com UCs inteiras retidas (prevalência 0,37%). A v2 mantém o protocolo e acrescenta **embargo de 5 km** na fronteira do bloco, porque UCs vizinhas compartilham borda e as distâncias a DETER/estradas são contínuas entre elas.

Resultado v2 (5 folds, 1.154.428 células, 1.962 positivos, prevalência 0,17%, estação seca de 2026):

- `AUC-PR` média por fold = **0,0272** (16× a prevalência), desvio entre folds 0,0237.
- `Recall@10%` média por fold = **0,7378** contra **0,4860** do baseline só-clima.
- Definição do card v1 (top-k global, recall por UC) = **0,4325** contra 0,3039 da v1 — comparável, mesmo protocolo.
- `Recall@10%` com k dentro de cada UC = 0,4323 (15 UCs com positivos).
- Drivers globais: `tempo_desde_fogo_anos`, `dist_estradas_m`, `dist_deter_60d_m`, `dist_pastagem_m` e `vpd_kpa`.

> A curva de calibração agregada entre folds cobre prevalências de 0,02% a 0,9%; a leitura correta é por fold. O modelo completo supera o baseline climático em AUC-PR em todos os cinco folds.

---

## 7. Variáveis da v2 (DETER, pastagem, estradas e histórico de fogo)

A v2 substitui aproximações indiretas (`dist_concessao_m`, `dist_contrato_transicao_m`) por vetores diretos de ignição e combustível. As quatro variáveis novas (`dist_deter_60d_m`, `dist_pastagem_m`, `dist_estradas_m`, `tempo_desde_fogo_anos`) estão descritas na tabela canônica do §4, junto com as demais — não há lista paralela.

Variáveis auxiliares calculadas e mantidas no painel, fora do contrato do card: `area_deter_3km_ha` (soma de área DETER em raio de 3 km), `frac_pastagem` (fração da célula) e `frac_sobreposicao_car` (ausente: SICAR/SEMAS não acessível — declarada, não imputada).

> **Correção de premissa:** o endpoint do plano (`deter-amz-nb:deter_amz`) não existe no GeoServer publicado; o namespace real é `deter-amz` e a data vem em `view_date`. Corte raso = `DESMATAMENTO_CR` + `DESMATAMENTO_VEG`; `DEGRADACAO` e `CS_*` não entram.

> **Métrica de validação:** `recall_at_10pct` é a média por fold do recall nas 10% células de maior risco, com seleção por posto (não por limiar de probabilidade calibrada, que empata em degraus). `recall_at_10pct_por_uc` usa k dentro de cada UC; `recall_at_10pct_v1_style` reproduz a definição do card v1 (top-k global, recall por UC) para comparação direta.
