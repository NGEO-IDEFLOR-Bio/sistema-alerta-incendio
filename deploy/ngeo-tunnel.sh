#!/bin/bash
# Tunel Cloudflare do NGEO (Quick Tunnel) + sincronizacao do link fixo no Worker.
#
# Responsabilidades:
#   1. subir `cloudflared tunnel --url http://localhost:80` (nginx do NGEO);
#   2. capturar a URL efemera *.trycloudflare.com e gravar a chave `ngeo` no KV
#      do roteador (scripts/atualizar_kv.sh do repo subir-dockers-ngrok);
#   3. manter o processo em primeiro plano para o systemd supervisionar: se o
#      cloudflared cair, o systemd reinicia e o script re-sincroniza a URL nova.
#
# Instalado por DEPLOY.md §§9-10. Complementa (nao substitui) os tuneis dos
# outros apps, que continuam sob o ecossistema.service.

set -u

LOG=/tmp/cf_80.log
SCRIPT_KV=/home/ideflorngeo/projetos/subir-dockers-ngrok/scripts/atualizar_kv.sh

: > "$LOG"
cloudflared tunnel --url http://localhost:80 >>"$LOG" 2>&1 &
CF_PID=$!

URL=""
for _ in $(seq 1 90); do
    URL=$(grep -o 'https://[-a-zA-Z0-9.]*trycloudflare.com' "$LOG" 2>/dev/null | tail -n 1 || true)
    [ -n "$URL" ] && break
    sleep 1
done

if [ -n "$URL" ]; then
    echo "alerta-fogo tunnel: $URL"
    if [ -x "$SCRIPT_KV" ] || [ -f "$SCRIPT_KV" ]; then
        bash "$SCRIPT_KV" "" "" "" "alerta-fogo=$URL" || echo "aviso: falha ao sincronizar o KV"
    fi
else
    echo "aviso: URL do tunel nao publicada (veja $LOG)"
fi

wait "$CF_PID"
