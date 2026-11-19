# Plano de Engenharia e Treinamento: Modelo Preditivo de Risco de Ignição v2 (Frente A)

> **Repositório de Pesquisa:** `NGEO-IDEFLOR-Bio/ml-fire-alert`  
> **Destino do Artefato Operacional:** `sistema_alerta_incendio/backend/artifacts/frente_a_model_card.json`  
> **Diretrizes Arquiteturais:** Decisões D-002, D-006, D-010 e D-011.

---

## 1. Contexto e Motivação da Versão 2

O modelo Frente A v1 utiliza variáveis de proximidade indireta como `dist_concessao_m`. Na prática, essa variável atua como aproximação (*proxy*) de tráfego e borda antrópica, mas carece de causalidade biofísica direta sobre o fogo.

A versão v2 tem como objetivo substituir essas variáveis indiretas por **vetores diretos de ignição e combustível**, aproveitando:
1. A classe de **Pastagem (classe 15)** nativa e mapeada pelo MapBiomas a 30 metros de resolução.
2. Alertas recentes de corte raso do **DETER (INPE)**, que identificam biomassa derrubada e desidratada no solo antes do fogo.
3. A malha consolidada de **estradas oficiais e ramais vicinais** de arraste madeireiro.
4. O histórico de cicatrizes de queimada do **MapBiomas Fogo**.

---

## 2. Conjunto de Variáveis (Features da v2)

### 2.1. Novas Variáveis Prioritárias
| Variável | Fonte Oficial | Tipo / Unidade | Mecânica e Causalidade Biofísica |
| :--- | :--- | :--- | :--- |
| `dist_deter_60d_m` | INPE / TerraBrasilis (DETER) | Metros (mínima) | Distância euclidiana a alertas de corte raso nos últimos 60 dias. Fogo na Amazônia exige dessecação prévia da mata abatida. |
| `area_deter_3km_ha` | INPE / DETER | Hectares (soma) | Volume de desmatamento recente no raio de 3 km da célula. |
| `dist_pastagem_m` | MapBiomas (Classe 15) | Metros (mínima) | Distância euclidiana à borda da pastagem consolidada mais próxima (combustível fino contínuo com alta inflamabilidade). |
| `frac_pastagem` | MapBiomas (Classe 15) | Proporção (0 a 1) | Fração da célula de 1 km² coberta por pastagem. |
| `dist_estradas_m` | OSM + Imazon (Estradas/Ramais)| Metros (mínima) | Distância a rodovias, estradas vicinais e ramais clandestinos (vetor primário de acesso e circulação humana). |
| `tempo_desde_fogo_anos` | MapBiomas Fogo | Anos inteiros | Anos decorridos desde a última cicatriz de queima detectada na célula. Mata queimada recente acumula árvores mortas no sub-bosque. |
| `frac_sobreposicao_car` | SICAR / SEMAS-PA | Proporção (0 a 1) | Proporção da célula coberta por imóveis rurais declarados no CAR (conflito fundiário e pressão de uso da terra). |

### 2.2. Variáveis Climáticas e Estruturais Mantidas da v1
- `chuva_30d_mm`: Precipitação acumulada nos últimos 30 dias (CHIRPS Daily, 5 km).
- `vpd_kpa`: Déficit de Pressão de Vapor d'água na atmosfera (ERA5-Land, 9 km).
- `lst_dia_c`: Temperatura diurna da superfície da vegetação (MODIS LST MOD11A1, 1 km).
- `frac_floresta`: Cobertura florestal densa contínua (MapBiomas, atenuante natural).
- `dist_borda_uc_m`: Distância ao limite legal da Unidade de Conservação (DGMUC / IDEFLOR-Bio).
- `declividade_deg`: Inclinação do terreno (Copernicus DEM GLO-30).
- `nuvem_fracao_30d`: Fração de cobertura de nuvens nos últimos 30 dias (usada apenas como controle interno de detectabilidade; expurgada da camada explicativa entregue ao SHAP).

---

## 3. Roteiro de Implementação no `ml-fire-alert`

### Passo 1: Extração e Ingestão dos Polígonos
1. **DETER (Alertas Recentes)**:
   - Endpoint WFS TerraBrasilis: `https://terrabrasilis.dpi.inpe.br/geoserver/wfs?service=wfs&version=2.0.0&request=GetFeature&typeNames=deter-amz-nb:deter_amz&outputFormat=application/json`
   - Filtrar polígonos com `date >= (data_painel - 60 dias)`.
2. **Pastagem e Fogo Histórico (MapBiomas)**:
   - Extrair a classe 15 (Pastagem) da Coleção mais recente do MapBiomas via GEE ou arquivos GeoTIFF de referência do Pará.
   - Extrair a camada acumulada de cicatrizes de fogo dos últimos 5 anos do MapBiomas Fogo.
3. **Malha Viária**:
   - Compilar rodovias oficiais (DNIT/SETRAN) com o mapeamento de estradas vicinais e ramais (Imazon SAD ou OpenStreetMap).

### Passo 2: Cálculo Espacial para a Grade de 1 km
- Para cada centroide do grid de células de 1 km cobrindo as 29 UCs estaduais e a Zona de Amortecimento de 10 km:
  - Calcular as distâncias euclidianas mínimas e interseções (`dist_deter_60d_m`, `dist_pastagem_m`, `dist_estradas_m`).
  - Associar as métricas climáticas diárias da janela correspondente.

### Passo 3: Treinamento com Prevenção Estrita de Vazamento Espacial
- **Mecanismo Mandatório:** **Spatial Block Cross-Validation por Unidade de Conservação**.
  - Jamais misturar pixels vizinhos entre treino e teste.
  - Reter UCs inteiras como bloco de teste independente.
- **Modelo:** `LGBMClassifier` com calibração isotônica de probabilidade (`IsotonicRegression` ou `CalibratedClassifierCV`).
- **Métrica Alvo:** Superar o benchmark da v1:
  - `Recall@10% >= 0.35` (capturar mais de 35% das ignições reais nas 10% células de maior risco predito sob validação espacial em blocos).

### Passo 4: Interpretabilidade TreeSHAP e Expurgo de Ruído
- Rodar o `shap.TreeExplainer` no modelo calibrado.
- **Expurgo mandatório:** Remover a feature `nuvem_fracao_30d` do array de explicação que segue para o usuário/artefato.
- Ordenar os fatores locais com `order=Explanation.argsort.flip` para validação das magnitudes $| \phi_i |$.

---

## 4. Contrato de Exportação do Artefato

Ao final do treinamento no repositório `ml-fire-alert`, gerar o arquivo `artifacts/frente_a_model_card.json` no schema esperado pelo sistema operacional:

```json
{
  "versao_modelo": "v2",
  "data_treino": "YYYY-MM-DD",
  "base_referencia": "Agosto/2026",
  "algoritmo": "LightGBM + TreeSHAP + Calibração Isotônica",
  "metricas_validacao": {
    "protocolo": "Spatial Block CV por UC",
    "auc_pr": 0.012,
    "prevalencia_natural": 0.0037,
    "recall_at_10pct": 0.362,
    "baseline_climatico_recall": 0.141
  },
  "features_utilizadas": [
    "chuva_30d_mm",
    "dist_deter_60d_m",
    "dist_pastagem_m",
    "dist_estradas_m",
    "lst_dia_c",
    "vpd_kpa",
    "dist_borda_uc_m",
    "frac_floresta",
    "declividade_deg",
    "tempo_desde_fogo_anos"
  ],
  "top_drivers_ucs": {
    "1": [
      {"feature": "dist_deter_60d_m", "mean_shap": 0.485},
      {"feature": "chuva_30d_mm", "mean_shap": 0.420},
      {"feature": "dist_estradas_m", "mean_shap": 0.310},
      {"feature": "dist_pastagem_m", "mean_shap": 0.225},
      {"feature": "frac_floresta", "mean_shap": -0.190}
    ]
  }
}
```

O sistema operacional de alertas (`sistema_alerta_incendio`) consome automaticamente este JSON atualizando o dashboard HUD e os alertas sem necessidade de alteração de código na infraestrutura do backend.
