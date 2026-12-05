#!/usr/bin/env bash
# Respaldo completo de la base (F14-T3). Uso: scripts/respaldar.sh [carpeta]
# Se hace con el superusuario: la RLS forzada impediría a la aplicación volcar sus propias filas.
# El archivo contiene datos del salón: guárdelo cifrado y fuera del repositorio.
set -euo pipefail
cd "$(dirname "$0")/.."
carpeta="${1:-respaldos}"
base="${POSTGRES_DB:-lushbeauty}"
mkdir -p "$carpeta"
archivo="$carpeta/${base}-$(date +%Y%m%d-%H%M%S).dump"
umask 077
docker compose exec -T db pg_dump -U postgres -d "$base" --format=custom > "$archivo"
echo "$archivo"
