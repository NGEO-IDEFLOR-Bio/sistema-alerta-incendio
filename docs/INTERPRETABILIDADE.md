# Interpretabilidade do Modelo de Risco de Ignição (Frente A)

> Documento técnico de referência do Núcleo de Geotecnologias (NGEO / IDEFLOR-Bio).
> Modelo de referência: `model_v1.joblib` (`artifacts/model_card.json`).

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

A tabela a seguir estabelece a equivalência canônica entre a nomenclatura interna do código/banco e os nomes acessíveis ao usuário:

| Variável Técnica (`feature`) | Nome Social ("Family Friendly") | Unidade | Sensor / Fonte | Resolução | Dinâmica de Risco e Significado Territorial no Pará |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `chuva_30d_mm` | **Déficit de Chuva** | mm (acumulado) | CHIRPS Daily (UCSB) | 5 km diário | Déficit severo de precipitação nos 30 dias anteriores (satélite + pluviômetros). Causa dessecação profunda da serrapilheira na mata e amplia a combustibilidade. |
| `dist_concessao_m` | **Proximidade de Concessões Florestais** | metros | SEMAS-PA / IDEFLOR-Bio | Vetorial | Distância euclidiana a polígonos oficiais de concessões florestais e contratos de manejo. Correlaciona-se com maior circulação humana, estradas de arraste e pressão nas bordas. |
| `lst_dia_c` | **Temperatura da Superfície** | °C | MODIS LST (MOD11A1) | 1 km diário | Pico térmico da superfície diurna (Land Surface Temperature). Anomalias térmicas expressam estresse hídrico severo das copas florestais. |
| `dist_borda_uc_m` | **Proximidade da Borda da UC** | metros | DGMUC / IDEFLOR-Bio | Vetorial | Distância ao perímetro oficial da unidade. Faixas periféricas sofrem efeito de borda e pressão de fogo oriunda da Zona de Amortecimento. |
| `frac_floresta` | **Cobertura Florestal Nativa** | % / proporção | MapBiomas Amazônia | 30 m | Percentual de cobertura por dossel florestal contínuo. Atua como escudo microclimático e amortecedor de umidade interna (**fator atenuante, SHAP negativo**). |
| `vpd_kpa` | **Secura do Ar (VPD)** | kPa | ERA5-Land (ECMWF) | 9 km horário | Déficit de Pressão de Vapor d'água na atmosfera. Ar atmosférico seco extrai rapidamente a umidade da vegetação viva e acelera a taxa de alastramento. |
| `declividade_deg` | **Declividade do Terreno** | graus | Copernicus GLO-30 | 30 m | Inclinação do relevo via radar interferométrico. Encostas aceleram a subida do fogo por pré-aquecimento convectivo. |
| `frac_pastagem_arbustiva` | **Pastagem / Vegetação Arbustiva** | proporção | MapBiomas Amazônia | 30 m | Proporção de gramíneas e vegetação secundária: combustível fino com altíssima inflamabilidade e velocidade de queima imediata. |
| `nuvem_fracao_30d` | *(Nuisance feature - expurgada)* | proporção | MODIS / VIIRS | 1 km diário | Controle estatístico de detectabilidade dos satélites. **Não é exibida ao usuário** por não constituir fator ecológico de risco de solo. |

> **Nota Metodológica sobre Cobertura do Solo:** O sistema **não realiza classificação espectral automatizada ad-hoc de satélite** para rotular fitofisionomias de solo em tempo real. Essa abordagem é notadamente sujeita a ruídos e falsos positivos na Amazônia. Em vez disso, o modelo consome as classes consolidadas e auditadas da **Rede MapBiomas** (série histórica validada por especialistas) agregadas para a malha territorial de 1 km.

### Visualização Oficial: SHAP Local Bar Plot

Em conformidade com a biblioteca oficial `shap` (`shap.plots.bar(shap_values[0], order=Explanation.argsort.flip)`), as contribuições locais são ordenadas por magnitude decrescente de impacto absoluto ($|\phi_i|$).

- **Barras em carmim/rosa (`#ff0051`)**: Fatores que aumentam a vulnerabilidade a fogo ($\phi_i > 0$).
- **Barras em azul (`#008bfb`)**: Fatores atenuantes ($\phi_i < 0$), notadamente a cobertura florestal nativa contínua.

---

## 5. Exibição no HUD do Frontend (Painel da UC)

Quando um alerta ou uma UC é selecionado no mapa, o frontend consulta:
`GET /api/risco/ucs/{uc_id}`

Os valores são apresentados de forma sintética no card **Risco ignição (SHAP local)**:
- Versão do modelo (`v1`) e data de referência do painel temporal.
- Lista dos 3 a 5 fatores com maior valor absoluto de $\phi_i$, acompanhados da direção do impacto:
  - `+` (contribuição positiva: aumentou o risco de ignição).
  - `-` (contribuição negativa: reduziu o risco de ignição, ex.: chuva recente).
- Valor normalizado da feature no local (ex.: *Chuva 30d: 12.4 mm* ou *Distância concessão: 450 m*).

---

## 6. Integridade e Prevenção de Vazamento Espacial (Spatial Block CV)

O documento [`backend/artifacts/frente_a_model_card.json`](file:///C:/Users/usuario/dev/sistema_alerta_incendio/backend/artifacts/frente_a_model_card.json) documenta formalmente o comparativo métrico que atesta a honestidade do modelo:

1. **Validação Incorreta (Random CV sobre pixels)**:
   - Apresenta `AUC-PR = 0.4046` enganosa devido à forte autocorrelação espacial entre células vizinhas de 1 km.
2. **Validação Rigorosa do NGEO (Spatial Block CV por UC)**:
   - UCs inteiras são retidas no conjunto de teste.
   - `AUC-PR = 0.0083` (prevalência natural rara de 0.37%), capturando **30.39% das ignições reais nas 10% células de maior risco** (`Recall@10% = 0.3039`).
   - Validação temporal estrita contra baseline climático demonstra que a inclusão das variáveis espaciais e antrópicas do IDEFLOR mais do que dobra a acurácia de detecção antecipada.
