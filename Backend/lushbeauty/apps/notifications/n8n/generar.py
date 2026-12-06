"""Genera `avisos.json` (el flujo importable en n8n) a partir de `verificar.js`."""

import json
from pathlib import Path

AQUI = Path(__file__).parent


def nodo(nombre, tipo, version, x, y, parametros, **extra):
    return {"id": nombre.lower().replace(" ", "-"), "name": nombre, "type": f"n8n-nodes-base.{tipo}",
            "typeVersion": version, "position": [x, y], "parameters": parametros, **extra}


def codigo(nombre, x, y, js):
    return nodo(nombre, "code", 2, x, y, {"jsCode": js})


def respuesta(nombre, x, y, estado):
    return nodo(nombre, "respondToWebhook", 1.1, x, y, {"respondWith": "noData", "options": {"responseCode": estado}})


def correo(nombre, y, para, asunto, texto):
    return nodo(nombre, "emailSend", 2.1, 880, y, {
        "fromEmail": "={{ $env.LUSH_REMITENTE }}", "toEmail": para, "subject": asunto, "emailFormat": "text",
        "text": texto, "options": {}}, onError="continueErrorOutput")


def regla(ruta):
    return {"conditions": {"options": {"caseSensitive": True, "typeValidation": "strict"}, "combinator": "and",
                           "conditions": [{"leftValue": "={{ $json.ruta }}", "rightValue": ruta,
                                           "operator": {"type": "string", "operation": "equals"}}]},
            "renameOutput": True, "outputKey": ruta}


RUTAS = ["cierre", "liquidacion", "alerta", "duplicado", "rechazado", "no_enviable"]
DATO = "$('Verificar firma').item.json"
ACUSE = f"""const datos = $getWorkflowStaticData('global');
datos.enviados = [...(datos.enviados || []), {DATO}.event_id].slice(-1000);
return $input.all();"""

nodos = [
    nodo("Webhook", "webhook", 2, 0, 0, {"httpMethod": "POST", "path": "lush-eventos",
                                         "responseMode": "responseNode", "options": {"rawBody": True}},
         # Sin `webhookId` n8n importa el flujo pero no registra la URL de producción (responde 404).
         webhookId="7c1f0a52-3d0e-4b8a-9a77-5e2f6c1d0a11"),
    codigo("Verificar firma", 220, 0, (AQUI / "verificar.js").read_text()),
    nodo("Elegir ruta", "switch", 3, 440, 0, {"rules": {"values": [regla(r) for r in RUTAS]}, "options": {}}),
    correo("E1 Cierre", -300, "={{ $env.LUSH_ADMIN_EMAIL }}", "Cierre de caja aprobado",
           "=Se aprobó el cierre de {{ $json.payload.metodo }} del {{ $json.payload.fecha }} ({{ $json.payload.estado }})."),
    correo("E2 Liquidacion", -150, "={{ $json.payload.destinatario_email }}", "Su liquidación está aprobada",
           "=Su liquidación del {{ $json.payload.periodo_inicio }} al {{ $json.payload.periodo_fin }} está aprobada. "
           "Descargue su comprobante ingresando con su cuenta: {{ $env.LUSH_WEB_URL }}{{ $json.payload.enlace }}"),
    correo("E3 Alerta", 0, "={{ $env.LUSH_ADMIN_EMAIL }}", "Hay una alerta por revisar",
           "=Lush Guard generó una alerta ({{ $json.payload.tipo }}). Revísela en la aplicación."),
    codigo("Registrar acuse", 1100, -150, ACUSE),
    respuesta("Responder enviado", 1320, -150, 200),
    respuesta("Responder fallo de correo", 1100, 60, 502),
    respuesta("Responder duplicado", 880, 160, 200),
    respuesta("Responder firma invalida", 880, 300, 401),
    respuesta("Responder no enviable", 880, 440, 422),
]


def a(*nombres):
    return [{"node": n, "type": "main", "index": 0} for n in nombres]


correos = ["E1 Cierre", "E2 Liquidacion", "E3 Alerta"]
conexiones = {
    "Webhook": {"main": [a("Verificar firma")]},
    "Verificar firma": {"main": [a("Elegir ruta")]},
    "Elegir ruta": {"main": [a(d) for d in (*correos, "Responder duplicado", "Responder firma invalida",
                                            "Responder no enviable")]},
    **{c: {"main": [a("Registrar acuse"), a("Responder fallo de correo")]} for c in correos},
    "Registrar acuse": {"main": [a("Responder enviado")]},
}

(AQUI / "avisos.json").write_text(json.dumps(
    {"name": "Lush Beauty - avisos E1 E2 E3", "nodes": nodos, "connections": conexiones, "active": False,
     "settings": {"executionOrder": "v1"}}, ensure_ascii=False, indent=2) + "\n")
