# Deploy em servidor Linux (MVP)

> Guia para colocar o NGEO em um servidor Linux local de apresentação.
> Vale para **um host** com Docker, Python 3.12, Node 20 e nginx.
> Não é deploy de internet: o painel ainda não tem autenticação (issue #28).
> Decisões de escopo: D-005 (tokens locais), D-011 (instrumento, não instrução).

## 1. Desenho

```text
navegador (LAN)
      │  :80
      ▼
   nginx  ── /            → /srv/ngeo/app/frontend/dist
      │    └─ /api/       → 127.0.0.1:8000 (uvicorn)
      │
      ├── API FastAPI (host, systemd) em 127.0.0.1:8020
      │        │
      │        └── 127.0.0.1:5433 → PostGIS   (Docker)
      │
      └── Redis (Docker, 127.0.0.1:6379)  [só necessário para Celery/beat]

pipeline/seed: rodam na host, contra 127.0.0.1:5433
```

**O que é container hoje:** apenas `db` (PostGIS) e `redis`. O `docker-compose.yml`
declara isso explicitamente e não existe Dockerfile da API nem do frontend. Para o MVP,
manter API e frontend na host é mais simples e reduz falhas antes da apresentação.

Se depois quiser tudo em Docker, é uma tarefa separada: Dockerfile da API, build
multi-stage do frontend com nginx e serviços `api`/`web`/`worker`/`beat`.

## 2. Pré-requisitos

| Item | Versão / observação |
| :--- | :--- |
| SO | Ubuntu 22.04/24.04 ou Debian 12 (ajuste os comandos se for RHEL) |
| Docker | Engine + plugin `docker compose` |
| Python | 3.12 + `venv` |
| Node | 20 LTS + npm |
| nginx | 1.24+ |
| Rede | porta 80 liberada na LAN; 8000/5433/6379 só em loopback |
| Disco | ~2 GB para assets + banco; 4 GB de RAM é confortável |

```bash
sudo apt update
sudo apt install -y git python3.12 python3.12-venv python3-pip nginx
# Docker: siga o repositório oficial; confirme com:
docker compose version
node --version   # 20.x
```

## 3. Layout

```text
/srv/ngeo/
├── app/                 # clone do repo
│   ├── .env             # NÃO versionado, chmod 600
│   ├── .venv/
│   └── frontend/dist/   # gerado por npm run build
├── assets/              # 4 GeoJSON de referência
└── backups/             # pg_dump (fora do git)
```

```bash
sudo adduser --system --group --home /srv/ngeo --shell /bin/bash ngeo
sudo mkdir -p /srv/ngeo/{app,assets,backups}
sudo chown -R ngeo:ngeo /srv/ngeo
sudo chmod 755 /srv/ngeo
sudo usermod -aG docker ngeo      # encerre e abra a sessão do ngeo depois disso
```

## 4. Código e dependências

```bash
sudo -u ngeo git clone <URL_DO_REPO> /srv/ngeo/app
cd /srv/ngeo/app

sudo -u ngeo python3.12 -m venv .venv
sudo -u ngeo .venv/bin/pip install --upgrade pip
sudo -u ngeo .venv/bin/pip install -e ".[dev]"
```

O extra `[dev]` traz pytest/httpx; é útil para rodar a verificação no servidor.
Se preferir mínimo: `pip install .`.

## 5. Arquivos de referência (gitignored)

Copie do seu Windows para `/srv/ngeo/assets/`:

| Arquivo | Origem | Tamanho aprox. |
| :--- | :--- | ---: |
| `shapes_de_todas_as_unidades_com_gerencia.geojson` | `data/` | 6,9 MB |
| `zoneamentos_ucs_estaduais.geojson` | `visualizador/data/` | 23,6 MB |
| `estado.geojson` | `visualizador/data/` | 0,85 MB |
| `municipios.geojson` | `visualizador/data/` | 7,7 MB |

```powershell
# no Windows (PowerShell)
scp data\shapes_de_todas_as_unidades_com_gerencia.geojson ngeo@SERVIDOR:/srv/ngeo/assets/
scp "H:\Meu Drive\DEV\visualizador\data\zoneamentos_ucs_estaduais.geojson" ngeo@SERVIDOR:/srv/ngeo/assets/
scp "H:\Meu Drive\DEV\visualizador\data\estado.geojson" ngeo@SERVIDOR:/srv/ngeo/assets/
scp "H:\Meu Drive\DEV\visualizador\data\municipios.geojson" ngeo@SERVIDOR:/srv/ngeo/assets/
```

O `backend/artifacts/frente_a_model_card.json` é **versionado** e já vem no clone.
O `backend/artifacts/model_v2.joblib` existe apenas na sua máquina de pesquisa; a API
**não o consome** (o risco/SHAP vem do model card). Não precisa copiar.

### 5.1 Lista única de cópia via SSH

| Arquivo local | Destino no servidor | Observação |
| :--- | :--- | :--- |
| `.env.linux` | `/srv/ngeo/app/.env` | já em formato Linux; contém segredos, **gitignored** |
| `data/shapes_de_todas_as_unidades_com_gerencia.geojson` | `/srv/ngeo/assets/` | 6,9 MB |
| `zoneamentos_ucs_estaduais.geojson` | `/srv/ngeo/assets/` | 23,6 MB |
| `estado.geojson` | `/srv/ngeo/assets/` | 0,85 MB |
| `municipios.geojson` | `/srv/ngeo/assets/` | 7,7 MB |
| `alerta_fogo.dump` | `/srv/ngeo/backups/` | gerado em §7.2; opcional se for semear do zero |
| `secrets/` | `/srv/ngeo/secrets/` | só se usar GEE/Sentinel |

```powershell
# no Windows, na raiz do repo
$S = "ngeo@IP_DO_SERVIDOR"

scp .env.linux "${S}:/srv/ngeo/app/.env"

scp data\shapes_de_todas_as_unidades_com_gerencia.geojson "${S}:/srv/ngeo/assets/"
scp "H:\Meu Drive\DEV\visualizador\data\zoneamentos_ucs_estaduais.geojson" "${S}:/srv/ngeo/assets/"
scp "H:\Meu Drive\DEV\visualizador\data\estado.geojson" "${S}:/srv/ngeo/assets/"
scp "H:\Meu Drive\DEV\visualizador\data\municipios.geojson" "${S}:/srv/ngeo/assets/"

# depois de gerar o dump (seção 7.2)
scp alerta_fogo.dump "${S}:/srv/ngeo/backups/"
```

No servidor:

```bash
chmod 600 /srv/ngeo/app/.env
```

O `.env.linux` é ignorado pelo git (`.env.linux` no `.gitignore`). Ele já está com
`DATABASE_URL` em `:5433`, `REFERENCIA_*` em `/srv/ngeo/assets/` e `DEBUG=false`.
Só ajuste `PUBLIC_BASE_URL` para o IP/nome real depois do scp.

## 6. `.env`

O `.env` do servidor é o `.env.linux` copiado acima. Se preferir criar do zero:

```bash
cd /srv/ngeo/app
sudo -u ngeo cp .env.example .env
sudo -u ngeo chmod 600 .env
sudo -u ngeo nano .env
```

Valores que **precisam** mudar:

```dotenv
DATABASE_URL=postgresql+psycopg2://postgres:SENHA_FORTE@127.0.0.1:5433/alerta_fogo
POSTGRES_PORT=5433
REDIS_URL=redis://127.0.0.1:6379/0

REFERENCIA_UCS=/srv/ngeo/assets/shapes_de_todas_as_unidades_com_gerencia.geojson
REFERENCIA_ZONAS=/srv/ngeo/assets/zoneamentos_ucs_estaduais.geojson
REFERENCIA_ESTADO=/srv/ngeo/assets/estado.geojson
REFERENCIA_MUNICIPIOS=/srv/ngeo/assets/municipios.geojson

DEBUG=false
PUBLIC_BASE_URL=http://IP_OU_NOME_DO_SERVIDOR
```

> **Pegadinha real do `.env` atual:** no Windows, `DATABASE_URL` aponta para `:5432`
> enquanto `POSTGRES_PORT=5433`. Isso não é um problema do banco  -  é o **banco de
> trabalho** (PostgreSQL 18 nativo, com dados) convivendo com a **porta do compose**
> (5433), que é outro banco, hoje parado/vazio. No servidor, isso vira dois bancos
> diferentes se você não migrar os dados (seção 7.1). O `preparar_servidor.py` acusa a
> divergência justamente para você decidir qual é qual.
>
> O health agora lê host/porta/banco da própria `DATABASE_URL`, então ele não mente mais
> quando `POSTGRES_PORT` diverge.

> **Caminhos absolutos Linux.** `H:\Meu Drive\...` e `data/` não existem no clone do
> servidor (são gitignored). O `seed_all.py` falha com "arquivo não encontrado" antes de
> qualquer escrita. A origem é conhecida: `data/shapes_de_todas_as_unidades_com_gerencia.geojson`
> (29 UCs) e os três arquivos do `visualizador/data/`. Copie e aponte `REFERENCIA_*` para
> `/srv/ngeo/assets/` (seção 5).

### 6.1 O script de caminhos

`scripts/preparar_servidor.py` valida e corrige isso **sem reescrever o `.env` a cada pull**:

```bash
# só valida (bom para rodar depois de git pull / antes de reiniciar)
sudo -u ngeo .venv/bin/python scripts/preparar_servidor.py --check

# corrige caminhos e alinha a porta do banco (faz backup .env.bak-...)
sudo -u ngeo .venv/bin/python scripts/preparar_servidor.py \
  --fix --assets /srv/ngeo/assets --db-port 5433

# valida também a conexão com o PostGIS e a versão do Alembic
sudo -u ngeo .venv/bin/python scripts/preparar_servidor.py --check --require-db
```

O que ele checa:

- `REFERENCIA_*` absolutos, existentes e não vazios;
- `DATABASE_URL` no formato certo e com a mesma porta de `POSTGRES_PORT`;
- `DEBUG=true` (aviso), `REDIS_URL` ausente, chaves obrigatórias novas do `.env.example`;
- permissão frouxa do `.env` (no Linux);
- existência do model card da Frente A.

**Por que não corrigir em todo pull?** O `.env` é gitignored: `git pull` não o toca.
Um rewriter automático no `systemd` ou no deploy é risco de sobrescrever segredo. O
padrão certo é: `--fix` uma vez (ou quando mover os assets) e `--check` depois de cada
pull. Se quiser falhar cedo, use `ExecStartPre=... --check` na unit.

## 7. Banco e Redis

```bash
cd /srv/ngeo/app
# no servidor, use a mesma major do banco de trabalho (PostgreSQL 18)
sudo -u ngeo docker compose -f docker-compose.yml -f deploy/docker-compose.server.yml up -d db redis
sudo -u ngeo docker compose ps
# aguarde db (healthy)
```

O compose publica as portas **só em 127.0.0.1**. Não altere para `0.0.0.0`.

> **PostgreSQL 18 mudou o layout do volume.** A imagem `postgis/postgis:18-3.6` aborta se
> o volume for montado em `/var/lib/postgresql/data` (como no compose base, feito para a
> 16). O override já corrige com `volumes: !override` apontando para
> `/var/lib/postgresql` — o cluster fica em `18/docker`. Se você subir a 18 **sem** o
> override e o volume nascer vazio, remova o volume antes de repetir:
> `docker compose ... down && docker volume rm ngeo-alerta_pgdata`.

> No servidor, use **sempre** as duas flags (`-f docker-compose.yml -f deploy/docker-compose.server.yml`),
> senão um `up` futuro volta para a imagem 16 e pode conflitar com o volume 18. Um alias ajuda:
> `alias ngeo-compose='docker compose -f docker-compose.yml -f deploy/docker-compose.server.yml'`.

> Defina `POSTGRES_PASSWORD` **antes** do primeiro `up`. Se mudar depois, o volume
> `pgdata` mantém a senha antiga; será preciso `ALTER USER postgres PASSWORD ...`
> dentro do container.

```bash
# schema
sudo -u ngeo .venv/bin/alembic -c backend/alembic.ini upgrade head

# referência: 9 gerências, 29 UCs, 252 zonas
sudo -u ngeo .venv/bin/python scripts/seed_all.py
```

Espere ~30 s. O seed falha se as geometrias não baterem (issue #21). As 9 zonas
divergentes (#38) entram com `uc_id` nulo por desenho.

```bash
curl -s http://127.0.0.1:8000/api/health   # só depois de subir a API (passo 9)
```

### 7.1 Seu banco de trabalho vs banco do compose

O banco em que você trabalha hoje é o **PostgreSQL 18 nativo na 5432**, não o container.
Na máquina de desenvolvimento ele tem:

```text
gerencias_regionais 9 · ucs 29 · ucs_zonas 252
focos 11.998 · eventos_fogo 272 · alertas 279
alembic 20261117_0002
```

O compose publica outro banco em **5433** (`POSTGRES_PORT`), com volume próprio. Ele
está parado/vazio. Se no servidor você subir o compose e rodar só `seed_all.py`, terá
as 29 UCs e 252 zonas, mas **nenhum foco e nenhum alerta**  -  a fila da demo nasce vazia.

### 7.2 Migrar os dados (recomendado para a demo)

O dump precisa sair do PostgreSQL 18 e entrar em um PostgreSQL 18 (por isso o override
`deploy/docker-compose.server.yml` usa `postgis/postgis:18-3.6`; o compose padrão é 16).

No Windows:

```powershell
$env:PGPASSWORD = "SUA_SENHA"
& "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe" `
  -h 127.0.0.1 -p 5432 -U postgres -d alerta_fogo `
  -Fc --no-owner --no-privileges -f alerta_fogo.dump

scp alerta_fogo.dump ngeo@SERVIDOR:/srv/ngeo/backups/
```

No servidor, com o container já healthy:

```bash
docker cp /srv/ngeo/backups/alerta_fogo.dump ngeo-postgis:/tmp/alerta_fogo.dump
docker exec -i ngeo-postgis pg_restore \
  -U postgres -d alerta_fogo --no-owner --no-privileges /tmp/alerta_fogo.dump

# confira os mesmos números
docker exec -it ngeo-postgis psql -U postgres -d alerta_fogo -c "
  select
    (select count(*) from ucs) as ucs,
    (select count(*) from ucs_zonas) as zonas,
    (select count(*) from focos) as focos,
    (select count(*) from alertas) as alertas,
    (select version_num from alembic_version) as alembic;"
```

Depois do restore, **não rode `seed_all.py` de novo** (a carga já veio no dump). Rode
`alembic upgrade head` apenas para confirmar que está no head. Se o restore reclamar de
extensão `postgis` já existente, o dump continua; valide as contagens acima.

Se preferir não migrar, o caminho é subir o PostGIS nativo 18 no Linux e restaurar nele;
o resto do guia (API, nginx, systemd) não muda.


## 8. Pipeline de focos

```bash
sudo -u ngeo .venv/bin/python scripts/run_pipeline.py
```

- Coleta FIRMS (VIIRS/MODIS) e INPE, consolida, aplica regras e grava alertas.
- **Não coleta GOES** (`incluir_goes=False` no script). Para o MVP, FIRMS+INPE bastam;
  se o discurso depender de "10 min do GOES", rode o pipeline com GOES ou use o Celery.
- `--limpar` apaga o recorte anterior; **não use** sem querer.
- Rode na manhã da apresentação para os badges de "recente" fazerem sentido.

## 9. API com systemd

O unit já está versionado em [`deploy/ngeo-api.service`](deploy/ngeo-api.service). Ele
escuta **127.0.0.1:8020**: a porta 8000 do servidor pertence ao Ver-o-CAR
(`verocar-api`). Não é visível na LAN nem no túnel; quem expõe é o nginx.

```bash
sudo install -o root -g root -m 644 /srv/ngeo/app/deploy/ngeo-api.service \
  /etc/systemd/system/ngeo-api.service
sudo systemctl daemon-reload
sudo systemctl enable --now ngeo-api
sudo systemctl status ngeo-api --no-pager
curl -s http://127.0.0.1:8020/api/health
```

O unit usa `Restart=always`, `RestartSec=3` e `StartLimitIntervalSec=0` (nunca desiste),
com `After=docker.service` para esperar o PostGIS. O `ExecStartPre` roda
`preparar_servidor.py --check` com `-` na frente: registra problema no journal sem
impedir a subida.

Um worker é suficiente para o MVP. Múltiplos workers não compartilham cache em memória;
não é necessário e só aumenta consumo.

### 9.1 Pipeline de focos agendado

```bash
sudo install -o root -g root -m 644 /srv/ngeo/app/deploy/ngeo-pipeline.{service,timer} \
  /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ngeo-pipeline.timer
systemd-analyze calendar hourly   # confere a agenda
sudo systemctl start ngeo-pipeline   # roda uma vez agora
journalctl -u ngeo-pipeline -f
```

`deploy/ngeo-pipeline.timer` dispara o `scripts/run_pipeline.py` **de hora em hora**
(`Persistent=true` recupera execução perdida após queda de energia; `Nice=10` evita
disputa com a API e com os outros apps). Uma execução completa leva ~6-10 min
(INPE traz ~8 mil leituras por rodada).

Alternativa: o worker Celery com Beat de 5 min (`ngeo.workers.celery_app`) existe e usa
o Redis. Não foi ativado porque uma coleta leva mais que 5 min: com `concurrency=1` a
fila cresce sem parar. Se quiser Celery, use `--concurrency=2` e agenda ≥ 15 min.

## 10. Frontend e nginx

```bash
cd /srv/ngeo/app/frontend
sudo -u ngeo npm ci
sudo -u ngeo npm run build          # gera dist/
sudo chmod -R a+rX /srv/ngeo/app/frontend/dist
```

`/etc/nginx/conf.d/ngeo.conf` (versionado em [`deploy/nginx-ngeo.conf`](deploy/nginx-ngeo.conf)):

```bash
sudo install -o root -g root -m 644 /srv/ngeo/app/deploy/nginx-ngeo.conf /etc/nginx/conf.d/ngeo.conf
sudo rm -f /etc/nginx/sites-enabled/default    # senão dois default_server na 80
sudo nginx -t && sudo systemctl restart nginx
```

O arquivo publicado:

```nginx
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    root /srv/ngeo/app/frontend/dist;
    index index.html;

    gzip on;
    gzip_min_length 1024;
    gzip_types text/css application/javascript application/json image/svg+xml;

    location /api/ {
        proxy_pass http://127.0.0.1:8020;    # API do NGEO (8000 é do Ver-o-CAR)
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    location / { try_files $uri $uri/ =404; }

    location ~* \.(?:js|css|woff2|woff|svg|png|webp)$ {
        expires 7d;
        add_header Cache-Control "public, max-age=604800";
        try_files $uri =404;
    }
}
```

O nginx roda como `www-data`: `/srv/ngeo` é 755 e o `dist/` recebe `chmod -R a+rX`
(§10). Acesse `http://IP_DO_SERVIDOR/` e `http://IP_DO_SERVIDOR/docs.html`.

**CORS:** com nginx, frontend e `/api` são a mesma origem; a lista de origens da API
(`localhost:5173/5174`) não entra no caminho. Se abrir o Vite dev de outra máquina,
o navegador vai bloquear  -  não faça isso na apresentação.

## 11. Firewall

```bash
sudo ufw allow 80/tcp
sudo ufw deny 8000/tcp
sudo ufw deny 5433/tcp
sudo ufw deny 6379/tcp
sudo ufw enable
```

O compose já publica 5433/6379 só em loopback; o ufw é a segunda barreira.
**Não exponha este painel à internet**: não há autenticação (#28).

## 11.1 Túnel público com link fixo (opcional)

O painel pode sair pela mesma infraestrutura dos outros apps (`subir-dockers-ngrok`):
Cloudflare Quick Tunnel → Worker `router-apps` → `/alerta-fogo`. A chave no KV é
**`alerta-fogo`** (não `ngeo`, que é o nome do núcleo de geotecnologias).

O unit [`deploy/ngeo-tunnel.service`](deploy/ngeo-tunnel.service) executa
`/usr/local/bin/ngeo-tunnel.sh`, que:

1. sobe `cloudflared tunnel --url http://localhost:80`;
2. captura a URL `*.trycloudflare.com` e grava a chave `alerta-fogo` no KV pelo
   `scripts/atualizar_kv.sh` do repo vizinho (`POST /sync`);
3. fica em primeiro plano, então o systemd reinicia o túnel se o `cloudflared` cair e o
   script re-sincroniza a URL nova (`Restart=always`, `StartLimitIntervalSec=0`).

```bash
sudo install -o root -g root -m 755 /srv/ngeo/app/deploy/ngeo-tunnel.sh /usr/local/bin/ngeo-tunnel.sh
sudo install -o root -g root -m 644 /srv/ngeo/app/deploy/ngeo-tunnel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ngeo-tunnel
curl -sI https://router-apps.samuelsantosambiental.workers.dev/alerta-fogo | head -1   # 307
```

Por que não colocar a porta 80 no `subir_tuneis_cloudflare.sh`: aquele script faz
`killall cloudflared` e sobe os túneis sem supervisor. Um unit systemd próprio mantém o
link do NGEO de pé entre reinícios e não interfere nos outros apps. O hub em `/` e o
portal em `/portal/alerta-fogo` aparecem sozinhos, porque o Worker lista as chaves do KV.

**Segurança:** túnel público + painel sem autenticação = qualquer pessoa com o link entra.
Use só em demonstração; desligue com `systemctl disable --now ngeo-tunnel` fora dela.

## 12. Atualização depois de `git pull`

```bash
cd /srv/ngeo/app
sudo -u ngeo git pull --ff-only

# se mudaram dependências Python
sudo -u ngeo .venv/bin/pip install -e ".[dev]"

# se mudou schema
sudo -u ngeo .venv/bin/alembic -c backend/alembic.ini upgrade head

# caminhos/segredos: valida, não reescreve
sudo -u ngeo .venv/bin/python scripts/preparar_servidor.py --check --require-db

# se mudou frontend
cd frontend && sudo -u ngeo npm ci && sudo -u ngeo npm run build && cd ..

sudo systemctl restart ngeo-api
```

O `.env` não é versionado, então o pull **não** altera caminhos. Se um novo asset for
adicionado ao projeto, copie-o para `/srv/ngeo/assets` e rode `--fix` de novo. Se uma
chave nova aparecer no `.env.example`, o `--check` avisa.

### 12.1 Atualizar sem `git pull` (repo privado, deploy keys desabilitadas)

O servidor não tem credencial do GitHub: o repositório é privado e a organização
**bloqueia deploy keys** (`Deploy keys are disabled for this repository`). O caminho que
funciona é levar um *bundle* do repo de desenvolvimento:

```powershell
# no Windows, na raiz do repo (após commit/push)
git bundle create "$env:TEMP\ngeo.bundle" --all
scp "$env:TEMP\ngeo.bundle" ngeo-srv:/tmp/ngeo.bundle
```

```bash
# no servidor
sudo chown ngeo:ngeo /tmp/ngeo.bundle
sudo -u ngeo git -C /srv/ngeo/app fetch /tmp/ngeo.bundle 'refs/heads/*:refs/remotes/origin/*'
sudo -u ngeo git -C /srv/ngeo/app reset --hard origin/main
```

O `.env` e o `secrets/` ficam intocados (gitignored). Depois disso, rode a verificação de
§12 (`pip install -e .`, `alembic upgrade head`, `preparar_servidor.py --check`,
`npm run build` e `systemctl restart ngeo-api`).

Se um dia a organização liberar deploy keys, `ssh-keygen` no servidor +
`gh repo deploy-key add` devolve o `git pull` normal.

Pipeline e seed **não** rodam sozinhos no pull; execute quando precisar de dados novos.

## 13. Backup e operação

```bash
# dump lógico (não pare os containers)
docker exec ngeo-postgis pg_dump -U postgres alerta_fogo \
  | gzip > /srv/ngeo/backups/alerta_fogo-$(date +%F-%H%M).sql.gz

# logs
docker compose logs -f db
sudo journalctl -u ngeo-api -f
sudo tail -f /var/log/nginx/error.log
```

Nunca use `docker compose down -v`: apaga o volume `pgdata` (armadilha #7 do BUILD).
Para parar sem perder: `docker compose down` (sem `-v`).

## 14. Problemas comuns

| Sintoma | Causa provável | Correção |
| :--- | :--- | :--- |
| `/api/health` 503 | PostGIS fora ou porta divergente | `docker compose ps`; alinhe `DATABASE_URL` e `POSTGRES_PORT` |
| 502 no nginx | API parada ou em outra porta | `systemctl status ngeo-api`; `curl 127.0.0.1:8020/api/health` |
| PostGIS em `Restarting (1)` | volume 18 montado em `/var/lib/postgresql/data` | usar o override; `volumes: !override` em `/var/lib/postgresql` |
| `seed_all` "arquivo não encontrado" | `REFERENCIA_*` com caminho Windows/ausente | `preparar_servidor.py --fix --assets /srv/ngeo/assets` |
| Mapa sem tiles | navegador do cliente sem internet | testar em máquina com rede; fallback é o contorno do Pará |
| Fila vazia | pipeline não rodou, ou servidor subiu só com seed | restaurar o dump da 5432 ou rodar `run_pipeline.py`; conferir `horas` no HUD |
| CORS no console | abriu o Vite dev de outra máquina | usar nginx em `:80` |
| SHAP vazio em uma UC | model card sem `local_por_uc` | conferir `backend/artifacts/frente_a_model_card.json` |
| `docker compose` não sobe | porta 5433/6379 ocupada | mudar `POSTGRES_PORT`/`REDIS_PORT` e alinhar o `.env` |

## 15. Checklist da apresentação

- [ ] `docker compose ps` com `db` e `redis` healthy.
- [ ] `alembic_version` no head; carga com 9 gerências, 29 UCs e 252 zonas.
- [ ] Se for demo com dados: dump da 5432 restaurado no container 18 (focos 11.998, alertas 279).
- [ ] `run_pipeline.py` rodado na manhã; fila com alertas e badges recentes.
- [ ] `/api/health` com `status: ok` e contagens > 0.
- [ ] HUD aberto por `http://IP/`: fila, filtros, mapa, legenda, timeline.
- [ ] Tema claro/escuro e largura de 390 px testados.
- [ ] Nota em `/docs.html` e impressão A4 (Ctrl+P) sem sidebar/botões.
- [ ] Testado de outra máquina da LAN, não só no servidor.
- [ ] `.env` com `chmod 600`; portas 5433/6379/8000 fechadas para a LAN.
- [ ] Backup do banco feito antes da demo.

## 16. Limites conhecidos

- Sem autenticação (#28): apenas LAN institucional.
- Sem TLS: se precisar de HTTPS, coloque Caddy/nginx com certificado na frente.
- Um host, sem HA nem monitoramento; suficiente para o MVP.
- `docker-compose.yml` é infra local de desenvolvimento; o desenho acima é o mínimo
  para a apresentação, não um deploy de produção.

## 17. Estado do servidor `172.16.0.58` (implantado em 23/11/2026)

Servidor Ubuntu 24.04.5 (4 vCPU, 7,8 GB, 221 GB livres) que já hospeda LT500 (`:5000`),
Ver-o-CAR (`:8000`, Evolution `:8080`) e SINFAM (`:8001`). O NGEO entrou **sem tocar**
nesses apps.

| Item | Valor |
| :--- | :--- |
| SSH | `ssh ngeo-srv` (alias no `~/.ssh/config` do Windows → `ideflorngeo@172.16.0.58`, chave `id_ed25519_samuel`) |
| Código | `/srv/ngeo/app` (usuário de serviço `ngeo`, clone de bundle; ver §12.1) |
| Assets | `/srv/ngeo/assets/` (4 GeoJSON) |
| Segredos | `/srv/ngeo/secrets/gee_credentials.json`, `/srv/ngeo/app/secrets/firms_api_key.txt`, `/srv/ngeo/app/.env` (600) |
| Banco | container `ngeo-postgis` (`postgis:18-3.6`) em `127.0.0.1:5433`, dados restaurados do dump local |
| Redis | container `ngeo-redis` em `127.0.0.1:6379` |
| API | `ngeo-api.service` → `127.0.0.1:8020` |
| Web | `nginx` na `:80` (LAN e túnel), `dist/` em `/srv/ngeo/app/frontend/dist` |
| Pipeline | `ngeo-pipeline.timer` (de hora em hora) |
| Túnel | `ngeo-tunnel.service` → `https://router-apps.samuelsantosambiental.workers.dev/alerta-fogo` e `/portal/alerta-fogo` (`ngeo` é o núcleo, não o app) |
| Backup | `/srv/ngeo/backups/alerta_fogo.dump` (cópia do banco de trabalho) |

Serviços habilitados no boot: `nginx`, `ngeo-api`, `ngeo-tunnel`, `ngeo-pipeline.timer`;
os containers `ngeo-postgis`/`ngeo-redis` usam `restart: unless-stopped` (o Docker os
sobe junto com a máquina). A ordem é garantida por `After=`/`Wants=` nos units, e todos
usam `Restart=always` + `StartLimitIntervalSec=0`: queda de processo ou de energia não
exige intervenção.

Verificação rápida depois de qualquer reboot:

```bash
systemctl is-active nginx ngeo-api ngeo-tunnel ngeo-pipeline.timer
docker ps --filter name=ngeo- --format '{{.Names}} {{.Status}}'
curl -s http://127.0.0.1:8020/api/health | head -c 200
curl -sI https://router-apps.samuelsantosambiental.workers.dev/alerta-fogo | head -1
```

**Reboot completo testado em 23/11/2026.** Depois de `systemctl reboot`, com 1 minuto de
uptime: os quatro units `active`, `ngeo-postgis`/`ngeo-redis` healthy, `/api/health` com
`status: ok` e os 31.493 focos, nginx em `200`, túnel com URL nova já sincronizada
(`/alerta-fogo` → `200`) e os três apps vizinhos (LT500, Ver-o-CAR, SINFAM) de volta nas
mesmas portas.
