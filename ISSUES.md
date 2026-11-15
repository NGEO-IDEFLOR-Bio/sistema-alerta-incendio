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
| **#05** | Registro de chaves/licença por fonte de focos |  **parcial** | T0 (21/10/2026): tabela `fontes` especificada no PLANO §5.11 (resolução, latência, URL, termos, atribuição, licença, pin de versão). Falta popular e exibir a atribuição no painel/relatório  -  issue #07 |

## Qualidade de dados de referência (NOVO)

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#21** | Sigla de gerência com L minúsculo (`GRCN-l`/`ll`/`lll`) |  **resolvido** | Corrigido **no arquivo** em 21/10/2026: `CALHA NORTE l/ll/lll` → `I/II/III` no nome e na sigla. 29 features e geometria intactas. Digest original e corrigido em `data/README.md`. O seed mantém a validação 29 UCs / 9 gerências, porque o arquivo original volta da instituição. |
| **#22** | Registry de gerências divergente entre `maps` e o arquivo atual |  **resolvido** | Corrigido em `maps` (commit `72b0eee`, push 21/10/2026): registry de `organize_and_build.py`, `data.js` gerado, `<select>` do `index.html` e tabela do README alinhados às 9 gerências vigentes. GRCN-III/GRTUC/GRM/GRNE incorporadas; GRMR/GRET/GRBA/GRT removidas; GRCN-II e GRX mantiveram ids (17 produtos preservados). `visualizador` verificado: sem resíduo. |

| **#23** | Zoneamento: `SIGLA` não é global; `UNIDADE` truncada; join por nome inviável |  **parcial** | **Não padronizar** (D-009): cada plano de gestão nomeia e define as suas próprias zonas; taxonomia global destruiria o significado. `sigla` e `zona` ficam **verbatim**. Join UC↔zona por **sobreposição espacial**  -  `UNIDADE` está truncado ("Ambiental da Ilha de Combu", "Reserva Biológica do Maicuru (REBIO"). Regra de negócio **nunca** por `sigla`. |
| **#27** | Alerta: zona verbatim + coordenada, **sem texto instrutivo** |  pendente | Requisito de conteúdo (D-009, D-011): `zona_sigla`, `zona_texto`, coordenada decimal + UTM, severidade, confiança, nº de focos, fontes, link do mapa. **Sem** "verifique antes de agir", sem lembrete de plano, sem definição de termo, sem "quem é o responsável" no corpo. Campo `ref_plano` **removido** do payload do alerta. |
| **#29** | Sigla `GRCN-l/ll/lll` **no cadastro oficial**  -  corrigir na fonte |  descartado | Fora do escopo/responsabilidade deste sistema (portal externo do IDEFLOR). Tratado localmente na carga (#21). |
| **#30** | Sigla **GRM** (Marajó) não consta na página "Shapes de cada unidade" |  descartado | Fora do escopo/responsabilidade deste sistema (portal externo do IDEFLOR). |

| **#28** | Autenticação do dashboard | ⏳ pendente | MVP aberto em rede institucional. Autenticação só quando houver dado que exija (PII, por-ACESSO) |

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

## Dados e fontes

| # | Issue | Status | Nota |
| :--- | :--- | :--- | :--- |
| **#07** | Registrar termos de uso, atribuição e redistribuição por fonte (FIRMS, INPE, GOES/AWS, Sentinel Hub) |  **parcial** | T0 (21/10/2026) coletou o texto de atribuição verificado de FIRMS/LANCE, ESA WorldCover (CC BY 4.0), Copernicus DEM e NOAA GOES-R (em `docs/ESTADO_DA_ARTE.md` §4 e §10). Registrado em `docs/ATRIBUICAO.md`. **Falta**: texto legal do INPE (Guia de Estilo) e licença do MapBiomas  -  ambos **NÃO VERIFICADOS**; e implementar o *duty* no painel/relatório |
| **#13** | Conceder/registrar chaves: FIRMS API, INPE, Sentinel Hub, Telegram/WhatsApp |  **parcial** | **FIRMS: OK**  -  MAP_KEY institucional ativa (#31). **INPE: não precisa de chave** (dados abertos). **Telegram/WhatsApp**: código, `.env` e testes de contrato prontos (`WhatsAppCanal` Meta Cloud API + `TelegramCanal`); credenciais/número real adiados para pós-MVP. **Sentinel Hub**: pendente (Frente A) |
| **#31** | MAP_KEY do FIRMS emitida para **e-mail descartável** |  resolvido | Reemitida sob e-mail institucional, salva em `.env` e `secrets/firms_api_key.txt` |
| **#32** | **Calibrar a janela temporal do dedup** (6 h, D-013) |  **feito** | Calibrado em 15/11/2026 via `scripts/calibrate_dedup.py` sobre 6.016 focos reais no PostGIS (30.463 pares cross-sensor): salto de multi-fonte entre 2 h (13,5%) e 3 h (22,7%), consolidado em **6 h** (2.319 grupos, 22,6% multi-fonte). Registrado em `DECISIONS.md` (D-013) |
| **#33** | Schema real de **MODIS, GOES e INPE** e validação GOES ABI |  **feito** | MODIS e INPE coletados em produção; GOES-16 ABI validado offline via NetCDF sintético + projeção `geos` (`tests/test_goes_abi.py`) |
| **#34** | `DATABASE_URL` **vazio** no `.env` |  resolvido (F1) | Preenchido com `postgresql+psycopg2://postgres:postgres@localhost:5433/alerta_fogo` (driver psycopg2  -  o `postgresql+postgis://` do `.env.example` antigo **não existe** no SQLAlchemy; a extensão postgis é criada na migração) |
| **#36** | **Alerta de risco diário pode virar rotina** (e perder a confiança da gerência) |  **feito** | `deve_disparar_risco_alto` + `carregar_regra_config` (`RegraConfig`) implementados e testados em `services/rules.py` e `tests/test_rules.py` |
| **#37** | **Alerta de concorrência: ALARMES (LASA/UFRJ) tem dois produtos *em breve* na frente A** | ⏳ pendente | *Panorama Ignições Naturais* e *Probabilidade de Excedência de Área Queimada* (ambos "Em breve" em <https://alarmes.lasa.ufrj.br/>). A frente A só se sustenta como **ignição por UC + SHAP local no alerta**, não como "risco de fogo na Amazônia" genérico. Monitorar e posicionar o paper contra eles |
| **#38** | **9 das 252 zonas não intersectam nenhuma das 29 UCs** |  **pendente** | Medido na F1. 8 não têm sobreposição (A2/OT1–OT5/ZNI) e 1 vem **sem geometria** no arquivo (ZR / Zona de Recuperação). **O campo `UNIDADE` dessas 9 mente**: aponta para Faro, Trombetas e Mosaico Lago de Tucuruí, mas a geometria está a 250 km dali. O join espacial (é o que vale) resolve 243. Registrar a divergência com a DGMUC/IDEFLOR |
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
| **#20** | Repo `ml-fire-alert` (frente A, pesquisa) | ⏳ pendente | Recriar quando a frente A entrar (F6) |

## Descartado

| # | Item | Status | Nota |
| :--- | :--- | :--- | :--- |
| ~~#00~~ | `ml-fire-alert` como repo de pesquisa inicial |  descartado | Era duplicata de `visualizador/data` (GeoJSON byte-idênticos). Recriar em F6 com escopo de pesquisa (D-006) |
| ~~#00~~ | Máquina de estados do alerta / workflow de atendimento |  descartado | Decisão D-003  -  o NGEO notifica; a ação é da gerência regional |
| **#26** | Curadoria por UC do que o plano diz sobre fogo em cada zona |  descartado | Decisão do NGEO (21/10/2026): não há necessidade de explorar se é permitida fogo em alguma zona. A zona é **informação** e nada mais (D-009). Consequência aceita: o confundidor "fogo de manejo" nos rótulos da frente A permanece como **limitação declarada**, não como problema resolvido |
| ~~#00~~ | Paywall / lead-gen no download de dados brutos |  descartado | Inviável/institucionalmente estranho num sistema do IDEFLOR. Se houver portal público, o gate fica lá |
