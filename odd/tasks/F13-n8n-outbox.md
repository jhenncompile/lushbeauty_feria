# F13 · n8n-outbox

**Plataformas:** BE · TRANS  **Semana:** 7  **Estado:** T1–T3, T5 y T6 hechas; T4 exportada sin probar en n8n

## Resultado esperado
Tres avisos automáticos (cierre, liquidación, alerta) que nunca duplican ni alteran la contabilidad.
**Métrica:** un evento repetido genera un solo aviso lógico; un fallo de correo no afecta la nómina.

## Alcance
- Dentro: patrón outbox transaccional, publicador al webhook de n8n, flujos E1 (cierre), E2 (liquidación con enlace temporal), E3 (alerta), reintentos limitados, registro de acuses.
- Fuera: WhatsApp (integración oficial posterior).

## Requisitos cubiertos
RF-18 · HU-08 · CP-08, CP-10 · RN-08 · Anexos K y L

## Tareas
- [x] **F13-T1 [BE]** `EventoOutbox` escrito en la misma transacción que la aprobación. *RED:* aprobar sin evento persistido. *Acept.:* siempre existe el evento. **Esquema DB:** `evento_outbox` (estado, intentos, último error, índice parcial de pendientes) ya existe y no se audita. **Parcial** (`feat/f13-outbox-base`): módulo `notifications` con `publicar_evento`, que exige estar dentro de la transacción de la operación y es idempotente; el evento se deshace si la operación falla. **Falta cablearlo** a la aprobación de cierre de caja y de liquidación (decisión 9 y F03). **Hecho** para cierre de caja (`cierre_caja.aprobado`, uno por método) y para liquidación (`liquidacion.aprobada`): el evento se escribe en la misma transacción que la aprobación y, si falla, no se aprueba (probado en ambos).
- [x] **F13-T2 [BE]** Publicador con firma, `event_id` único y reintentos limitados. *RED:* CP-08, emitir dos veces `cierre_caja.aprobado`. *Acept.:* un solo aviso lógico (la restricción `UNIQUE (salon, tipo, entidad_id)` ya lo garantiza; `event_id` = `id`). El publicador es un proceso sin petición: fija `app.salon_id` por salón (RLS) y toma lotes con `FOR UPDATE SKIP LOCKED`. **Hecho:** `publicar_outbox` con firma HMAC, `event_id` = `id`, lotes con `SKIP LOCKED`, `app.salon_id` por salón y reintentos limitados (5) hasta `FALLIDO`; CP-08 pasa. **Auditoría 2026-11-26:** Existe: Publicador firmado con HMAC, lotes con `SKIP LOCKED`, reintentos limitados y CP-08 probado. Falta: Probarlo contra una instancia real de n8n. Bloquea: T4.
- [x] **F13-T3 [BE]** Enlace temporal autorizado para el PDF individual. *RED:* el enlace vence o lo usa otra persona. *Acept.:* se rechaza; no se envían importes personales en el evento. **Hecho:** enlace firmado que vence (72 h, configurable) y exige sesión de la destinataria (decisión del usuario, 2026-12-05).
- [x] **F13-T4 [TRANS]** Flujos n8n E1, E2 y E3 exportados al repo, secretos fuera. *Acept.:* HU-08, el flujo registra éxito o fallo y permite reintentar. **Hecho en local:** flujo exportado en `apps/notifications/n8n/` sin secretos, probado en n8n 2.45 con Mailpit (`scripts/probar_n8n_local.sh`): llegan E1, E2 y E3, el fallo deja el aviso pendiente y se reenvía, la firma inválida da 401. Corregido: faltaba `webhookId` en el nodo Webhook. **Sin probar:** SMTP real y la instancia de producción.
- [x] **F13-T5 [BE]** Fallo de correo. *RED:* CP-10, error al enviar el PDF. *Acept.:* la nómina persiste y la notificación se reintenta. **Hecho:** probado que un fallo de envío deja intacta la liquidación aprobada y el aviso se reintenta.
- [x] **F13-T6 [WEB]** Vista de eventos y estado de envío. *Acept.:* la administradora ve los envíos fallidos. **Hecho:** estados y reintento por API (permiso `ADMIN_USUARIOS`) y sección real en Ajustes.

## Dependencias
F03, F04, F12. Las notificaciones nunca son el registro contable oficial.

## Evidencia
Backend (`feat/f13-outbox-base`): `manage.py test` 202 pruebas OK en el contenedor `api` (5 de dominio; 23 de outbox: alta idempotente, atomicidad con la operación, exigencia de transacción, aislamiento y RLS, clave única, sin auditoría; publicador con envío, no reenvío, multi-salón, fallos sin frenar al resto, agotamiento a `FALLIDO`, `reintentar`, límite de lote y política de solo lectura; transporte HTTP contra un servidor local con firma verificable, error 500, secreto ausente del error y rechazo de URLs no http; comando sin configuración). `migrate` aplicado en desarrollo. **No verificado:** envío real a n8n (no hay flujo ni instancia), concurrencia real de dos publicadores, ni la CI en GitHub. Tests escritos junto con el código, sin observar el RED por separado. Limitaciones: el envío ocurre con el lote bloqueado; entrega *al menos una vez* (n8n debe deduplicar por `event_id`).

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

`feat/f13-eventos-vista` (2026-12-05): RED y GREEN del API y la web; CP-10 pasó sin cambiar código. No verificado: envío real a n8n ni la lista con avisos en el navegador (la demo no tiene).
`feat/f13-enlace-n8n` (2026-12-05): enlace con RED y GREEN en API y web; `verificar.js` ejecutado con Node contra una firma del backend. No verificado: importación y ejecución en n8n, envío de correo, ni la página del enlace en un teléfono real.
## Siguiente paso
Con el servidor real: instalar n8n (o usar el de la nube), cargar la credencial SMTP de la administradora, fijar `N8N_WEBHOOK_URL`/`N8N_WEBHOOK_SECRET` y arrancar el servicio `avisos` del compose de producción.
