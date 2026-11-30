# F05 · pwa-offline-sync

**Plataformas:** MOB · BE  **Semana:** 3  **Estado:** T1 y T3–T5 implementadas; detección de conflictos operativa, almacenamiento en el servidor pendiente de la decisión 10; campo físico pendiente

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
- [~] **F05-T2 [BE]** El API detecta cambios de precio, incluso cuando coinciden los totales, y devuelve 409 sin confirmar la venta. También conserva las validaciones de descuentos. La PWA muestra la causa en «Requiere revisión». Queda pendiente guardar la incidencia en el servidor según la decisión 10.
- [x] **F05-T3 [MOB]** IndexedDB conserva la cola y el catálogo mínimo por salón y cuenta. El Service Worker carga la aplicación sin red después de la primera visita en línea. CP-04 verificado en Chromium.
- [x] **F05-T4 [MOB]** Sincronizador con reintentos espaciados y envío automático al recuperar conexión con sesión válida. Tras revocar o perder la sesión, se continúa al ingresar con la misma cuenta. Si se pierde la respuesta, el API devuelve la venta original.
- [x] **F05-T5 [MOB]** La PWA indica pendiente, envío en curso, confirmada o requiere revisión. Los estados y el aviso de falta de confirmación reflejan el resultado real. La revisión vuelve a enviar el cuerpo original tras intervención de la usuaria.
- [~] **F05-T6 [TRANS]** Ejecutado en Chromium con emulación móvil: guardar sin red, recargar sin red, reconectar, perder la respuesta y repetir con el mismo UUID. Pendiente comprobar modo avión y reinicio en teléfono físico.

## Dependencias
F01. Comparte el endpoint de ventas.

## Evidencia
UI (parcial, `feat/f05-ui-offline-estados`): `pnpm test` 74 pruebas en verde. Sin conexión: la barra dice «Sin conexión · 3 pendientes»; guardar un servicio lo deja «Pendiente» con su importe (Bs 120,00) y la pantalla avisa que se enviará al volver la conexión; con conexión se confirma al instante; reintentar sin conexión no pierde nada; un registro en revisión espera la confirmación del importe; el mismo id no se encola dos veces. `pnpm lint` y `pnpm build` sin errores. **No verificado:** Service Worker real, persistencia entre recargas, reinicio del teléfono ni modo avión (F05-T6); el estado de conexión se simula con eventos `online`/`offline` y un conmutador solo de desarrollo. No se inspeccionó visualmente.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

Origen offline (`feat/f05-t1-origen-offline`): 8 pruebas nuevas en `sales/tests/test_offline.py` (origen por defecto, `PWA_OFFLINE`, rechazo de `IMPORTACION`, CP-03, reintento con cuerpo distinto, fecha de ayer, mismas validaciones, listado); suite del backend 216 pruebas OK. No verificado: con un cliente real (no existe todavía) ni con red cortada de verdad.

**Integración (2026-11-30).** Pasaron 137 pruebas web, lint y compilación, más 84 pruebas de ventas e identidad contra PostgreSQL 17. Chromium con la compilación de producción guardó una venta sin red, la recuperó tras recargar y bloqueó las rutas financieras con la sesión local. Al volver a ingresar, se perdió la primera respuesta (201) y el reintento entregó 200 con el mismo cuerpo, fecha y UUID. Una segunda venta con precio cambiado recibió 409, permaneció en revisión local y no apareció como confirmada. La caché del Service Worker solo contenía archivos de la aplicación. Una prueba con perfil persistente cerró Chromium sin red, lo reabrió y recuperó el envío al iniciar sesión.

## Siguiente paso
Confirmar la decisión 10 y completar el almacenamiento de conflictos del lado del servidor. Repetir CP-03/CP-04 en un teléfono físico, con modo avión y reinicio. La especialista debe ingresar en línea al menos una vez para cargar el catálogo y volver a iniciar sesión con la misma cuenta tras un cierre completo del navegador.
