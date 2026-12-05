# F05 · pwa-offline-sync

**Plataformas:** MOB · BE  **Semana:** 3  **Estado:** T1–T6 hechas; probado en un teléfono real conectado por USB

## Resultado esperado
Registrar servicios sin internet y sincronizarlos sin crear duplicados.
**Métrica:** 0 duplicados en las pruebas de pérdida de red (antes y después de enviar, doble reintento, reinicio del teléfono).

## Alcance
- Dentro: Service Worker, IndexedDB, UUID por operación, estados `pendiente → enviada → confirmada / requiere revisión`, reintento con clave de idempotencia, conflictos visibles (precio cambiado, descuento no autorizado).
- Fuera: aprobar liquidaciones, cambiar reglas y cierres finales (se hacen en línea en el MVP).

## Requisitos cubiertos
RF-10, RF-11 · RN-01 · HU-02 · CP-03, CP-04

## Tareas
- [x] **F05-T1 [BE]** El API acepta `PWA_OFFLINE`, mantiene la fecha del servicio, valida las mismas reglas de la venta en línea y reusa la restricción `UNIQUE (salon_id, uuid_cliente)`. La PWA conserva el UUID y el cuerpo en cada reintento.
- [x] **F05-T2 [BE]** El API detecta cambios de precio, incluso cuando coinciden los totales, y devuelve 409 sin confirmar la venta. También conserva las validaciones de descuentos. La PWA muestra la causa en «Requiere revisión». La incidencia se guarda en el servidor (decisión 10 cerrada) y la administradora la ve en `/web/ventas`.
- [x] **F05-T3 [MOB]** IndexedDB conserva la cola y el catálogo mínimo por salón y cuenta. El Service Worker carga la aplicación sin red después de la primera visita en línea. CP-04 verificado en Chromium.
- [x] **F05-T4 [MOB]** Sincronizador con reintentos espaciados y envío automático al recuperar conexión con sesión válida. Tras revocar o perder la sesión, se continúa al ingresar con la misma cuenta. Si se pierde la respuesta, el API devuelve la venta original.
- [x] **F05-T5 [MOB]** La PWA indica pendiente, envío en curso, confirmada o requiere revisión. Los estados y el aviso de falta de confirmación reflejan el resultado real. La revisión vuelve a enviar el cuerpo original tras intervención de la usuaria.
- [x] **F05-T6 [TRANS]** Ejecutado en Chromium con emulación móvil: guardar sin red, recargar sin red, reconectar, perder la respuesta y repetir con el mismo UUID. **Teléfono físico (2026-12-05):** modo avión y reinicio comprobados.

## Dependencias
F01. Comparte el endpoint de ventas.

## Evidencia
UI (parcial, `feat/f05-ui-offline-estados`): `pnpm test` 74 pruebas en verde. Sin conexión: la barra dice «Sin conexión · 3 pendientes»; guardar un servicio lo deja «Pendiente» con su importe (Bs 120,00) y la pantalla avisa que se enviará al volver la conexión; con conexión se confirma al instante; reintentar sin conexión no pierde nada; un registro en revisión espera la confirmación del importe; el mismo id no se encola dos veces. `pnpm lint` y `pnpm build` sin errores. **No verificado:** Service Worker real, persistencia entre recargas, reinicio del teléfono ni modo avión (F05-T6); el estado de conexión se simula con eventos `online`/`offline` y un conmutador solo de desarrollo. No se inspeccionó visualmente.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

Origen offline (`feat/f05-t1-origen-offline`): 8 pruebas nuevas en `sales/tests/test_offline.py` (origen por defecto, `PWA_OFFLINE`, rechazo de `IMPORTACION`, CP-03, reintento con cuerpo distinto, fecha de ayer, mismas validaciones, listado); suite del backend 216 pruebas OK. No verificado: con un cliente real (no existe todavía) ni con red cortada de verdad.

**Integración (2026-11-30).** Pasaron 137 pruebas web, lint y compilación, más 84 pruebas de ventas e identidad contra PostgreSQL 17. Chromium con la compilación de producción guardó una venta sin red, la recuperó tras recargar y bloqueó las rutas financieras con la sesión local. Al volver a ingresar, se perdió la primera respuesta (201) y el reintento entregó 200 con el mismo cuerpo, fecha y UUID. Una segunda venta con precio cambiado recibió 409, permaneció en revisión local y no apareció como confirmada. La caché del Service Worker solo contenía archivos de la aplicación. Una prueba con perfil persistente cerró Chromium sin red, lo reabrió y recuperó el envío al iniciar sesión.

2026-12-05 (`feat/f05-conflictos-servidor`): RED y GREEN en API y web; la sección no se vio en el navegador (la demo no tiene rechazos).

Teléfono físico (2026-12-05): Samsung SM-S906E, Android 16, Chrome 158, compilación de producción. En modo avión y sin el puente USB: se guardó una venta, sobrevivió a recargar y a cerrar Chrome; otra sobrevivió al reinicio del teléfono y la app abrió sin red. Al volver la conexión e ingresar, ambas quedaron confirmadas: 2 ventas `PWA_OFFLINE` con 2 UUID distintos en el servidor. Límites: el teléfono llegaba al servidor por `adb reverse` (localhost), no por red inalámbrica ni HTTPS; tras un cierre completo se necesita conexión para ingresar antes de registrar; no se verificó la app instalada como aplicación independiente.

## Siguiente paso
Publicar la web con HTTPS (o definir cómo llegará el teléfono al servidor en la feria) y repetir la prueba así.
