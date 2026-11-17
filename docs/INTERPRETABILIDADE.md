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

## 4. Dicionário das Principais Features e Dinâmica Territorial

| Variável | Fonte | Resolução | Dinâmica de Risco no Pará |
| :--- | :--- | :--- | :--- |
| `dist_concessao_m` | IDEFLOR-Bio / SEMAS | Vetorial | Menor distância a concessões e contratos de transição correlaciona-se com maior risco devido a pastos em pousio, biomassa seca acumulada e circulação antrópica. |
| `dist_borda_uc_m` | IDEFLOR-Bio / DGMUC | Vetorial | Zonas de borda sofrem efeito de borda, pressão de fogo externo da Zona de Amortecimento e facilidade de acesso. |
| `chuva_30d_mm` | CHIRPS Daily (UCSB) | 5 km | Déficit severo de precipitação nos 30 dias anteriores aumenta drásticamente o ressecamento do folhedo superficial. |
| `vpd_kpa` | ERA5-Land (ECMWF) | 9 km | Déficit de Pressão de Vapor: ar seco retira umidade rapidamente do dossel e do solo. |
| `lst_dia_c` | MOD11A1 (Terra LST) | 1 km | Temperatura da superfície terrestre; picos térmicos diurnos indicam estresse hídrico e alta susceptibilidade à queima. |
| `frac_pastagem_arbustiva`| ESA WorldCover / MapBiomas | 10 m / 30 m | Proporção de cobertura de capim e vegetação secundária (combustível fino com rápida velocidade de propagação). |
| `declividade_deg` | Copernicus GLO-30 (2024) | 30 m | Terrenos íngremes aceleram a propagação do fogo por pré-aquecimento do combustível à frente. |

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
