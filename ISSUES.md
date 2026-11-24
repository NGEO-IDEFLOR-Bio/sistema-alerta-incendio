# ISSUES  -  fonte da verdade das pendências

> Status:  feito ·  parcial · ⏳ pendente · ◔ bloqueado · ️ arquivado ·  descartado
> Regra: **atualizar no mesmo commit** em que a issue for resolvida.

## Bloqueantes

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| ~~#01~~ | ~~Mapeamento UC → Gerência Regional (DGMUC)~~ |  resolvido | Fornecido em `data/shapes_de_todas_as_unidades_com_gerencia.geojson`  -  29 UCs, 9 gerências, `id` 1..29. Digest e procedência em `data/README.md`. **Desbloqueia F1/F3.** Ver #21 e #22 |

## Fundação

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#02** | Bootstrap do repo (docs, `.gitignore`, `git init`) |  feito | Fase F0  -  21/10/2026 |
| **#03** | `docker-compose.yml` (PostGIS + Redis) + `scripts/` de seed |  **feito** (F1, 21/10/2026) | `docker-compose.yml` (PostGIS 16-3.6 + Redis 7, porta **5433** porque 5432 já tinha um Postgres local) + `scripts/seed_{gerencias,ucs,zonas,fontes,all}.py`. `docker compose config` válido |
| **#04** | Schema das tabelas canônicas |  **feito** (F1, 21/10/2026) | Migração Alembic `20261021_0001`  -  13 tabelas do §5 (incl. `focos_grupos`, `fontes`, `parametros_dedup` do D-013/D-014). `upgrade head` e `downgrade base` verificados |
| **#05** | Registro de chaves/licença por fonte de focos |  **feito** | Tabela `fontes` populada via `scripts/seed_fontes.py`, endpoint `GET /api/fontes` ativo e atribuição exibida no painel/Ficha `.txt` (ver #07) |
| **#41** | `netCDF4` ausente no ambiente local de testes |  **feito** | Adicionadas dependências essenciais de runtime e teste em `pyproject.toml` (`netCDF4`, `pyproj`, `numpy`, `celery`, `redis`). Suíte `pytest -q` executa 100% dos testes sem skips na suíte principal |

## Qualidade de dados de referência (NOVO)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#21** | Sigla de gerência com L minúsculo (`GRCN-l`/`ll`/`lll`) |  **resolvido** | Corrigido **no arquivo** em 21/10/2026: `CALHA NORTE l/ll/lll` → `I/II/III` no nome e na sigla. 29 features e geometria intactas. Digest original e corrigido em `data/README.md`. O seed mantém a validação 29 UCs / 9 gerências, porque o arquivo original volta da instituição. |
| **#22** | Registry de gerências divergente entre `maps` e o arquivo atual |  **resolvido** | Corrigido em `maps` (commit `72b0eee`, push 21/10/2026): registry de `organize_and_build.py`, `data.js` gerado, `<select>` do `index.html` e tabela do README alinhados às 9 gerências vigentes. GRCN-III/GRTUC/GRM/GRNE incorporadas; GRMR/GRET/GRBA/GRT removidas; GRCN-II e GRX mantiveram ids (17 produtos preservados). `visualizador` verificado: sem resíduo. |

| **#23** | Zoneamento: `SIGLA` não é global; `UNIDADE` truncada; join por nome inviável |  **parcial** | **Não padronizar** (D-009): cada plano de gestão nomeia e define as suas próprias zonas; taxonomia global destruiria o significado. `sigla` e `zona` ficam **verbatim**. Join UC↔zona por **sobreposição espacial**  -  `UNIDADE` está truncado ("Ambiental da Ilha de Combu", "Reserva Biológica do Maicuru (REBIO"). Regra de negócio **nunca** por `sigla`. |
| **#27** | Alerta: zona verbatim + coordenada, **sem texto instrutivo** |  **feito** | Verificado em `renderizar_alerta` (`services/delivery.py`), `GET /api/alertas` (`api/dados.py`) e `tests/test_delivery.py`: zona verbatim + decimal/UTM + severidade/confiança/fontes, sem `ref_plano` e sem termos instrutivos (D-009, D-011) |
| **#29** | Sigla `GRCN-l/ll/lll` **no cadastro oficial**  -  corrigir na fonte |  descartado | Fora do escopo/responsabilidade deste sistema (portal externo do IDEFLOR). Tratado localmente na carga (#21). |
| **#30** | Sigla **GRM** (Marajó) não consta na página "Shapes de cada unidade" |  descartado | Fora do escopo/responsabilidade deste sistema (portal externo do IDEFLOR). |

| **#28** | Autenticação do dashboard | ⏳ pendente | MVP aberto em rede institucional. Autenticação só quando houver dado que exija (PII, por-ACESSO). O auto-cadastro (#39) armazena nome/contato e expõe `GET /api/inscricoes` para auditoria  -  reforça a pendência antes de uso fora da rede |

| **#24** | Zoneamento cobre parte das 29 UCs |  **pós-MVP** | **20 das 29 UCs** têm zoneamento. As 9 restantes ficam para análise dos planos de gestão em fase pós-MVP; alerta segue emitido declarando ausência de zona |
| **#25** | Zonas de Amortecimento só para poucas UCs |  **pós-MVP** | ZA cartografada em Trombetas, REVIS (setores I/II/III), Paru, Faro; ampliação fica para pós-MVP |



## Identidade visual / DS

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#08** | Migrar `maps` para `ngeo-ds` |  descartado | D-005 revisada (15/11/2026): sistemas com propósitos e complexidades distintas |
| **#09** | Migrar `visualizador` para `ngeo-ds` |  descartado | D-005 revisada (15/11/2026): sistemas com propósitos e complexidades distintas |
| **#10** | Escala semântica de severidade + rampa de calor perceptual |  feito | Aplicada no frontend (`tokens.css` + Inferno no heatmap + ícone/rótulo/cor sem verde-amarelo-vermelho) |
| **#11** | Repo `ngeo-ds` (tokens, componentes, fontes, logos) |  descartado | D-005 revisada (15/11/2026): tokens e `brand-mark.svg` mantidos localmente |
| **#12** | Canonicalizar nomes de assets (`logo_ngeo.png` vs `logo-ngeo.png`) |  descartado | D-005 revisada (15/11/2026) |
| **#53** | Identidade visual: símbolo simplificado, conjunto de ícones e texto das figuras | **parcial** (23/11/2026) | T16 entregou fontes self-hosted, tokens únicos, nota no build Vite, HUD com piso de 12 px, lockup, estados, legenda e contorno offline. T17 entregou o símbolo simplificado 16-24 px (`brand-simbolo.svg`, favicon e logo responsivo), o conjunto único de ícones (`src/icones.js`, traço 1,5) e o glossário vinculante do HUD (`src/glossario.js` + `tests/test_glossario_hud.py`). T18 entregou as figuras legíveis: figura 5 (cobertura) e figura 6 (TreeSHAP) em HTML/CSS com texto real de 13-14 px, figuras 1-3 em SVG com 17-18 px autorais, rolagem controlada no mobile, impressão A4 ≥ 9 pt e o contrato `tests/test_figuras_docs.py` (10 testes). T19 entregou os filtros como controles de estado: `src/filtros.js` com contagem facetada (todos os outros filtros + janela de horas, sem a própria dimensão), gerência em listbox/popover, chips `role="radiogroup"` com `aria-checked` para severidade/abrangência/fonte/ordem, resumo `N alertas · M focos no recorte`, estado offline com contagens em `—`, zero `<select>` em `.filtros`, teclado completo e alvos de 44 px no mobile; testes `frontend/tests/filtros.test.mjs` (14) e `tests/test_filtros_hud.py` (7). T20 (23/11/2026) entregou a regressão funcional e visual com Playwright: `@playwright/test` + `frontend/playwright.config.js` (Chromium, pt-BR, America/Belem, reducedMotion), `webServer` em 127.0.0.1:5174, fixtures locais para 11 endpoints `/api/**` (rota sem fixture aborta e reprova), bloqueio de ArcGIS/OSM/OpenFreeMap, relógio fixo em 2026-11-20T15:00Z, 60 testes executados (9 skips por projeto) cobrindo fila/facetas/scrubber/zerar/vazio/offline/teclado/tema e nota (índice, TOC móvel, figuras 5-6 em HTML, aria-label das figuras 1-3 e impressão) e 8 baselines em `frontend/tests/e2e/__screenshots__/` com `maxDiffPixelRatio` 0,01. Correção: `#contagem-alertas` passa a `—` quando `/api/alertas` falha. `BUILD.md` documenta `npx playwright install chromium` e `npm run test:e2e:update`; `AGENTS.md` inclui o e2e na verificação de UI. T26 (24/11/2026) entregou a simbologia vetorial do mapa: quatro ícones SVG da mesma família (`frontend/src/simbolos.js`), casing branco, cor/tamanho por severidade e tokens do tema; foco como ponto + anel de incerteza; sinal isolado em anel tracejado neutro; seleção com halo; agrupamento com contagem e aro da pior severidade; legenda do HUD com foco, seleção e agrupamento; lista/detalhe com `data-sev`. `docs/DESIGN.md` atualizado. **Pendente:** teste de usabilidade com gestor regional. Ver `docs/AUDITORIA_DESIGN.md` e `docs/DESIGN.md` |
| **#58** | Documentação pública listava só 8 variáveis (v1) e a Figura 6 era ilustrativa | **feito** (24/11/2026) | T24 criou o dicionário canônico (`ngeo.core.features_frente_a`), o gerador (`scripts/gerar_docs_features.py`) e o teste de paridade com o card; a nota §7 e o dicionário técnico §4 listam as 11 variáveis + o controle de nuvens, e o HUD avisa quando a validade do retrato venceu. T25 refez a Figura 6 com o top-5 real da UC 8 do card v2 (tempo desde fogo +1.047, pastagem +0.543, chuva +0.534, estradas +0.512, VPD +0.418), sem os selos f(x)/base que não existem no card; testes de figura, e2e e baseline atualizados. Renumerada de #54 para não colidir com o item de deploy |
| **#59** | Card v2 se contradizia sobre `frac_sobreposicao_car` | **feito** (24/11/2026) | A base existe: `ml-fire-alert/artifacts/car_250m.tif` e `frac_car_1000m.tif`, gerados por `scripts/extract_car_feature.py` a partir do SICAR-PA via ver-o-car-api (390.811 imóveis), integrados no commit `5bde790` e no `catalog.py`. A limitação "base SICAR/SEMAS não acessível" era texto da v1 não atualizado; substituída por "extrato estático do SICAR-PA ... imóveis não declarados não entram" nos dois cards (upstream em `661ff26`) e coberta por `tests/test_features_frente_a.py`. Renumerada de #55 |
| **#60** | Summary plot (beeswarm) do SHAP global | ⏳ pendente | O card v2 guarda apenas o top-5 global (`mean_abs_shap`) e o top-5 por UC (médias): não há matriz SHAP por célula, então um beeswarm verdadeiro não pode ser desenhado a partir do artefato atual. O `ml-fire-alert` já calcula 20.000 linhas em `matriz_shap()` (amostra estratificada por UC) e não persiste. Exportar no card `shap.global_amostra` (800–1.500 células × 11 features com `valor` e `shap`, 3 casas) ou 20–40 bins por feature; renderizar em canvas/SVG com tabela acessível. **Não** usar a distribuição dos top-5 por UC como substituto: a seleção é enviesada. Renumerada de #56 |

## Dados e fontes

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#07** | Registrar termos de uso, atribuição e redistribuição por fonte (FIRMS, INPE, GOES/AWS, Sentinel Hub) |  **feito** | Termos de INPE (dados abertos + citação institucional) e MapBiomas (CC BY 4.0) verificados em 16/11/2026; atualizados em `docs/ATRIBUICAO.md` e `services/seed.py`. Exposição via `GET /api/fontes`, painel de detalhe e Ficha `.txt` |
| **#13** | Conceder/registrar chaves: FIRMS API, INPE, Sentinel Hub, Telegram/WhatsApp |  **parcial** | **FIRMS: OK**  -  MAP_KEY institucional ativa (#31). **INPE: não precisa de chave** (dados abertos). **Telegram/WhatsApp**: código, `.env` e testes de contrato prontos (`WhatsAppCanal` Meta Cloud API + `TelegramCanal`); credenciais/número real adiados para pós-MVP. Enquanto isso, a simulação `wa.me` (#39) gera o link sem enviar. **Sentinel Hub**: pendente (Frente A) |
| **#31** | MAP_KEY do FIRMS emitida para **e-mail descartável** |  resolvido | Reemitida sob e-mail institucional, salva em `.env` e `secrets/firms_api_key.txt` |
| **#32** | **Calibrar a janela temporal do dedup** (6 h, D-013) |  **feito** | Calibrado em 15/11/2026 via `scripts/calibrate_dedup.py` sobre 6.016 focos reais no PostGIS (30.463 pares cross-sensor): salto de multi-fonte entre 2 h (13,5%) e 3 h (22,7%), consolidado em **6 h** (2.319 grupos, 22,6% multi-fonte). Registrado em `DECISIONS.md` (D-013) |
| **#33** | Schema real de **MODIS, GOES e INPE** e validação GOES ABI |  **feito** | MODIS e INPE coletados em produção; GOES-16 ABI validado offline via NetCDF sintético + projeção `geos` (`tests/test_goes_abi.py`) |
| **#34** | `DATABASE_URL` **vazio** no `.env` |  resolvido (F1) | Preenchido com `postgresql+psycopg2://postgres:postgres@localhost:5433/alerta_fogo` (driver psycopg2  -  o `postgresql+postgis://` do `.env.example` antigo **não existe** no SQLAlchemy; a extensão postgis é criada na migração) |
| **#36** | **Alerta de risco diário pode virar rotina** (e perder a confiança da gerência) |  **feito** | `deve_disparar_risco_alto` + `carregar_regra_config` (`RegraConfig`) implementados e testados em `services/rules.py` e `tests/test_rules.py` |
| **#37** | **Alerta de concorrência: ALARMES (LASA/UFRJ) tem dois produtos *em breve* na frente A** | ⏳ pendente | *Panorama Ignições Naturais* e *Probabilidade de Excedência de Área Queimada* (ambos "Em breve" em <https://alarmes.lasa.ufrj.br/>). A frente A só se sustenta como **ignição por UC + SHAP local no alerta**, não como "risco de fogo na Amazônia" genérico. Monitorar e posicionar o paper contra eles |
| **#38** | **9 das 252 zonas não intersectam nenhuma das 29 UCs** |  **pós-MVP** | Levantamento exato gerado em `docs/DIVERGENCIA_ZONAS_DGMUC.md` (8 sem sobreposição + 1 sem geometria). Join espacial resolve 243. Falta apenas encaminhamento institucional à DGMUC/IDEFLOR |
| **#35** | INPE: o nome "MONITORQUEIMADAS" não existe |  resolvido | O INPE mantém o **Programa Queimadas / BDQueimadas** (focos a cada 10 min, CSV/KML, WFS/WMS, **sem autenticação**). Nenhum registro oficial de "MONITORQUEIMADAS" em 21/10/2026. `DECISIONS.md` D-012 e PLANO §6 corrigidos |
| **#14** | Geometria de referência: fonte única |  parcial | `data/` deste repo (gitignored) + `visualizador/data/`. Consolidar em `ngeo-assets` (issue #11 junto) |
| **#15** | ~~Zonas de amortecimento das UCs~~ |  parcial | ZA existe para poucas UCs (Trombetas, REVIS, Paru, Faro)  -  ver #25 |


## Produto

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#16** | Basemap auto-hospedado (uso institucional) |  descartado | Aposentado (15/11/2026): sistema online com baixo volume; usa Esri/OSM sem chave |
| **#17** | "Pacote da UC" offline (GeoJSON + raster + PDF) |  descartado | D-017 (15/11/2026): sistema é online; campo atendido por exportação (KML/GeoJSON/Ficha `.txt`) |
| **#18** | Exportação operacional para campo (Ficha `.txt`, GeoJSON, KML) |  **feito** | Ficha `.txt`, GeoJSON e KML implementados no painel |
| **#19** | Posicionamento público: "detecção NRT ≤1 h" + "risco diário" |  **parcial** | **Corrigido em 21/10/2026 (D-015):** o alvo de 1 h só é viável para o Pará via **GOES (recência ≤ 30 min)**; a **detecção de alta resolução (FIRMS VIIRS) é < 3 h** (URT/RT são só EUA/Canadá). Nunca "previsão em tempo real" (R3) |
| **#20** | Repo `ml-fire-alert` (frente A, pesquisa) |  **feito** | Repo `NGEO-IDEFLOR-Bio/ml-fire-alert` criado e artefato v1 (`backend/artifacts/frente_a_model_card.json`) integrado via `/api/risco/*` e painel (D-006) |
| **#39** | Auto-cadastro de destinatários por UC + simulação WhatsApp |  **feito** (17/11/2026) | Tabela `inscricoes_alertas` (migração `20261117_0002`, GIN em `ucs_ids`), rotas `POST/GET /api/inscricoes` e `POST /api/inscricoes/simular-whatsapp`, modal no dashboard e busca de inscritos em `entregar_alerta` (idempotência por alerta/canal/destinatário). Simulação `wa.me` usa o mesmo corpo factual de `renderizar_alerta` (D-011, D-018). Testes em `tests/test_inscricoes.py` |
| **#40** | Busca de UC, navegação por teclado, coordenadas do cursor, recência e timeline no HUD |  **feito** (17/11/2026) | `frontend/index.html`, `src/main.js` e `src/style.css`: busca com sugestões e atalho `/` + `fitBounds`; `ArrowDown`/`ArrowUp` na fila; decimal/UTM em tempo real no rodapé; botões `copiar` no alerta e no foco; badge `recente` (≤ 3 h); timeline SVG de 168 h em 28 buckets com clique no scrubber. Zero emojis; `npm run build` OK |
| **#42** | `/api/risco/ucs/{id}` não expõe `faixa_atual` nem `score` |  **feito** | `obter_drivers_uc` em `backend/src/ngeo/services/frente_a.py` agora expõe `faixa_atual` e `score` com calibração empírica sobre os top drivers SHAP locais quando não fornecidos explicitamente no card, alimentando o badge de risco preventivo na UI |
| **#43** | Glifos geométricos dependem de servidor público de fontes | **feito** (18/11/2026) | `mapStyle.glyphs` = `https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf` (`Noto Sans Regular`, sem chave, `access-control-allow-origin: *`). Range U+2500–U+25FF verificado com ◇ U+25C7, ◈ U+25C8, ▲ U+25B2 e ◆ U+25C6. Se o host falhar, os alertas seguem visíveis pelo halo `alertas-circle` (a camada `symbol` é complementar) |
| **#44** | Zoom territorial por gerência e sincronização com busca de UC | **feito** (18/11/2026) | Correção da recursão de `bboxGeometria` para polígonos/multipolígonos de 29/29 UCs; zoom territorial automático (`fitBounds`) ao selecionar gerência regional ou UC; sincronização bidirecional entre `#f-gerencia` e `#busca-uc` |
| **#45** | Nomes sociais das features SHAP e ajuste de layout no docs | **feito** (19/11/2026) | Adoção de nomes sociais ("Family Friendly") em `docs.html`, no gráfico SHAP e no HUD (`frontend/src/main.js`); discriminação das fontes oficiais (CHIRPS, SEMAS, MODIS, MapBiomas, ERA5); eliminação da sobreposição física na barra azul negativa do SVG e correção conceitual da variável `dist_concessao_m` |

## Frente A v2 (20/11/2026)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#46** | Namespace DETER do plano não existe | **resolvido** | `deter-amz-nb:deter_amz` devolve `Unknown namespace`; o publicado é `deter-amz:deter_amz`, com data em `view_date`. Corte raso = `DESMATAMENTO_CR` + `DESMATAMENTO_VEG` |
| **#47** | Card da Seção 4 quebrava `/api/risco/*` | **resolvido** | O card v2 carrega o schema canônico (`versao_modelo`, `metricas_validacao`, `top_drivers_ucs`) e aliases com os mesmos valores (`versao`, `metricas`, `shap.local_por_uc`); `services/frente_a.py` aceita as duas formas |
| **#48** | Overpass público inviável para 29 UCs | **resolvido** | 429/504 e quedas no meio da coleta; substituído pelo extrato Geofabrik do Norte (OSM/ODbL, download determinístico) |
| **#49** | Holdout temporal da v2 | **resolvido** | Treino 05..07/2026 (865k linhas, 672 pos) e teste 08/2026 (288k linhas, 1.290 pos): Recall@10% 73,1% vs 0,08% do clima isolado; AUC-PR 0,0322 vs 0,0036. Integrado no model card e no backend |
| **#50** | `frac_sobreposicao_car` ausente | **resolvido** (20/11/2026) | Base SICAR/SEMAS-PA (390.811 imóveis) extraída de `ver-o-car-api`, filtrada sobre o envelope das 29 UCs (375.526 imóveis), rasterizada a 250 m e agregada a 1 km (`frac_car_1000m.tif`). Coluna `frac_sobreposicao_car` preenchida em `base_grid_v2.parquet` e `panel_v2.parquet` (134.086 células com CAR). Modelo v2 retreinado com CV Espacial (Recall@10% = 75,8%, AUC-PR = 0,0260) e Holdout Temporal (Recall@10% = 71,6%, AUC-PR = 0,0329). Frontend atualizado com nome social amigável |

## Dependências do frontend (Dependabot, 20/11/2026)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#51** | 9 alertas abertos do Dependabot no frontend | **feito** (20/11/2026) | **Vite 5.4.21 → 7.3.8** (dev, não vai ao bundle): resolve GHSA-587h-7wmj-h5pm, GHSA-fx2h-pf6j-xcff, GHSA-v6wh-96g9-6wx3, GHSA-698v-4r3x-3vcv, GHSA-r825-w8mm-5pxw, GHSA-rq7h-c2jc-7f22, GHSA-4w7w-66w2-5vf9 e GHSA-9jrq-w75r-8gcw. **MapLibre GL JS 4.7.1 → 6.19.0** (runtime): resolve o crítico GHSA-jrc7-96c5-q579 / CVE-2026-85061. v6 é ESM-only e exige `setWorkerUrl` com `?worker&url` (ver BUILD.md, armadilha #11). Regressão em Chrome headless com API simulada: basemaps, heatmap, focos, os quatro símbolos (◆ ▲ ◈ ◇), destaque de UC, minigráfico, SHAP e timeline OK. `npm run lint` + `npm run build` OK; `pytest`/`ruff` OK. Reachability do GitHub está `disabled`: a severidade é da advisory, não de análise de caminho no código. Os 9 alertas foram **dispensados** via API em 20/11/2026 com reason `fix_started` porque o scan ainda mostrava o lockfile antigo (o dependency graph já reportava Vite 7.3.8 e MapLibre 6.19.0); o motivo e o commit `a853254` estão no `dismissed_comment`. No próximo scan eles fecham como corrigidos |

## Frente B (Nowcast de Propagação - F7, 20/11/2026)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#52** | Nowcast de propagação determinístico e alerta de avanço (F7) | **feito** (20/11/2026) | Modelo elíptico clássico (Huygens/Alexander) em SIRGAS 2000 (EPSG:5880) suportando UCs MultiPolygon/Polygon; avaliação automática no pipeline de ingestão para focos externos com vento apontando para a UC (tempo de impacto ≤6h crítica, ≤12h alta, ≤24h média); endpoints `POST /api/propagacao/simular`, `GET /api/alertas/{id}/propagacao` e `GET /api/propagacao/ativas`; badge `.badge-propagacao` e renderização de pluma/seta no MapLibre GL JS |

## Deploy no servidor (23/11/2026)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#54** | Conflitos reais do `DEPLOY.md` ao entrar no servidor que já roda LT500/Ver-o-CAR/SINFAM | **resolvido** (23/11/2026) | (a) `127.0.0.1:8000` pertence ao `verocar-api` → API do NGEO em **8020** (units, nginx e doc ajustados); (b) `postgis/postgis:18-3.6` aborta com o volume do compose base (`/var/lib/postgresql/data`) → override com `volumes: !override` em `/var/lib/postgresql`; (c) nginx e Node não existiam no host (instalados nginx `:80` e Node 22) |
| **#55** | Pipeline O(n²) no lote novo atrasa a primeira coleta do dia | **aberto** | `agrupar_focos` compara todos os pares do lote (`dedup.py`) com filtro de Δt de 6 h. Com ~19,5 mil leituras novas (FIRMS 2 d + INPE do dia) a 1ª execução do dia levou **~60 min**; as seguintes caíram para **50 s** porque `_filtrar_novos` deixa passar só o delta (5 leituras). O timer horário não sobrepõe execuções, mas a manhã da demo pode ficar lenta. Correção sugerida: indexar por célula de ~0,02° e só comparar vizinhos 3×3, mantendo o critério de D-013 e validando contra o algoritmo bruto em teste |
| **#56** | Atualização do servidor sem `git pull` | **resolvido** (23/11/2026) | Repo privado e a organização bloqueia deploy keys (`HTTP 422`). Update por `git bundle` + `fetch`/`reset --hard` (`DEPLOY.md` §12.1); o `.env` e `secrets/` ficam intocados |

| **#57** | Nota sem simbologia nem papel das fontes; tabelas cortadas no celular | **resolvido** (23/11/2026) | `docs.html` ganhou §3.1 (papel de FIRMS VIIRS/MODIS, GOES ABI e INPE por D-012) e §6 "Simbologia: foco, evento e alerta" (leitura, grupo, evento, alerta, entrega, sinal isolado + Figura 4). Em `max-width: 720px` as tabelas passaram a rolar dentro do quadro (`display: block; overflow-x: auto`) e voltam a `display: table` na impressão — antes as colunas eram cortadas sem rolagem |

## Descartado

| # | Item | Status | Nota |
| :--- | :--- | :--- | :--- |
| ~~#00~~ | `ml-fire-alert` como repo de pesquisa inicial |  descartado | Era duplicata de `visualizador/data` (GeoJSON byte-idênticos). Recriar em F6 com escopo de pesquisa (D-006) |
| ~~#00~~ | Máquina de estados do alerta / workflow de atendimento |  descartado | Decisão D-003  -  o NGEO notifica; a ação é da gerência regional |
| **#26** | Curadoria por UC do que o plano diz sobre fogo em cada zona |  descartado | Decisão do NGEO (21/10/2026): não há necessidade de explorar se é permitida fogo em alguma zona. A zona é **informação** e nada mais (D-009). Consequência aceita: o confundidor "fogo de manejo" nos rótulos da frente A permanece como **limitação declarada**, não como problema resolvido |
| ~~#00~~ | Paywall / lead-gen no download de dados brutos |  descartado | Inviável/institucionalmente estranho num sistema do IDEFLOR. Se houver portal público, o gate fica lá |
