#!/usr/bin/env bash
# Restaura un respaldo en una base desechable y comprueba que quedan datos, triggers, RLS y vistas.
# Uso: scripts/probar_restauracion.sh respaldos/archivo.dump
set -euo pipefail
cd "$(dirname "$0")/.."
archivo="${1:?indique el archivo de respaldo}"
base="${POSTGRES_DB:-lushbeauty}"
prueba="restauracion_prueba"

psql_en() { docker compose exec -T db psql -U postgres -d "$1" -v ON_ERROR_STOP=1 -Atc "$2"; }

resumen() {
  psql_en "$1" "
    SELECT 'triggers=' || count(*) FROM pg_trigger WHERE NOT tgisinternal;
    SELECT 'politicas=' || count(*) FROM pg_policies WHERE schemaname='public';
    SELECT 'tablas_con_rls_forzada=' || count(*) FROM pg_class WHERE relrowsecurity AND relforcerowsecurity;
    SELECT 'vistas=' || count(*) FROM pg_views WHERE schemaname='public';
    SELECT 'restricciones=' || count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace;"
  # Filas por tabla, contadas una a una.
  psql_en "$1" "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1" | while read -r tabla; do
    echo "$tabla=$(psql_en "$1" "SELECT count(*) FROM \"$tabla\"" </dev/null)"
  done
}

limpiar() { psql_en postgres "DROP DATABASE IF EXISTS $prueba WITH (FORCE)" >/dev/null; }
trap limpiar EXIT
limpiar
dueno="$(psql_en postgres "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname='$base'")"
psql_en postgres "CREATE DATABASE $prueba OWNER $dueno" >/dev/null
docker compose exec -T db pg_restore -U postgres -d "$prueba" --exit-on-error < "$archivo"

if diff <(resumen "$base") <(resumen "$prueba"); then
  resumen "$prueba" | sed -n '1,5p'
  # No basta con que existan: se comprueba que actúan.
  visibles="$(psql_en "$prueba" "SET ROLE \"$dueno\"; SELECT count(*) FROM usuario" | tail -1)"
  [ "$visibles" = 0 ] || { echo "La RLS no filtra: sin salón se ven $visibles usuarios." >&2; exit 1; }
  if psql_en "$prueba" "BEGIN; DELETE FROM auditoria; ROLLBACK;" >/dev/null 2>&1; then
    echo "El trigger de la bitácora no impidió borrarla." >&2; exit 1
  fi
  echo "Comprobado: sin salón no se ve ningún usuario y la bitácora no se deja borrar."
  echo "RESTAURACIÓN CORRECTA: coincide con $base en objetos de seguridad y filas por tabla."
else
  echo "LA RESTAURACIÓN NO COINCIDE con $base (si hubo escrituras después del respaldo, repítalo)." >&2
  exit 1
fi
