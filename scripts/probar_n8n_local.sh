#!/usr/bin/env bash
# Prueba de los avisos (F13-T4) con n8n y un buzón local (Mailpit): no sale ningún correo real.
# Uso: scripts/probar_n8n_local.sh   (con el stack de desarrollo; levanta db, api, n8n y mailpit)
# Luego: docker compose exec api python manage.py publicar_outbox --una-vez
# Correos atrapados en http://localhost:8025 · editor de n8n en http://localhost:5678
set -euo pipefail
cd "$(dirname "$0")/.."
export N8N_WEBHOOK_URL=http://n8n:5678/webhook/lush-eventos N8N_WEBHOOK_SECRET="${N8N_WEBHOOK_SECRET:-secreto-solo-local}"
docker compose --profile n8n up -d db api n8n mailpit
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
python3 - "$tmp" <<'PY'
import json, sys
tmp = sys.argv[1]
flujo = json.load(open("Backend/lushbeauty/apps/notifications/n8n/avisos.json"))
flujo["id"] = "lushavisos0001"
for nodo in flujo["nodes"]:
    if nodo["type"].endswith("emailSend"):
        nodo["credentials"] = {"smtp": {"id": "lushsmtp00001", "name": "SMTP local"}}
json.dump([flujo], open(f"{tmp}/flujo.json", "w"))
json.dump([{"id": "lushsmtp00001", "name": "SMTP local", "type": "smtp",
            "data": {"host": "mailpit", "port": 1025, "secure": False, "user": "x", "password": "x"}}],
          open(f"{tmp}/cred.json", "w"))
PY
sleep 10
docker compose cp "$tmp/flujo.json" n8n:/tmp/flujo.json
docker compose cp "$tmp/cred.json" n8n:/tmp/cred.json
docker compose exec -T n8n n8n import:credentials --input=/tmp/cred.json
docker compose exec -T n8n n8n import:workflow --input=/tmp/flujo.json
docker compose exec -T n8n n8n publish:workflow --id=lushavisos0001
docker compose restart n8n
echo "Listo. Espere unos segundos y publique: docker compose exec api python manage.py publicar_outbox --una-vez"
