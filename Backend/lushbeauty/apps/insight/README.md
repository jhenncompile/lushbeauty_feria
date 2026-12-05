# insight (Lush Insight)

**Responsabilidad:** responder cinco preguntas financieras con cifras de los reportes y su fuente (F11). Solo lectura.

**Sin IA externa (decisión 16):** `domain/preguntas.py` reconoce la intención y el período con reglas (`reglas-1`). No se envía nada fuera, así que no hay proveedor que pueda caerse (F11-T6).

**API:** `POST /api/v1/insight/preguntas/ {pregunta, desde?, hasta?}` → `{estado: respondida|insuficiente|fuera_de_alcance, intencion, periodo, texto, cifras[{etiqueta, valor, tipo}], fuente, version}`.

**Permisos:** `REPORTES_VER`; liquidación pide además `LIQUIDACION_APROBAR` y anomalías `ALERTA_REVISAR`. Un rechazo queda como `ACCESO_DENEGADO`.

**Datos:** sin tablas. No se guarda el chat; cada consulta deja `CONSULTAR` en la bitácora con intención y período, sin el texto.

**Contratos que usa:** `sales`, `cashier.listar`, `payroll.listar`, `guard.listar`, `catalog`, `audit`, `identity`.

**Eventos:** ninguno.
