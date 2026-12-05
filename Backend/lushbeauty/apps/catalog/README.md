# catalog

**Responsabilidad:** servicios con precio de lista y costo de materiales, clientas y especialistas (con sueldo fijo).

**Contrato público** (`contracts.py`): `obtener_servicio` (DTO), `especialista_activa_existe`, `especialista_de_usuario`,
`cliente_existe`, `crear_servicio`, `crear_especialista`, `crear_cliente`.

**Tablas propias:** `servicio`, `cliente`, `especialista` (RLS por salón y auditoría automática).
Referencia a usuarios por `usuario_id` (valor, sin ForeignKey).

**API:** `/api/v1/servicios/`, `/api/v1/especialistas/`, `/api/v1/clientes/`. Alta y cambios exigen `CATALOGO_GESTIONAR`
(clientes: `VENTA_REGISTRAR`). `costo_materiales` y `sueldo_fijo` solo se muestran a quien gestiona el catálogo.
`GET /api/v1/especialistas/?propia=true` devuelve la ficha activa vinculada a la cuenta autenticada.

**Eventos:** ninguno todavía.

## Costos de materiales (F08-T1, decisión 13)

`costo_material` (solo inserción): costo, `vigente_desde`, fuente y quién. `GET/POST /api/v1/servicios/{id}/costos/` (`CATALOGO_GESTIONAR`). Contrato `costo_materiales_en(servicio_id, dia)`; antes del primer registro vale `servicio.costo_materiales`. `sales` copia en cada línea el costo de la fecha del servicio.
