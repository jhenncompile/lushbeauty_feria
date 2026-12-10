#!/usr/bin/env bash
# Instala la app en un Android conectado por USB y le da acceso al API de la laptop.
# Antes: `docker compose up -d` y depuración USB activada en el teléfono.
set -euo pipefail
cd "$(dirname "$0")/../Mobile/lushbeauty"

adb get-state >/dev/null 2>&1 || { echo "No hay ningún teléfono: conéctelo y acepte la depuración USB." >&2; exit 1; }
flutter build apk --release
adb install -r build/app/outputs/flutter-apk/app-release.apk
# El 127.0.0.1:8010 del teléfono pasa a ser el de la laptop. Repetir tras desconectar el cable.
adb reverse tcp:8010 tcp:8010
echo "Listo: abra «Lush Beauty» en el teléfono."
