# Flujo n8n de avisos (F13-T4)

`avisos.json` se importa en n8n. Un solo webhook (`lush-eventos`) con tres ramas: E1 cierre, E2 liquidación (con enlace temporal) y E3 alerta. Se regenera con `python3 generar.py`; la verificación está en `verificar.js`.

**Probado en n8n 2.45 con un buzón local (Mailpit)**, sin enviar correos reales: ver «Prueba local». **No probado con un SMTP real.** Importante: el nodo Webhook necesita `webhookId`; sin él n8n importa el flujo pero responde 404 en la URL de producción.

## Prueba local
`scripts/probar_n8n_local.sh` levanta n8n y Mailpit (perfil `n8n` del compose de desarrollo), importa el flujo con una credencial SMTP hacia Mailpit y lo activa. Después `docker compose exec api python manage.py publicar_outbox --una-vez`. Resultado observado (2026-12-05): los tres avisos (E1, E2, E3) llegaron al buzón; con el buzón apagado el aviso quedó pendiente (`TimeoutError`, reintentable) y salió al volver; una firma inválida da 401.

## Configurar en n8n
- Variables: `LUSH_WEBHOOK_SECRET` (igual a `N8N_WEBHOOK_SECRET`), `LUSH_ADMIN_EMAIL`, `LUSH_REMITENTE`, `LUSH_WEB_URL` (sin barra final).
- `NODE_FUNCTION_ALLOW_BUILTIN=crypto` y `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.
- Asignar la credencial SMTP a los tres nodos de correo y activar el flujo.
- En el `.env` del backend: `N8N_WEBHOOK_URL` con la URL de producción del webhook.

## Respuestas y reintentos
200 enviado o duplicado · 401 firma inválida o vieja · 422 sin destinatario o tipo desconocido · 502 falló el correo. Todo lo que no es 200 queda registrado en el outbox y se reintenta hasta `OUTBOX_MAX_INTENTOS`; después se ve como «Falló» en Ajustes.

Los duplicados se recuerdan por `event_id` (últimos 1000) y solo tras un envío correcto.
