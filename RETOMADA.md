# RETOMADA  -  estado atual e próximos passos

> Entrada para retomar. Leia: `AGENTS.md` → este arquivo → `ISSUES.md` → `TAREFAS.md` → `BUILD.md`.
> Atualizado: 24/11/2026 (T26  -  simbologia vetorial do mapa).

## Estado atual

- **F0 (bootstrap)  -   concluída em 21/10/2026.**
  - `AGENTS.md`, `RETOMADA.md`, `ISSUES.md`, `TAREFAS.md`, `BUILD.md`, `DECISIONS.md`,
    `PLANO_ARQUITETURA.md`, `.gitignore`, `.gitattributes`, `.env.example` criados.
  - Repo git inicializado; `.env` e `secrets/` **fora** do versionamento.
  - Arquitetura anterior movida para `docs/arquivo/arquitetura_do_backend_do_sistema.md`.
  - **Nenhum backend escrito ainda.** Sem `backend/`, sem `frontend/`, sem docker-compose.
- **F0b (T0)  -   concluída em 21/10/2026.** Estado da arte + 1ª coleta real.
  - **`docs/ESTADO_DA_ARTE.md`**  -  11 seções, ~70 fontes externas citadas com URL e data
    de acesso (21/10/2026). Detecção NRT, modelos de risco, propagação, datasets,
    sistemas já existentes no Brasil/Amazônia, lacuna real e riscos.
  - **Coleta real do FIRMS**  -  `scripts/probe_firms.py`: **uma** chamada a
    `/api/area/csv/<MAP_KEY>/VIIRS_NOAA20_NRT/<bbox do Pará>/1/2026-10-19` → **811 registros**,
    14 colunas. Payload cru + relatório de schema em `data/probes/` (gitignored); recorte de
    6 linhas versionado em `tests/fixtures/` como fixture do teste.
  - `pyproject.toml` (ruff + pytest na raiz), `tests/test_probe_firms.py` (16 testes, **sem rede**).
  - Schema **real** ≠ schema documentado: `acq_time` é HHMM **sem zero à esquerda**
    (`353` = 03:53), `confidence` vem como `l`/`n`/`h`, `satellite` vem como `N20`, VIIRS não
    tem `brightness`/`bright_t31` (tem `bright_ti4`/`bright_ti5`), lat/lon com 2–5 decimais
    variáveis.
- **Dados de referência recebidos (21/10/2026):**
  - `data/shapes_de_todas_as_unidades_com_gerencia.geojson`  -  **29 UCs com gerência DGMUC**
    (9 gerências), `id` 1..29, EPSG:4326. Digest e procedência em `data/README.md`.
  - `visualizador/data/zoneamentos_ucs_estaduais.geojson`  -  **252 zonas de plano de manejo**.
    Entra **verbatim** (D-009): sem taxonomia global, sem normalização.
     **Medido na F1 (21/10/2026):** 243 zonas resolvidas a uma UC por **sobreposição
    espacial**, 9 sem UC (8 sem sobreposição + 1 sem geometria no arquivo) →
    **20 das 29 UCs** têm zoneamento (o repo afirmava 16  -  contagem de strings do campo
    truncado `UNIDADE`; issue #24 e #38).
  -  **Issue #21 resolvida no arquivo**: `GRCN-l/ll/lll` → `GRCN-I/II/III`, sem tocar em
    geometria (29 features, mesmos bytes). Digest original e corrigido no `data/README.md`.
- **Decisões fechadas:** D-001 MapLibre · D-002 duas frentes em paralelo ·
  D-003 alerta termina na notificação, sem máquina de estados · D-004 todas as fontes ·
  D-005 DS compartilhado `ngeo-ds` · D-006 sistema ≠ pesquisa · D-007 roteamento por
  gerência regional (**dependência resolvida**) · D-008 latência-alvo ≤1 h
  (**revisada por D-015**) · D-009 zoneamento = contexto que aponta para o plano, **não** filtro ·
  D-010 o sistema **nunca descarta foco em silêncio**  -  qualifica a confiança ·
  D-011 instrumento, não instrução ·
  **D-012** fontes de focos (primária/fallback/ordem) · **D-013** política de dedup cross-sensor
  · **D-014** schema canônico definitivo + CAP · **D-015** revisão da latência-alvo ·
  **D-016** fronteira de produto (o que o NGEO é e o que não é).
- **Ativos já disponíveis no `.env`:** `GEE_PROJECT_ID` + `GEE_CREDENTIALS_JSON`,
  `TUNNEL_TOKEN` (Cloudflare), uma chave do Sentinel Hub em `secrets/`, e a **MAP_KEY do
  FIRMS** (obtida em 21/10/2026). `GEMINI_API_KEY` / `OPENROUTER_API_KEY` ficam para a frente A.
  ️ `DATABASE_URL` está **vazia** no `.env` (issue #34)  -  a `RETOMADA` anterior
  afirmava que estava lá.

## O que a T0 mudou no plano (leitura obrigátoria antes da F1)

1. **Latência-alvo (D-015).** URT/RT do FIRMS são **só EUA/Canadá**; para o Pará o
   piso do FIRMS NRT é **< 3 h**. O alvo de 1 h só vale para **recência via GOES**
   (10 min). Comunicação: *recência ≤ 30 min* + *detecção NRT < 3 h* + *risco diário*.
2. **Fontes (D-012).** Primária: FIRMS **VIIRS** (375 m). Recência: NOAA **GOES ABI L2 FDC**.
   Fallback: **INPE Programa Queimadas / BDQueimadas** (aberto, **sem chave**  -  o nome
   "MONITORQUEIMADAS" não existe). MapBiomas **Alerta** é **desmatamento**, não fogo.
3. **Dedup (D-013).** Mesmo fogo = `|Δt| ≤ 6 h` **e** `d ≤ max(raio_pixel_m)`. O dedup
   **agrupa** (`focos_grupos`), **não apaga** (D-010). A janela de 6 h ainda tem de ser
   **calibrada** (issue #32).
4. **Schema (D-014).** `focos` ganhou `produto`, `satelite_codigo`, `versao_produto`,
   `scan_angle`, `track_angle`, `dia_noite`, `posicao_terreno_corrigida`, brilho
   parametrizado por banda, `confianca` canônica + `confianca_crua`, `grupo_id`.
   Novas tabelas: `focos_grupos`, `fontes`, `parametros_dedup`.
5. **Padrão de mensagem:** **CAP (ITU-T X.1303 / OASIS v1.2)**  -  não "ITU-R BT.839",
   que **não foi localizada** (T.839 da ITU-T é JPEG XR).
6. **Lacuna do NGEO:** **se sustenta em 2 de 4** (roteamento por Gerência Regional +
   citação do zoneamento). "SHAP local por UC" **já existe** (Cerrado, preprint
   jun/2026; e Triunfo do Xingu)  -  a originalidade é **ignição + risco por UC do
   IDEFLOR + SHAP no alerta**. "Offline" é decisão de produto, não lacuna de domínio.
   Ver `docs/ESTADO_DA_ARTE.md` §6-f.
7. **Fronteira de produto gravada (D-016, 21/10/2026).** Reapurado com **ALARMES**
   (LASA/UFRJ), **SIFAU** e **Savana**  -  que **não abafam** a lacuna, mas ocupam o
   espaço "estatística por ROI/UC" e "alerta por proximidade". O NGEO **não** fará:
   estatística histórica por UC · reprocessamento de área queimada · índice de
   perigo · app de proximidade · ferramenta de campo citizen-science. Objeto primário do
   dashboard: **fila de alertas por gerência**. A frente A passa a ser
   **risco de ignição** (não susceptibilidade), com correção de
   detectabilidade no rótulo e **SHAP local dentro do alerta**.

## Princípio que emerged das correções de 21/10/2026

> **O sistema entrega material; a leitura e a ação são do gestor.**
>
> Quatro consequências concretas:
> 1. Alerta em zona de manejo **é emitido**  -  quem define o que pode ou não pode é o
>    plano da unidade, não o software (D-009).
> 2. **Não existe taxonomia global de zonas**  -  cada plano nomeia e define as suas, e
>    nada é padronizado (D-009).
> 3. **Nada é descartado em silêncio**  -  a incerteza é declarada no alerta (severidade,
>    confiança, `possivel_falso_positivo`), não escondida por supressão (D-010).
> 4. **Instrumento, não instrução**  -  o produto não orienta, lembra, explica ou
>    interpreta. Sem landing page, sem tutorial, sem "verifique antes de agir". O
>    destinatário é gestor de gerência regional e sabe o que fazer com o material
>    (D-011).


## Bloqueio

- **Nenhum bloqueio técnico.** #01 resolvido, #21 resolvido.
- **#31  -  MAP_KEY do FIRMS emitida para e-mail descartável**: funciona, mas tem de ser
  reemitida sob e-mail institucional (e movida para `secrets/`). Não bloqueia a F1.
- **Pendências institucionais (pós-MVP, não bloqueiam):**
  - ~~#22  -  registry de gerências do `maps`~~  **resolvido** em 21/10/2026
    (`maps` commits `72b0eee` e `618feae`, push).
  - #24  -  zoneamento para as 9 UCs restantes (pós-MVP).
  - #25  -  Zonas de Amortecimento para as UCs que não têm (pós-MVP).
  - #07  -  termos de uso/atribuição por fonte de focos.





## F1 (fundação local)  -   concluída em 21/10/2026

- `docker-compose.yml`: PostGIS 16-3.6 + Redis 7, volumes persistentes, healthcheck,
  porta exposta **só em loopback**. **Porta 5433** (a 5432 já tinha um Postgres local  - 
  armadilha #4 do BUILD.md).
- `backend/src/ngeo/`: `core` (settings), `db` (engine/sessão/ORM), `models` (pydantic),
  `api` (health), `services` (referência + seed), `adapters` e `workers` (F2 em diante).
- **Migração Alembic `20261021_0001`**: 13 tabelas do §5 (incl. `focos_grupos`,
  `fontes`, `parametros_dedup`  -  D-013/D-014). `upgrade head` **e** `downgrade base`
  verificados.
- **Seeds**: `scripts/seed_{gerencias,ucs,zonas,fontes,all}.py`  -  idempotentes, com
  verificação de integridade que **falha** (issue #21). Carga completa: **~28 s**.
- `GET /api/health`: status, versão do schema e contagens (ucs, gerências, zonas,
  zonas_sem_uc)  -  **sem senha** no payload.
- **48 testes** verdes (`pytest`), `ruff check`/`format` limpos, `docker compose config`
  válido.
- **Correções de premissa que a F1 trouxe:** o `DATABASE_URL` do `.env.example` usava
  `postgresql+postgis://`, que **não existe** no SQLAlchemy  -  agora é
  `postgresql+psycopg2://` + `CREATE EXTENSION postgis` na migração (issue #34).

## T2  -  em andamento (recorte 1 feito em 13/11/2026)

-  `adapters/base.py`  -  `FocoCanonico` + contrato `AdapterFocos` + `AdapterError`.
-  `adapters/firms.py`  -  FIRMS `VIIRS_NOAA20_NRT`: fetch, detecção de recusa,
  parse CSV, normalização (confiança, acq_time, brilho TI4/TI5, raio 375 m, `raw`).
  MODIS preparado no mesmo adapter.
-  `tests/test_firms_adapter.py`  -  6 testes sem rede (fixture gravada).
-  `core/config.py`  -  `firms_api_key` e `firms_bbox`.
-  MAP_KEY do FIRMS reemitida (institucional) e validada (1280 focos no Pará,
  10/11/2026). Guardada em `.env` e `secrets/firms_api_key.txt`.
- ⏳ Pendente na T2: coletar schema real de MODIS/GOES/INPE (#33), `inpe.py`,
  `goes_abi.py`, dedup cross-sensor (#32), clustering em `eventos_fogo`, worker Celery.

## Roadmap (atualizado 15/11/2026)

### T2  -  Ingestão multi-fonte (F2)  -  concluído (15/11/2026)
- [x] `adapters/base.py`  -  `FocoCanonico` + contrato + `AdapterError`
- [x] `adapters/firms.py`  -  FIRMS `VIIRS_NOAA20_NRT` + `MODIS_NRT` (fetch, parse, normalização)
- [x] `adapters/inpe.py`  -  Programa Queimadas / BDQueimadas (sem chave)
- [x] `adapters/goes_abi.py`  -  projeção geostacionária (`geos` -> WGS84) e filtro `PARA_BBOX` validados (`tests/test_goes_abi.py`)
- [x] Dedup cross-sensor por grupo (`services/dedup.py`) calibrado empiricamente em 6 h via `scripts/calibrate_dedup.py` (#32)
- [x] Clustering por união transitiva (`agrupar_focos`)
- [x] Orquestração compartilhada (`services/pipeline.py`) + Worker Celery (`workers/celery_app.py`, `workers/tasks.py`) com schedule Beat 5 min e falha isolada por adapter (`tests/test_worker_tasks.py`)

### T3  -  Motor de regras + alertas (F3)  -  concluído (15/11/2026)
- [x] `services/rules.py` config-driven (`RegraConfig`, `carregar_regra_config`, `deve_disparar_risco_alto`, `FOCO_EM_UC`, `FOCO_PROXIMO_UC`)
- [x] Qualificação da confiança (severidade graduada + `possivel_falso_positivo`)
- [x] Endpoints `/api/alertas`, `/api/focos`, `/api/ucs`, `/api/frescor`, `/api/stats`
- [x] Alertas imutáveis (sem workflow de atendimento)

### T4  -  Entrega multi-canal (F4)  -  código pronto; credenciais externas pós-MVP
- [x] Registry de canais (`criar_registro_padrao`) + `EmailCanal` + `WebhookCanal` + `TelegramCanal` + `WhatsAppCanal` (Meta Cloud API)
- [x] Log em `entregas` (append-only) via `entregar_alerta` e integração em `services/pipeline.py`
- [x] Template só com fatos (coordenada decimal + UTM)  -  `renderizar_alerta` + testes de contrato
- [ ] Credenciais/número real de WhatsApp/Telegram para disparo em produção (adiado para pós-MVP)

### T5  -  Frontend MapLibre (F5)  -  concluído (15/11/2026)
- [x] Vite + MapLibre GL JS, `tokens.css` local (claro/escuro, sem verde-amarelo-vermelho) e `brand-mark.svg`
- [x] Basemaps Esri (Dark/Light Gray, Satélite, Relevo) + OSM sem chave de API, proxy `/api` no Vite
- [x] Fila de alertas por gerência + filtros (gerência, severidade, localização, fonte, ordenação) + contadores por severidade
- [x] Camadas MapLibre nativas: heatmap Inferno, `focos-circle` escalado por `raio_pixel_m` + zoom, `alertas-circle` + anel `possivel_falso_positivo` + destaque selecionado, UCs/zonas
- [x] Painel UC/Foco/Alerta: Decimal + UTM SIRGAS 2000, minigráfico 7d, entregas registradas, exportação Ficha (.txt) e GeoJSON; responsivo (gavetas mobile + popover de camadas)
- [x] Scrubber temporal + play/pause sincronizados com o mapa + barra de frescor por fonte (`/api/frescor`)
- [x] Documentação técnico-científica em `frontend/docs.html` com 5 figuras SVG
- [x] `scripts/run_pipeline.py`: execução pontual validada com coleta real (`FIRMS VIIRS` + `FIRMS MODIS` + `INPE Queimadas` → 6.016 leituras → 2.319 grupos → 176 eventos / 176 alertas)

### Frentes analíticas e avançadas (F6 a F8)
- [x] Frente A  -  `ml-fire-alert`: risco de ignição (ML + SHAP) integrado via `backend/artifacts/frente_a_model_card.json`, `services/frente_a.py`, `/api/risco/modelo` e `/api/risco/ucs/{uc_id}`
- [x] Frente B  -  nowcast de propagação (F7): modelo elíptico Huygens/Alexander/Van Wagner dirigido por vento (`services/nowcast.py`), endpoints `/api/propagacao/simular` e `/api/alertas/{id}/propagacao`, camadas MapLibre de projeção 6–24 h e painel lateral HUD integrado
- [x] Confirmação dNBR (F8): cálculo de NBR e dNBR sob demanda com Sentinel-2 (B8/B12, 20 m) via GEE + fallback analítico (`services/dnbr.py`), quebra de severidade USGS/Key & Benson 2006, endpoints `/api/dnbr/avaliar`, `/api/alertas/{id}/dnbr` e `/api/alertas/{id}/dnbr/relatorio`, camada de cicatriz no MapLibre (`dnbr-fill`, `dnbr-line`), box no painel lateral e botão de download "Laudo dNBR" (.txt)

### T6  -  Auto-cadastro de destinatários (17/11/2026)  -  concluído
- [x] ORM `InscricaoAlerta` (`inscricoes_alertas`) + índice GIN em `ucs_ids`; migração `20261117_0002` (`down_revision = 20261021_0001`)
- [x] `services/inscricoes.py`: normalização de contato, elegibilidade (UC, gerência, severidade) e seleção do alerta para simulação
- [x] `POST/GET /api/inscricoes` e `POST /api/inscricoes/simular-whatsapp` (link `wa.me` com o corpo de `renderizar_alerta`)
- [x] `entregar_alerta` consulta inscritos elegíveis e loga em `entregas` (idempotente por alerta/canal/destinatário)
- [x] Modal "Receber Alertas de Fogo" no dashboard (29 UCs por gerência, "marcar todas da Regional", severidade mínima, card de sucesso + teste WhatsApp)
- [x] `tests/test_inscricoes.py` (criação, validação, UC inexistente, simulação sem termos proibidos, entrega ao inscrito)  -  sem depender de Postgres
- [x] `npm run lint` (sintaxe de `src/main.js`) documentado em `BUILD.md`
- [ ] Credenciais reais da Meta para entrega automatizada de WhatsApp (continua #13, pós-MVP)

### T7  -  Usabilidade e navegação do HUD (17/11/2026)  -  concluído
- [x] Busca rápida de UC (`/api/ucs`) com sugestões, atalho `/` e `fitBounds` a partir da geometria de `/api/ucs/geojson`; painel direito reutiliza `mostrarDetalheUc`
- [x] Navegação da fila com `ArrowDown`/`ArrowUp`: seleciona alerta, centraliza no mapa (`zoom >= 11`) e rola o item para a área visível; ignora campos de texto e modal aberto
- [x] Coordenadas do cursor no rodapé (decimal 5 casas + UTM SIRGAS 2000), com reset em `mouseout`
- [x] Botões `copiar` (alerta e foco individual) com `navigator.clipboard` e fallback, feedback `copiado!` por 1,5 s
- [x] Recência: alertas com até 3 h recebem `.alerta-recente` e badge textual `recente`
- [x] Timeline de focos: 168 h em 28 buckets de 6 h (área + linha em SVG), marcador do scrubber e clique para ajustar a janela; respeita fonte e gerência (interseção espacial com as UCs da regional)
- [x] Rodapé reorganizado em flex (sem alturas fixas) e responsivo sem sobreposição; zero emojis
- [x] Verificação: `node --check frontend/src/main.js` e `npm run build` OK; `ruff check`/`ruff format --check` OK; frontend validado em Chrome headless com API simulada (busca, Enter, setas, timeline e cópia)

### T8  -  Destaque e risco preventivo de UC, simbologia no mapa e timeline adaptativa (18/11/2026)  -  concluído
- [x] Camada `ucs-selecionada` (linha de acento, filtro por `id`) criada no `map.on("load")`; `mostrarDetalheUc`
      destaca a UC e limpa a seleção de alerta (e o inverso em `mostrarDetalheAlerta`)
- [x] Painel de UC sem focos: banner `.uc-status-preservada` com a janela ativa e box
      `#uc-risco-shap-box` alimentado por `GET /api/risco/ucs/{id}` (faixa + `top_drivers` SHAP local;
      fallback "perfil preventivo não modelado para esta unidade")
- [x] `alertas-simbolo` (camada `symbol`): `◆` crítica, `▲` alta, `◈` média, `◇` baixa, com halo escuro;
      `alertas-circle` fica como halo de incerteza. Legenda do rodapé explicita o anel
- [x] `mapStyle.glyphs` → OpenFreeMap `Noto Sans Regular` (sem chave, CORS `*`); range U+2500–U+25FF
      verificado com os quatro símbolos (ver #43)
- [x] Timeline: janela ativa (`rect` de fundo fora/acento dentro), curva cheia atenuada como contexto e
      recorte ativo em acento via `clipPath`; rótulo `{nh}h ativas · {n} focos`; respeita fonte e gerência
- [x] Verificação: `node --check frontend/src/main.js` e `npm run build` OK; zero emojis
- [x] `faixa_atual` e `score` calculados e expostos em `/api/risco/ucs/{id}` — painel exibe a badge com símbolo e cor (#42)

### T9  -  Zoom territorial por gerência e sincronização de busca (18/11/2026)  -  concluído
- [x] Sincronização bidirecional entre `#f-gerencia` e `#busca-uc`: selecionar gerência restringe sugestões de UC e atualiza o placeholder; selecionar UC via busca sincroniza o select da gerência correspondente e aplica filtros
- [x] Zoom territorial (`zoomParaGerencia`): ao selecionar qualquer gerência regional (GRA, GRB, GRCN-I/II/III, GRM, GRNE, GRTUC, GRX), o mapa enquadra todas as UCs daquela regional via `map.fitBounds`; ao voltar para "todas gerências", enquadra todo o Estado do Pará
- [x] Correção de `bboxGeometria`: algoritmo recursivo universal para `Polygon` e `MultiPolygon`, garantindo cálculo de bounding box preciso para 29/29 UCs (resolvendo o bug de anéis unitários)
- [x] Sincronização de promessas: `zoomParaGerencia` aguarda `Promise.all([ucsGeoPromise, ucsListaPromise])`
- [x] Verificação: `node --check frontend/src/main.js` OK, `npm run lint` OK, `npm run build` OK, `ruff check/format` OK, zero emojis

### T10  -  Refinamento Metodológico, Interpretabilidade SHAP e Nomes Sociais (19/11/2026)  -  concluído
- [x] Ajuste visual da Figura 6 em `frontend/docs.html`: layout reestruturado para viewBox 980x405 eliminando corte de texto à direita e sobreposição física na barra azul negativa (coluna de textos ancorada à direita em x=240, linha zero em x=360, respiro livre de 52px para o SHAP negativo)
- [x] Fontes oficiais e auditáveis discriminadas explicitamente no gráfico e na tabela da Seção 7: CHIRPS (precipitação), SEMAS/IDEFLOR (concessões), MODIS LST (temperatura), DGMUC (bordas de UCs), MapBiomas (cobertura florestal e vegetação aberta) e ERA5-Land (secura do ar/VPD)
- [x] Correção conceitual de "pasto em pousio": substituído com rigor por "Proximidade de Concessões Florestais" (`dist_concessao_m`), explicitando que o sistema não realiza classificação espectral ad-hoc de solo
- [x] Nomes Sociais ("Family Friendly") sincronizados na documentação pública (`docs.html`), no gráfico SHAP e no HUD do dashboard (`frontend/src/main.js` via `NOMES_SOCIAIS_FEATURES`)
- [x] Dicionário Técnico Completo de Variáveis & Nomes Sociais estruturado no repositório em `docs/INTERPRETABILIDADE.md`, correlacionando código computacional, nomes operacionais, fontes orbitais e dinâmica biofísica no Pará
- [x] Elaborado plano executivo para evolução do modelo preditivo em `docs/PLANO_FRENTE_A_V2.md` (substituição de variáveis indiretas por DETER, estradas/ramais, pastagens reais do MapBiomas e histórico de cicatrizes)
- [x] Verificação completa: `node --check frontend/src/main.js` OK, `npm run build` OK, `pytest -q` 108/108 testes OK, `ruff check .` OK

### T11 - Frente A v2: DETER, pastagem, estradas e histórico de fogo (20/11/2026) - concluído
- [x] Extratores novos no `ml-fire-alert`: DETER-Amz (WFS TerraBrasilis, 60 d), pastagem MapBiomas classe 15, malha OSM/Geofabrik e MapBiomas Fogo (`tempo_desde_fogo_anos`)
- [x] Distâncias vetoriais por máscara a 250 m + EDT (DETER, pastagem, estradas), com saturação em 50 km e `NaN` para fonte ausente
- [x] Spatial Block CV por UC com **embargo de 5 km** e ranking pelo score bruto (probabilidade isotônica empata em degraus)
- [x] Painel v2: 1.154.428 células, 1.962 positivos, 4 datas (estação seca de 2026); grade de 288.607 células
- [x] Métricas: AUC-PR 0,0272 (média por fold) contra prevalência 0,0017; Recall@10% 0,7378 vs baseline climático 0,4860; definição do card v1 = 0,4325 (v1: 0,3039)
- [x] `backend/artifacts/frente_a_model_card.json` v2 com schema da Seção 4 + camada de compatibilidade (29/29 UCs com drivers SHAP locais)
- [x] Nomes sociais das novas features no HUD (`dist_deter_60d_m`, `dist_pastagem_m`, `dist_estradas_m`, `tempo_desde_fogo_anos`)
- [x] Verificação: `pytest -q` OK, `ruff check/format` OK, `npm run lint` e `npm run build` OK

### T12 - Dependabot do frontend (20/11/2026) - concluído
- [x] Vite 5.4.21 → 7.3.8 (`devDependencies`), `package-lock.json` regenerado; resolve os 8 alertas de escopo `development` (#51)
- [x] MapLibre GL JS 4.7.1 → 6.19.0 (runtime): alerta crítico GHSA-jrc7-96c5-q579 / CVE-2026-85061 resolvido; import passou a namespace (`import * as maplibregl`) e o worker ESM é registrado via `setWorkerUrl(...?worker&url)`
- [x] Regressão em Chrome headless sobre o build estático com API simulada: basemaps (tema e satélite), heatmap, `focos-circle`, `alertas-simbolo` com ◆ ▲ ◈ ◇, destaque de UC, painel com minigráfico/SHAP/dNBR, timeline e clique no scrubber
- [x] `.github/dependabot.yml`: npm do frontend semanal, minor/patch agrupados, majors em PRs separados
- [x] 9 alertas dispensados via API com reason `fix_started` (scan do Dependabot ainda mostrava o lockfile antigo; o dependency graph já reportava as versões novas). Motivo e commit `a853254` registrados no `dismissed_comment`
- [x] `npm run lint` e `npm run build` OK; `pytest -q` e `ruff check/format` OK

### T13 - Frente A v2: Holdout Temporal e Contraste Climático (20/11/2026) - concluído
- [x] Avaliação de holdout temporal formal implementada em `ml_fire.train_v2.avaliar_holdout_temporal`: treino nas janelas `2026-05-31` a `2026-07-31` (865.821 células, 672 positivos) e teste cego no auge da estiagem `2026-08-31` (288.607 células, 1.290 positivos)
- [x] Modelo v2 atinge **Recall@10% = 0,7310** (73,1% dos incêndios de agosto identificados nos 10% de maior risco predito) e **AUC-PR = 0,0322** (7,2x a taxa base)
- [x] Contraste contra o baseline puramente climático demonstra colapso do clima isolado no auge da estiagem (**Recall@10% = 0,0008** e **AUC-PR = 0,0036**), comprovando a tese de que perigo meteorológico puro não localiza ignições na Amazônia
- [x] `artifacts/frente_a_model_card.json` atualizado com o bloco `holdout_temporal` tanto no schema canônico quanto na camada de compatibilidade, sincronizado para `backend/artifacts/frente_a_model_card.json`
- [x] Verificação completa: 25 testes no `ml-fire-alert` OK; 108 testes no `sistema_alerta_incendio` OK, ruff OK, lint OK e Vite build OK (#49)

### T14 - Frente B: Nowcast de Propagação e Alerta de Avanço (20/11/2026) - concluído
- [x] Motor matemático determinístico de propagação em `services/nowcast.py` atualizado com suporte completo a UCs `Polygon` e `MultiPolygon` em SIRGAS 2000 (EPSG:5880) e estimativa de parâmetros operacionais de vento da Amazônia oriental
- [x] Integração no pipeline de ingestão (`services/pipeline.py`): grupos de focos externos em raio de até 30 km são avaliados contra as UCs via nowcast; focos com vento em direção à unidade geram alerta de `tipo="PROPAGACAO"` com severidade graduada (≤6h crítica, ≤12h alta, ≤24h média) e `tempo_impacto_horas` factual registrado
- [x] Ficha Técnica e entrega multi-canal (`services/delivery.py`) incluem linha factual de alcance: `Alcance .... impacto estimado em ~N h` (D-009, D-011)
- [x] Endpoint `GET /api/propagacao/ativas` implementado em `api/dados.py` para listar as plumas ativas das últimas 24–48h
- [x] Frontend MapLibre GL JS: badge visual `.badge-propagacao` ("avanço previsto") na fila de alertas e renderização das camadas de pluma (`propagacao-fill` e `propagacao-line`) sincronizadas no detalhe do alerta
- [x] Verificação completa: 110 testes unitários e de integração OK, ruff limpo, lint e Vite build OK (#52)

### T15 - Frente A v2: Integração da Base Fundiária SICAR/CAR (20/11/2026) - concluído
- [x] Extração e processamento da base fundiária do CAR do Pará (`sicar_imoveis_pa.geojson`, 390.811 imóveis rurais) a partir de `ver-o-car-api`
- [x] Filtragem e projeção para EPSG:5880 sobre a área de influência das 29 UCs estaduais (375.526 imóveis selecionados)
- [x] Geração de máscaras matriciais: `car_250m.tif` (250 m) e cálculo da fração contínua 1000 m via agregação 4x4 em `frac_car_1000m.tif`
- [x] Amostragem e inclusão da feature `frac_sobreposicao_car` em `base_grid_v2.parquet` e `panel_v2.parquet` (134.086 células com sobreposição cadastral)
- [x] `ml_fire.catalog`: feature promovida de `ausente_declarada` para `feature` ativa com proveniência documentada
- [x] Retreinamento do modelo v2 e validação: Spatial Block CV (5 folds, embargo 5 km) com Recall@10% = 75,8% (baseline climático: 48,6%) e AUC-PR = 0,0260 (15,3x prevalência); Holdout Temporal agosto/2026 com Recall@10% = 71,6% e AUC-PR = 0,0329 (vs 0,08% do clima isolado)
- [x] `frontend/src/main.js`: rótulo social `"Sobreposição com Imóveis Rurais (CAR)"` adicionado aos drivers SHAP
- [x] Verificação completa: 25 testes no `ml-fire-alert` OK; 110 testes no `sistema_alerta_incendio` OK, ruff limpo, lint e Vite build OK (#50)

### T16 - Fundação de identidade visual: fontes, tokens únicos, HUD e nota (20/11/2026) - concluído
- [x] Auditoria de design em `docs/AUDITORIA_DESIGN.md` (brand-audit) e sistema em `docs/DESIGN.md`
- [x] Fontes reais self-hosted: Rawline 400/400i/600/700/800 e JetBrains Mono 400/700 em `frontend/public/fonts/` (OFL)
- [x] `frontend/src/tokens.css` como fonte única: papéis de cor (marca/ação/superfície/severidade/gráfico), escala 12-26 px, espaço, raio, sombra e foco
- [x] Nota migrada de `public/docs.html` para o build Vite (`frontend/docs.html` + `src/docs.css`), sem `:root` duplicado; corpo 16 px, medida 45 rem, sem `justify`; texto em 45 rem; tabelas, cards e figuras na coluna inteira
- [x] HUD: piso de 12 px, lockup institucional (NGEO · IDEFLOR-Bio), filete verde de marca, chrome agrupado e ação primária única
- [x] Estados de fila (carregando/vazio/indisponível com hora + retry), estado ocioso do painel e status com semântica de cor
- [x] Mapa: enquadramento inicial no Pará, contorno IBGE empacotado (fallback offline) com rótulo e legenda recolhível
- [x] Acessibilidade: `:focus-visible` global, `aria-live`, skip link, `prefers-reduced-motion`, TOC móvel
- [x] Nota pronta para impressão A4 clara, com metadados, "como citar" e quebra por seção
- [x] Figuras SVG religadas aos tokens (`--bg-elev`, `--borda-fina`, `--c1..--c5`, `--shap-pos/neg`), corrigindo caixas pretas e séries invisíveis no tema claro/escuro
- [x] Verificação: `npm run lint` e `npm run build` OK; captura visual em 1600/1100/390 px, temas claro/escuro e impressão
- [x] Substituir os `<select>` por controles com contagem  -  concluído na T19; regressão visual automatizada  -  concluída na T20. Teste com gestor regional segue pendente.

### T17 - Símbolo simplificado, ícones SVG e glossário do HUD (22/11/2026) - concluído
- [x] `frontend/public/brand-simbolo.svg`: símbolo de 1 caminho (lente + trevo) para 16-24 px; detalhado (`brand-mark.svg`, 5 caminhos) só a partir de 32 px
- [x] Favicon e logo responsivo com `<picture>` (≤ 720 px usa o simplificado) no HUD e na nota
- [x] `frontend/src/icones.js`: conjunto único (traço 1,5, 24×24, 14/16/20 px) + `hidratarIcones()` para HTML estático
- [x] Removidos os glifos soltos `‹ › ↺ ▾ ▶ ×` do chrome; play/pause, chevrons, atualizar, copiar, fechar e tema usam SVG; símbolos de severidade seguem como dado
- [x] `frontend/src/glossario.js`: foco / evento / alerta / sinal isolado / incerteza / severidade / confiança / abrangência, com `ROTULOS` compostos consumidos pelo HUD
- [x] Drift corrigido: "baixa confirmação" → "sinal isolado", "Unidade / Evento" → "UC / evento", filtro "localização" → "abrangência", placeholder "sem dados" → estado desenhado
- [x] Header móvel: rótulo `nota` e 11 px saem do CSS para o HTML em 12 px; camadas vira ícone com `aria-label`; primário volta a caber em 390 px
- [x] `tests/test_glossario_hud.py` (11 testes) + `npm run lint` valida `main.js`, `icones.js` e `glossario.js`
- [x] Verificação: `pytest` 121/121, `ruff` limpo, `npm run build` OK; captura headless 1600 px, 390 px (iframe) e nota

### T18 - Figuras legíveis e gráficos 5/6 em HTML (22/11/2026) - concluído
- [x] Figura 5 convertida de SVG para HTML/CSS: duas barras empilhadas em flex, rótulos e
      legendas reais em 13-14 px, responsivas e imprimíveis; as 3 notas viraram
      `<ul class="fig-notas">`. Preservados 29, 69%/31%, 252, 96,4%/3,6%, 243 e 9.
- [x] Figura 6 (TreeSHAP) em HTML/CSS: cabeçalho, rótulos, fontes e badges em HTML; SVG sem
      `viewBox` só com eixo, barras e valores em 13 px estáveis; as 6 explicações longas viraram
      lista HTML com marcador na cor do fator (`--shap-pos/neg`).
- [x] Figuras 1-3 mantidas em SVG com texto autoral de 17 px (títulos 18 px), rótulos
      reposicionados, Figura 1 com caixas mais largas, Figura 2 com pontos/eixos reajustados e
      Figura 3 com caixa ampliada. Nenhum texto cortado ou sobreposto no viewBox.
- [x] Mobile: figuras 5/6 reflowam em HTML sem rolagem horizontal; figuras 1-3 ganharam
      `.fig-rolagem` (`overflow-x: auto`, `min-width: 780px`) para manter o texto ≥ 12 px.
- [x] Impressão A4: figura inteira (`break-inside: avoid`), rolagem removida e
      `print-color-adjust: exact`; medido 9,0 pt nos captions e 9,26 pt no corpo dos SVGs.
- [x] `tests/test_figuras_docs.py` (10 testes) + `docs/AUDITORIA_DESIGN.md` e `docs/DESIGN.md`
      atualizados com a regra de figura, tipografia mínima e impressão.
- [x] Verificação: `npm run lint` e `npm run build` OK; `pytest` 131/131; `ruff check` e
      `ruff format --check` limpos; captura headless em 1600/1160/390 px (claro/escuro) e PDF A4.

### T19 - Filtros do HUD como controles de estado, com contagem (22/11/2026) - concluído
- [x] `frontend/src/filtros.js`: lógica pura de `filtrarAlertas`, `filtrarFocos`, `contarFacetas`,
      `contarResumo`, aliases de fonte e constantes de opções. Sem DOM, sem dependência nova.
- [x] Contagem facetada: cada dimensão é contada com todos os outros filtros + janela de horas,
      sem aplicar a própria dimensão; `todas` = total do recorte sem aquela dimensão. Multi-fonte
      conta em cada fonte; `GOES_ABI` e `NOAA_ABI_FDC` são a mesma fonte.
- [x] Painel esquerdo: gerência em listbox/popover com contagem e opção `todas`; chips
      single-select (`role="radiogroup"`, `aria-checked`) para severidade, abrangência, fonte e
      ordem. Zero `<select>` dentro de `.filtros`; restam `basemap`, `cad-canal`, `cad-severidade`.
- [x] `N alertas · M focos no recorte` substitui a linha que duplicava a contagem de severidade
      (`M` = soma de `n_focos` dos alertas filtrados).
- [x] Carregando/offline: grupos desabilitados e contagens em `—`; `0` só aparece como resultado
      real. Testado bloqueando `/api/alertas`.
- [x] Teclado: `Tab` entra pela opção ativa, setas mudam a opção, `Home`/`End` vão aos extremos,
      `Enter`/`Espaço` confirmam; listbox com `Esc` e devolução de foco. Alvos de 44 px no mobile.
- [x] Header em 981-1560 px recolhe camadas e trunca o status para eliminar overflow em 1100 px.
- [x] `frontend/tests/filtros.test.mjs` (14 testes `node:test`) e `tests/test_filtros_hud.py`
      (7 testes de contrato); `npm test` no `package.json` e no `BUILD.md`.
- [x] `docs/DESIGN.md` §8 (filtros e contagem facetada), `docs/AUDITORIA_DESIGN.md` (T19) e
      `ISSUES.md` #53 atualizados.
- [ ] Restante da #53: teste de usabilidade com gestor regional (a automação Playwright foi feita na T20).
- [x] Verificação: `npm run lint`, `node --test tests` (14/14), `npm run build`, `pytest` 137/137 e
      `ruff check/format`; captura headless em 1600/1100/390 px nos temas claro/escuro, com
      fixture local (API/DB offline nesta sessão).

### T20 - Regressão funcional e visual com Playwright (23/11/2026) - concluído
- [x] `@playwright/test` 1.65.1 + `frontend/playwright.config.js`: Chromium, `pt-BR`,
      `America/Belem`, `reducedMotion: reduce`, `webServer` em `127.0.0.1:5174` com
      `reuseExistingServer`; `vite.config.js` fixa `server.host = "127.0.0.1"`.
- [x] Fixtures determinísticas em `frontend/tests/e2e/fixtures/*.json` para health, frescor,
      fontes, alertas, focos, UCs, UCs/GeoJSON, estado, municípios, zonas e risco por UC.
      `/api/**` sem fixture aborta e reprova; tiles externos (ArcGIS/OSM/OpenFreeMap) bloqueados.
- [x] Relógio fixo com `page.clock.setFixedTime(2026-11-20T15:00:00Z)`; timeline, status,
      recência e selo `recente` determinísticos.
- [x] HUD: contagem total e `N alertas · M focos`; filtros de severidade, abrangência, fonte,
      ordem e gerência (listbox); scrubber; `zerar`; vazio real e offline (`—`, `disabled`,
      retry); teclado de chips/listbox; tema em `localStorage` e troca de base do mapa.
- [x] Nota: índice sticky e link ativo, TOC móvel, figuras 5/6 em HTML com valores obrigatórios,
      figuras 1-3 com `aria-label` e impressão (chrome oculto, conteúdo visível,
      `break-inside: avoid`), sem comparação pixel a pixel de PDF.
- [x] 8 baselines em `frontend/tests/e2e/__screenshots__/` (1600×900 escuro/claro e 390×844
      escuro), `maxDiffPixelRatio` 0,01, `#map` mascarado no desktop e escondido por CSS no
      mobile; relatórios no `.gitignore`.
- [x] Correção de estado: `#contagem-alertas` mostra `—` quando `/api/alertas` falha.
- [x] `BUILD.md` (instalar Chromium e atualizar baselines com revisão) e `AGENTS.md`
      (e2e obrigatório em tarefa de UI).
- [x] Verificação: `npm run lint`, `npm test`, `npm run test:e2e` (duas execuções
      consecutivas, 60 passed / 9 skipped), `npm run build`, `pytest` e `ruff`.

### T21 - Deploy em servidor Linux: guia e preflight de caminhos (23/11/2026) - concluído
- [x] `DEPLOY.md`: desenho (Docker só para PostGIS/Redis; API em systemd; nginx para o `dist/`),
      pré-requisitos, layout `/srv/ngeo`, cópia dos 4 GeoJSON, `.env`, migrations, seed, pipeline,
      firewall, atualização após pull, backup, troubleshooting e checklist de demo.
- [x] `scripts/preparar_servidor.py`: valida `REFERENCIA_*` absolutos, model card, formato/porta da
      `DATABASE_URL`, permissão do `.env` e chaves obrigatórias novas; `--fix` faz backup e corrige
      caminhos/porta; `--check --require-db` valida o PostGIS e a versão do Alembic.
      Senha nunca é impressa.
- [x] Diagnóstico do `.env` atual: `REFERENCIA_UCS` ausente e `DATABASE_URL:5432` divergindo de
      `POSTGRES_PORT=5433`  -  o script já detecta os dois.
- [x] Descoberta: o banco de trabalho é o **PostgreSQL 18 nativo na 5432** (9/29/252, 11.998 focos,
      272 eventos, 279 alertas, alembic `20261117_0002`); o compose em 5433 é outro banco, parado.
      `DEPLOY.md` §7.1/§7.2 documenta a migração por dump e o override
      `deploy/docker-compose.server.yml` (PostGIS 18-3.6, mesma major).
- [x] `Settings.database_target` passou a ler host/porta/banco da `DATABASE_URL` (com fallback para
      `POSTGRES_PORT`/`POSTGRES_DB`), para o health não mentir quando os dois divergem;
      `tests/test_config.py` cobre URL válida e inválida.
- [x] `.env.linux` (gitignored) gerado a partir do `.env` atual, com caminhos Linux,
      `DATABASE_URL:5433`, `DEBUG=false` e `REFERENCIA_UCS` explícito; lista de cópia
      via `scp` em `DEPLOY.md` §5.1.
- [x] `README.md`, `BUILD.md` e `.env.example` apontam para o deploy e para caminhos absolutos Linux.
- [ ] Pendente (na máquina): copiar assets, ajustar `.env`, migrar o dump 5432 → 5433, rodar pipeline
      e demo.

**Onde paramos (23/11/2026):** sistema **no ar** no servidor `172.16.0.58` (T22), com dados
reais coletados. Ver `DEPLOY.md` §17 para o mapa do que está instalado.

- Painel na LAN: `http://172.16.0.58/` · nota em `/docs.html` · API em `127.0.0.1:8020`.
- Link fixo externo: `https://router-apps.samuelsantosambiental.workers.dev/alerta-fogo`
  (portal em `/portal/alerta-fogo`), via `ngeo-tunnel.service`. `ngeo` é o **núcleo de
  geotecnologias**, não o nome do app  -  por isso a rota pública não é `/ngeo`.
- No boot sobem sozinhos: `nginx`, `ngeo-api`, `ngeo-tunnel`, `ngeo-pipeline.timer` e os
  containers `ngeo-postgis`/`ngeo-redis` (`restart: unless-stopped`). Todos com
  `Restart=always` + `StartLimitIntervalSec=0`; queda de processo já foi testada (`SIGKILL`
  em uvicorn e cloudflared → PID novo, health 200 e URL nova sincronizada no KV).
- Banco restaurado do dump do PG18 de trabalho (9 gerências, 29 UCs, 252 zonas, 11.998
  focos, 279 alertas, alembic `20261117_0002`) e depois atualizado pelo pipeline real:
  31.493 focos / 1.027 eventos / 1.034 alertas.
- Ordem para retomar (1 sessão = 1 tarefa):
  1. **#28 autenticação do dashboard** (obrigatória antes de manter o túnel público ligado);
  2. #55 dedup O(n²) no lote novo (a 1ª carga do dia leva ~60 min; as seguintes, ~50 s);
  3. #53 teste de usabilidade com gestor regional (única pendência aberta da #53).

### T22 - Deploy executado no servidor Linux 172.16.0.58 (23/11/2026) - concluído
- [x] Acesso: chave `id_ed25519_samuel` autorizada para `ideflorngeo`; alias `ngeo-srv` no
      `~/.ssh/config` do Windows (o servidor só aceitava senha).
- [x] Host reaproveitado sem tocar nos apps existentes (LT500 `:5000`, Ver-o-CAR `:8000`/`:8080`,
      SINFAM `:8001`, admin `:9090`). Instalados **nginx** (`:80`) e **Node 22** (nenhum existia);
      Python 3.12.3 e Docker 29.10/compose v5.8 já presentes.
- [x] **Correção de porta:** a API não pode usar `127.0.0.1:8000` (Ver-o-CAR). Foi para **8020**
      em loopback; o `DEPLOY.md` §9 e os units foram ajustados.
- [x] **Correção do PostGIS 18:** `postgis/postgis:18-3.6` aborta com o volume do compose base
      (`/var/lib/postgresql/data`); o override passou a usar `volumes: !override` em
      `/var/lib/postgresql`. Sem isso o container entrava em `Restarting (1)`.
- [x] Layout `/srv/ngeo/{app,assets,backups,secrets}` com usuário de serviço `ngeo`; 4 GeoJSON
      copiados; `.env` gerado com senha aleatória do Postgres (não exibida) e `chmod 600`;
      `secrets/gee_credentials.json` e `secrets/firms_api_key.txt` instalados.
- [x] Banco: containers `ngeo-postgis` (18-3.6, `127.0.0.1:5433`) e `ngeo-redis`
      (`127.0.0.1:6379`), healthy; dump do PG18 local restaurado com as mesmas contagens
      (9/29/252/11.998/279, alembic `20261117_0002`); `preparar_servidor.py --check --require-db` OK.
- [x] Units **versionados** em `deploy/`: `ngeo-api.service` (8020, `Restart=always`,
      `ExecStartPre=-...--check`), `ngeo-tunnel.service` + `ngeo-tunnel.sh`,
      `ngeo-pipeline.service`/`.timer` (de hora em hora, `Persistent=true`), `nginx-ngeo.conf`.
- [x] `npm ci && npm run build` no servidor (Node 22); nginx servindo `dist/` na `:80` com
      `/api/` → 8020; `ufw allow 80/tcp`.
- [x] Túnel com link fixo: chave **`alerta-fogo`** no KV do `router-apps` (sincronizada pelo
      `atualizar_kv.sh` do repo vizinho), `/alerta-fogo` e `/portal/alerta-fogo` respondendo 200;
      a chave provisória `ngeo` foi removida do KV (`DELETE` na API do Cloudflare).
- [x] Pipeline real rodado duas vezes: 1ª carga 31.493 focos / 1.027 eventos / 1.034 alertas;
      2ª rodada em **50 s** com apenas 5 leituras novas e **0 alertas duplicados** (idempotência
      do `_filtrar_novos` confirmada).
- [x] Resiliência testada sem reboot: `SIGKILL` no uvicorn → PID novo e `health 200`;
      `SIGKILL` no cloudflared → túnel novo e KV re-sincronizado.
- [x] **Repo privado com deploy keys bloqueadas pela organização** (`HTTP 422 Deploy keys are
      disabled`): a atualização do servidor passou a ser por `git bundle` (`DEPLOY.md` §12.1).
- [x] **Reboot completo de prova** (23/11/2026): após `systemctl reboot`, com 1 min de uptime
      os 4 units estavam `active`, os containers healthy, `/api/health` `ok` com 31.493 focos,
      nginx `200`, túnel com URL nova sincronizada e os três apps vizinhos de volta.
- [ ] #28 autenticação antes de deixar o túnel público ligado de forma permanente.

### T23 - Nota: simbologia e papel das fontes (23/11/2026) - concluído
- [x] **§3.1 Papel de cada fonte no sistema** (nova): FIRMS VIIRS como detecção primária,
      FIRMS MODIS como confirmação de persistência, GOES-16 ABI como recência e INPE
      Queimadas como salvaguarda independente — com a pergunta que cada uma responde, o que
      entra no alerta e a ressalva de **independência parcial** do INPE (D-012). Fecha com
      `GET /api/fontes` (resolução/latência declaradas) e `GET /api/frescor`.
- [x] **§6 reescrita** como "Simbologia: foco, evento e alerta": 6.1 distingue leitura/foco,
      grupo, evento, alerta, entrega e sinal isolado (com a tabela do banco e o que cada nível
      **não** é); 6.2 tabela de símbolos do mapa e da fila (◆ ▲ ◈ ◇, anel de sinal isolado,
      círculo de incerteza, heatmap de FRP, UC/zona, etiquetas `recente` e `avanço previsto`);
      6.3 mantém a leitura do painel e as coordenadas de campo.
- [x] **Figura 4** (nova, 880×320, texto 17 px): cadeia leitura → grupo → evento → alerta, com
      o critério de 6 h/raio do pixel e o elo preservado entre níveis.
- [x] Índice lateral e TOC móvel renomeados (§3 e §6); data da nota em 23/11/2026.
- [x] **Correção de mobile**: tabelas de 4 colunas eram cortadas em 390 px sem rolagem. Em
      `max-width: 720px` a tabela passa a `display: block; overflow-x: auto` e, na impressão,
      volta a `display: table`.
- [x] `tests/test_simbologia_fontes_docs.py` (8 testes): níveis, subseções, glifos iguais à
      legenda do HUD (`index.html`), papéis das fontes, limiares de severidade iguais a
      `services/rules.py` e a regra de tabela mobile/impressão.
- [x] e2e: `nota.spec.js` com 2 testes novos e figuras `1-4`; baseline
      `desktop-escuro/nota-figura-4.png` criada e revisada, `nota-topo` regravada pela data.
- [x] Verificação: `pytest` 147/147, `ruff check/format`, `npm run lint`, `npm test` (14/14),
      `npm run build` e `npm run test:e2e` (66 passed / 9 skipped).

### T24 - Dicionário canônico de variáveis e validade do retrato (24/11/2026) - concluído
- [x] `backend/src/ngeo/core/features_frente_a.py`: fonte única das 11 variáveis do modelo
      mais `nuvem_fracao_30d` (controle), com nome social, fonte, unidade, resolução, mecânica
      e observação declarada.
- [x] `scripts/gerar_docs_features.py`: gera as tabelas entre os marcadores
      `dicionario-features` na nota pública e em `docs/INTERPRETABILIDADE.md`; `--check`
      reprova quando o arquivo diverge.
- [x] Nota §7 e dicionário técnico §4 passam a listar **todas** as variáveis (antes: 8 da v1);
      a seção §7 não mantém mais uma lista paralela das quatro features novas.
- [x] `tests/test_features_frente_a.py` (6 testes): paridade com o card, nuisance única,
      metadados completos, blocos sincronizados com o gerador, cobertura pública e ausência
      das variáveis removidas na v2 (`dist_concessao_m`, `frac_pastagem_arbustiva`).
- [x] `status_validade()` em `services/frente_a.py` e `validade_status` em `/api/risco/modelo`
      e `/api/risco/ucs/{id}`; o HUD mostra "Retrato de 31/08/2026 · validade vencida em
      30/09/2026" em vez de exibir risco vencido como corrente.
- [x] Figura 6 refeita com o top-5 real da UC 8 na T25 (issue #58).
- [ ] Summary plot (beeswarm) global — issue #60; o card só tem top-5 agregado, falta exportar
      a amostra SHAP por célula do `ml-fire-alert`.
- [x] Verificação: `pytest` 154/154, `ruff check/format`, `npm run lint`, `npm test`,
      `npm run build` e `npm run test:e2e` (69 passed / 9 skipped).

### T25 - Figura 6 fiel ao card v2 e correção do CAR (24/11/2026) - concluído
- [x] Figura 6 refeita com o top-5 real da UC 8 (`shap.local_por_uc`): tempo desde fogo
      +1.047, pastagem +0.543, chuva +0.534, estradas +0.512 e VPD +0.418; eixo de
      -0.3 a +1.2 e nenhuma barra inventada.
- [x] Removidos os selos `f(x) = 0.038` e `Base = 0.0037` (não existem no card para a UC) e o
      rótulo "v1"; o subtítulo declara v2, retrato de 31/08/2026 e validade 30/09/2026.
- [x] `tests/test_figuras_docs.py` e `frontend/tests/e2e/nota.spec.js` atualizados para
      5 fatores e 5 explicações; baseline `desktop-escuro-nota-figura-6.png` regravado e
      revisado.
- [x] CAR: confirmado que a base existe (`ml-fire-alert/data/car_250m.tif` e
      `frac_car_1000m.tif`; `scripts/extract_car_feature.py`, SICAR-PA via ver-o-car-api,
      390.811 imóveis; commit `5bde790`). A limitação "base não acessível" era texto da v1;
      substituída nos dois cards e coberta por teste.
- [x] #58 e #59 fechadas; #60 (beeswarm) segue dependente do export do `ml-fire-alert`.
- [x] Verificação: `pytest` 155/155, `ruff check/format`, paridade das tabelas; `npm run lint`,
      `npm test`, `npm run build` e e2e oficial (`hud`/`nota`/`visual`).

### T26 - Simbologia vetorial do mapa (24/11/2026) - concluído

- [x] Quatro símbolos de severidade desenhados como SVG da mesma família em
      `frontend/src/simbolos.js`: grid 24×24, traço 1,5, casing branco de 1,5 px,
      cor e tamanho por severidade e tokens do tema (`--sev-*`).
- [x] Mapa: `alertas-simbolo` e `alertas-fp-ring` passam a `icon-image`; o anel de
      sinal isolado é tracejado e neutro (`--mapa-anel`); o foco vira ponto + anel de
      incerteza (`--mapa-foco`); a seleção ganha halo branco; o agrupamento tem
      contagem e aro da pior severidade (`clusterProperties.sev_max`).
- [x] Legenda do HUD ganhou foco, seleção e agrupamento; lista e detalhe usam
      `data-sev` + `--sev-*` em vez de cores fixas; a nota alinhou UC sólida e zona
      tracejada.
- [x] `docs/DESIGN.md` documenta a simbologia e os novos tokens de mapa.
- [x] Verificação: `.venv` `pytest` 155/155, `ruff check/format`,
      `python scripts/gerar_docs_features.py --check`; `npm run lint`, `npm test`,
      `npm run test:e2e` (69 passed/9 skipped) e `npm run build`.
- [ ] Pendente: teste de usabilidade com gestor regional; conferir o agrupamento em
      produção com os 2.605 alertas (o e2e usa fixtures).

### Bloqueadores / pendências não-operacionais
- [x] #07  -  termos de uso/atribuição por fonte (INPE / MapBiomas verificados em 16/11/2026; `GET /api/fontes`, painel e Ficha `.txt`)
- [x] #27  -  contrato do alerta sem texto instrutivo e sem `ref_plano` validado
- [ ] #38  -  levantamento das 9 zonas divergentes pronto em `docs/DIVERGENCIA_ZONAS_DGMUC.md` (falta apenas envio à DGMUC)
- [ ] #28  -  autenticação do dashboard (MVP aberto em rede institucional)
- [ ] #13  -  credenciais reais de Telegram/WhatsApp (código e contrato prontos; ativação pós-MVP)
- [x] #20  -  Frente A (`NGEO-IDEFLOR-Bio/ml-fire-alert` + integração D-006 no sistema)


## Fora de escopo (agora)

- Modelo de ML / SHAP (frente A)  -  repo próprio `ml-fire-alert` (v2 + holdout temporal entregues).
- Nowcast de propagação (frente B)  -  degrau 1 concluído; degrau 2 (Rothermel com fuel model ad-hoc) fica para pós-MVP.
- **Portal público / landing page / scrollytelling  -  removido do plano** (D-011).
  Se um dia precisar, sai como artefato da frente A, fora do caminho crítico.
- **Qualquer texto instrutivo no produto**  -  alerta, painel, relatório (D-011).
- Design system compartilhado `ngeo-ds` e migração de `maps` e `visualizador`  -  **descartados** (D-005 revisada em 15/11/2026; issues #08, #09, #11, #12).
- Modo offline / cache de tiles / pacote offline no navegador  -  **descartado** (D-017 em 15/11/2026; campo atendido por exportação KML/GeoJSON/Ficha `.txt`, issue #17).
- Basemap auto-hospedado  -  **descartado** (15/11/2026; Esri/OSM sem chave atendem o volume online, issue #16).
- Correção upstream das siglas no portal externo do IDEFLOR  -  **descartado** (fora do escopo deste sistema; issues #29, #30).
- Workflow de atendimento / estados do alerta  -  **decidido fora** (D-003).


## Como retomar

```
1. ler AGENTS.md, RETOMADA.md, ISSUES.md
2. pegar a próxima tarefa em TAREFAS.md
3. 1 sessão = 1 tarefa = 1 commit; verificação OK antes
4. atualizar ISSUES.md + RETOMADA.md no mesmo commit
```
