# Flujo n8n de avisos (F13-T4)

`avisos.json` se importa en n8n. Un solo webhook (`lush-eventos`) con tres ramas: E1 cierre, E2 liquidación (con enlace temporal) y E3 alerta. Se regenera con `python3 generar.py`; la verificación está en `verificar.js`.

**No probado en una instancia de n8n** (no hay ninguna disponible). La lógica de `verificar.js` sí se ejecutó con Node contra una firma generada por el backend.

## Configurar en n8n
- Variables: `LUSH_WEBHOOK_SECRET` (igual a `N8N_WEBHOOK_SECRET`), `LUSH_ADMIN_EMAIL`, `LUSH_REMITENTE`, `LUSH_WEB_URL` (sin barra final).
- `NODE_FUNCTION_ALLOW_BUILTIN=crypto` y `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.
- Asignar la credencial SMTP a los tres nodos de correo y activar el flujo.
- En el `.env` del backend: `N8N_WEBHOOK_URL` con la URL de producción del webhook.

## Respuestas y reintentos
200 enviado o duplicado · 401 firma inválida o vieja · 422 sin destinatario o tipo desconocido · 502 falló el correo. Todo lo que no es 200 queda registrado en el outbox y se reintenta hasta `OUTBOX_MAX_INTENTOS`; después se ve como «Falló» en Ajustes.

Los duplicados se recuerdan por `event_id` (últimos 1000) y solo tras un envío correcto.
