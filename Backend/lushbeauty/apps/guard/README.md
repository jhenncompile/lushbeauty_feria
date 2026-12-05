# guard (Lush Guard)

**Responsabilidad:** alertas explicables con reglas fijas para revisión humana (F12). No modifica ventas, pagos, cierres ni liquidaciones (RN-07).

**Tabla propia:** `alerta` (RLS, auditoría). Una alerta por (salón, tipo, entidad): restricción `uq_alerta_hallazgo`, que el esquema de referencia no tiene. `detalle` es JSON `{regla, valor, umbral, descripcion}`. Estados: `PENDIENTE` y `REVISADA` (decisión 15).

**Reglas (`domain/reglas.py`):** descuento sobre el umbral que requiere aprobación, pagos ≠ cobrado, diferencia de caja, servicio fuera del catálogo, venta anulada después de liquidada, y clave de venta reutilizada con otro contenido.

**API** (permiso `ALERTA_REVISAR`, administradora): `POST /api/v1/alertas/analizar/ {desde, hasta}` (máximo 366 días), `GET /api/v1/alertas/?estado=`, `POST /api/v1/alertas/{id}/revisar/`. El análisis es a pedido: no hay proceso automático.

**Contratos que usa:** `sales` (`ventas_para_control`, `umbral_descuento`, `lineas_anuladas_liquidadas`), `cashier.listar`, `catalog`, `audit.registros_de`.

**Eventos que emite:** `alerta.creada` (outbox, solo el tipo).
