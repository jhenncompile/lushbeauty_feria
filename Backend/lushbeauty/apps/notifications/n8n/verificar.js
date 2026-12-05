// Verifica la firma HMAC del publicador sobre "<marca>.<cuerpo crudo>", descarta duplicados y elige la rama.
const crypto = require('crypto');

const RUTAS = { 'cierre_caja.aprobado': 'cierre', 'liquidacion.aprobada': 'liquidacion', 'alerta.creada': 'alerta' };
const cabeceras = $input.first().json.headers;
const crudo = await this.helpers.getBinaryDataBuffer(0, 'data');
const marca = String(cabeceras['x-lush-timestamp'] || '');
const firma = Buffer.from(String(cabeceras['x-lush-signature'] || ''));
const secreto = $env.LUSH_WEBHOOK_SECRET;

const esperada = Buffer.from('sha256=' + crypto.createHmac('sha256', secreto || '').update(marca + '.').update(crudo).digest('hex'));
const reciente = Math.abs(Date.now() / 1000 - Number(marca)) <= 300;
if (!secreto || !reciente || firma.length !== esperada.length || !crypto.timingSafeEqual(firma, esperada)) {
  return [{ json: { ruta: 'rechazado' } }];
}

const aviso = JSON.parse(crudo.toString('utf8'));
const enviados = $getWorkflowStaticData('global').enviados || [];
let ruta = RUTAS[aviso.tipo] || 'no_enviable';
if (ruta === 'liquidacion' && !aviso.payload.destinatario_email) ruta = 'no_enviable';
if (enviados.includes(aviso.event_id)) ruta = 'duplicado';
return [{ json: { ruta, event_id: aviso.event_id, tipo: aviso.tipo, payload: aviso.payload } }];
