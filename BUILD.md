# BUILD  -  como rodar, verificar e armadilhas do ambiente

> Estado: **Fases F1 a F8 implementadas** (17/11/2026)  -  PostGIS + Redis + schema Alembic + seeds
> + pipeline multi-fonte (FIRMS, INPE, GOES) + regras espaciais + entregas multicanal (Email, Telegram, WhatsApp)
> + frontend MapLibre GL JS + risco de ignição Frente A (ML/SHAP) + nowcast de propagação Frente B (Huygens)
> + confirmação dNBR sob demanda (Sentinel-2 / GEE).
>
> **Deploy em servidor Linux:** ver [`DEPLOY.md`](DEPLOY.md)  -  Docker para PostGIS/Redis,
> API em systemd, nginx, pipeline e correção dos caminhos `REFERENCIA_*`.

## Ambiente

| Item | Valor |
| :--- | :--- |
| SO | Windows / PowerShell 5.1 |
| Python | 3.12 |
| Node | 20+ (LTS) |
| Docker | Docker Desktop (PostGIS + Redis) |

## Segredos

- `.env` **nunca** versionado (já no `.gitignore`). `.env.example` é o contrato de chaves.
- `secrets/` **nunca** versionado. Contém chave de serviço do Sentinel Hub.
- Antes de qualquer `git add`: `git status` e confirmar que `.env` e `secrets/` **não**
  aparecem.

## Setup (F1)

```powershell
Copy-Item .env.example .env
# editar .env com as chaves reais (DATABASE_URL, REDIS_URL, chaves de fonte)

docker compose up -d
docker compose ps          # esperar postgis e redis healthy

# Python (uma unica venv na raiz do repo)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# schema
python -m alembic -c backend/alembic.ini upgrade head

# carga da referencia (idempotente; ~28 s)
python scripts/seed_all.py          # ou seed_gerencias / seed_ucs / seed_zonas / seed_fontes

# API
uvicorn ngeo.main:app --reload --port 8000
# http://127.0.0.1:8000/api/health
```

**O seed roda na HOST**, contra o Postgres exposto em `127.0.0.1:5433`. Os arquivos de
referência (`data/`, `../visualizador/data/`) **não** são montados no container
(armadilha #3).

## Verificação (OBRIGATÓRIA antes de commit)

```powershell
# backend e raiz do repo (pytest + ruff)
.\.venv\Scripts\python.exe scripts\gerar_docs_features.py --check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .

# frontend
cd frontend
npm run lint
npm test
npm run test:e2e
npm run build
```

> Na primeira máquina (ou após atualizar `@playwright/test`), instalar o Chromium uma vez:
> `cd frontend; npx playwright install chromium`. Os browsers ficam no cache do usuário
> (`%LOCALAPPDATA%\ms-playwright`) e **não** são versionados.

> A nota metodológica é a **segunda entrada** do Vite (`frontend/docs.html`).
> Em dev: `http://127.0.0.1:5174/docs.html`; no build: `dist/docs.html`.
> Fontes self-hosted em `frontend/public/fonts/` (Rawline e JetBrains Mono, OFL)  -
> não dependem de fonte instalada na máquina nem de CDN. Tokens únicos em
> `frontend/src/tokens.css`; sistema em `docs/DESIGN.md`.
> `npm run lint` valida `main.js`, `icones.js`, `glossario.js` e `filtros.js`. `npm test`
> roda `node --test tests` (lógica de filtros e contagem facetada, sem dependência nova).
> O contrato de conteúdo do HUD (glossário, ícones, símbolo, filtros) roda no pytest:
> `tests/test_glossario_hud.py` e `tests/test_filtros_hud.py`.
> Marca: `frontend/public/brand-mark.svg` (≥ 32 px) e `brand-simbolo.svg` (16-24 px,
> favicon e logo responsivo ≤ 720 px).

## Regressão E2E (Playwright)  -  T20

O HUD e a nota têm regressão funcional e visual sem DB, sem API real e sem rede externa.

```powershell
cd frontend
npx playwright install chromium   # uma vez por máquina
npm run test:e2e                  # 69 testes / 60 executados / 9 skips por projeto
npm run test:e2e:update           # regrava baselines DEPOIS de revisar as imagens
```

- **Fixtures:** `tests/e2e/fixtures/*.json` respondem a `/api/health`, `/frescor`, `/fontes`,
  `/alertas`, `/focos`, `/ucs`, `/ucs/geojson`, `/estado/geojson`, `/municipios/geojson`,
  `/zonas/geojson` e `/risco/ucs/{id}`. Rota `/api/**` sem fixture **aborta e reprova** o teste.
- **Rede:** tiles de ArcGIS/OpenStreetMap são bloqueados (PNG transparente) e glyphs do
  OpenFreeMap são abortados; nada sai para a internet. O contorno do Pará continua local em
  `/geo/para-uf.geojson` quando `/api/estado/geojson` falha.
- **Relógio:** `page.clock.setFixedTime(2026-11-20T15:00:00Z)` congela `Date` sem parar
  `requestAnimationFrame`; recência, timeline, status e o selo `recente` ficam determinísticos.
- **Projetos:** `desktop-escuro` 1600×900, `desktop-claro` 1600×900 e `mobile-escuro` 390×844.
  Chromium apenas, `locale pt-BR`, `timezone America/Belem`, `reducedMotion: reduce`.
- **Baselines:** 8 PNGs em `frontend/tests/e2e/__screenshots__/` (versionados). O `#map` é
  mascarado no desktop; no mobile ele é escondido por CSS para o painel da fila aparecer.
  `maxDiffPixelRatio` = 0,01. Relatórios (`playwright-report/`, `test-results/`, `blob-report/`)
  são ignorados pelo git.
- **Atualizar baseline só com revisão visual:** rode `npm run test:e2e:update`, abra as imagens,
  confirme que a mudança é intencional e commite o PNG no mesmo commit da mudança de UI.
- **Servidor:** `playwright.config.js` sobe `npm run dev` em `http://127.0.0.1:5174`
  (`reuseExistingServer: true`). `vite.config.js` fixa `server.host = "127.0.0.1"` porque
  `localhost` pode resolver apenas em IPv6 e o health check do Playwright usa IPv4.

## Rodar o sistema

```powershell
# 1. API FastAPI (porta 8000)
.\.venv\Scripts\uvicorn.exe ngeo.main:app --reload --port 8000

# 2. Frontend MapLibre (Vite na porta 5174 com proxy /api -> 8000)
cd frontend
npm run dev

# 3. Executar pipeline pontualmente (coleta + dedup + regras + entrega)
.\.venv\Scripts\python.exe scripts/run_pipeline.py

# 4. Workers Celery contínuos (opcional em produção / Docker)
celery -A ngeo.workers.celery_app worker -l info
celery -A ngeo.workers.celery_app beat -l info
```

## Armadilhas conhecidas

1. **`DATABASE_URL` usa o driver do SQLAlchemy, não um "driver PostGIS".** O dialeto
   `postgresql+postgis://` **não existe** (erro em tempo de import). Use
   `postgresql+psycopg2://` (ou `postgresql+psycopg://`) e crie a extensão na migração:
   `CREATE EXTENSION IF NOT EXISTS postgis`. Corrigido em 21/10/2026 (issue #34).
   A migração também remove o `postgis_tiger_geocoder` que a imagem instala por
   padrão (schema `tiger` no `search_path`, tabelas de nome genérico).
2. **`.env` não é lido por caminhos relativos.** `GEE_CREDENTIALS_JSON` é um caminho: use
   caminho **absoluto** ou resolva relativo à raiz do repo no `settings`.
3. **Google Drive (`H:\Meu Drive\`) é sync, não disco local.** Docker Desktop precisa
   do arquivo compartilhado explicitamente; para volumes, prefira bind mount em caminho
   local. Também pode dar *file sharing violation* em bind mount do Drive  -  **não monte
   `H:\Meu Drive` dentro do container**.
4. **Postgres e porta 5432.** Já havia um Postgres local na 5432 (21/10/2026)  -  o
   compose usa **5433**. Ajustar `POSTGRES_PORT` e `DATABASE_URL` juntos.
   `POSTGRES_PORT`/`REDIS_PORT` controlam o bind; o container sempre escuta em 5432/6379
   dentro do compose.
5. **FIRMS tem rate limit.** O adapter precisa de backoff; não usar workers concorrentes
   sobre a mesma chave.
6. **Cron do Celery no Windows** não é nativo. Usar `celery beat` com `-S` ou o
   `celery beat` em container.
7. **NUNCA** `docker compose down -v` se o volume tem dado de teste que importa. (Usado
   em 21/10/2026 para recriar o volume limpo durante a F1.)
8. **Bind mount de arquivo do `H:\Meu Drive` não funciona** (o Docker cria um
   diretório vazio no lugar do arquivo). Por isso a normalização do
   `postgis_tiger_geocoder` foi feita **na migração**, e não por init script.
9. **Geometria inválida nos arquivos do IDEFLOR.** Varias features tîm
   auto-interseção; `ST_Intersection` lça `TopologyException` com a geometria crua.
   A geometria é gravada já saneada (`ST_MakeValid`) na carga. O **join espacial roda
   em SQL**, não em Python: em Python o mesmo join leva ~3 min (e depende da
   estratégia de reparo); em SQL, a carga completa leva ~28 s.
10. **`ST_MakeValid` custa ~21 s** nas 252 zonas  -  é o custo dominante da carga. Não
   repetir por par de geometria.
11. **MapLibre GL JS 6 é ESM-only e não acha o worker sozinho no Vite.** O `main.js`
    usa `import * as maplibregl` e `setWorkerUrl(workerUrl)` com
    `maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url`. Sem essas duas linhas o
    worker vira 404 (`Worker failed to load`) e o mapa abre cinza, sem erro de build.
    O worker é emitido como asset (`maplibre-gl-worker-*.js`) no `dist/`.
