# cashier

**Responsabilidad:** registrar y aprobar cierres diarios por método de pago. La vista muestra el esperado, el importe declarado, la diferencia, su justificación y el estado de aprobación por fecha.

**Contrato público (`index.ts`):** `CashProvider`, `CierreCajaPage`, `WebCajaPage`.

**Flujo con sesión real:** las pantallas de administración leen `/api/v1/caja/resumen/` y `/api/v1/caja/cierres/`. El registro declara importes y justificaciones por método. La aprobación usa `POST /api/v1/caja/cierres/<id>/aprobar/`. Si la respuesta se pierde, se consulta el historial para comprobar el estado.

**Invariantes:** registrar y aprobar requieren conexión. Los métodos aprobados aparecen en solo lectura. Los importes del historial reflejan el snapshot del servidor. La fecha del cierre se expresa en la zona de Bolivia.

**Eventos:** el servidor registra `cierre_caja.aprobado` en el outbox por cada método aprobado. La entrega a n8n queda en F13.
