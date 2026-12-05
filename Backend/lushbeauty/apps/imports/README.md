# Importación de planillas

Prepara el mapeo de columnas de planillas de ventas para revisión de la administradora.

El contrato público `proponer_mapeo` recibe un archivo binario y devuelve la propuesta por hoja. `POST /api/v1/importaciones/` recibe el campo multipart `archivo` y requiere `IMPORTACION_GESTIONAR`. Devuelve el índice de la fila desde 1, las letras de columna, los encabezados originales y las sugerencias. Un valor nulo en `campo_sugerido` deja la asignación a revisión manual.

La propuesta busca encabezados en las primeras 20 filas. Acepta hasta 30 hojas, 128 columnas por hoja y 5 MiB de archivo. El contrato devuelve solo los encabezados propuestos. La prueba y la demo usan `tests/fixtures/ventas-sinteticas.xlsx`.

## Revisión fila por fila

`POST /api/v1/importaciones/revision/` recibe `archivo` y `mapeo`, un JSON con el mapeo que confirmó la administradora: `[{"hoja": "…", "fila_encabezado": 2, "columnas": {"servicio": "C", "fecha": "A"}}]`. Cada hoja exige la columna `servicio`. Guarda en una transacción la importación (`EN_REVISION`) y todas las filas con datos, sin crear ventas:

- `RECHAZADA` con causa si falta el servicio o supera 160 caracteres.
- `PENDIENTE` en los demás casos. Una fila idéntica a otra anterior de la misma hoja (sin distinguir mayúsculas, tildes ni signos) lleva la observación «Posible duplicado de la fila N.».
- Ninguna fila pasa a `ACEPTADA` sola: cada fila pendiente trae una `sugerencia` (nombre del catálogo, equivalencia aceptada antes o coincidencia aproximada con RapidFuzz ≥ 80; ante empate, nada).

Admite 2000 filas por carga y rechaza el archivo completo si las supera. El mismo archivo en el mismo salón responde 409 `ARCHIVO_REPETIDO`. La respuesta del POST lista en `hojas_omitidas` las hojas que no se mapearon. `GET /api/v1/importaciones/{id}/` devuelve el reporte. Ambos requieren `IMPORTACION_GESTIONAR`.

## Revisión y confirmación

- `POST /api/v1/importaciones/{id}/filas/` `{filas, estado, servicio_id?, motivo?}`: aceptar exige servicio activo y rechazar exige motivo.
- `POST /api/v1/importaciones/{id}/confirmar/` `{metodo_pago?, especialistas?: {texto: id}, especialista_sin_nombre?: id}` (la última se aplica solo a filas sin especialista y queda anotada en la fila y la bitácora): crea una venta (`IMPORTACION`) por fila aceptada, en una transacción; el id de la fila es la clave de idempotencia. La comisión la calcula la regla vigente (la columna de comisión de la planilla se ignora). La clienta no se importa.
- Una fila vuelve a `PENDIENTE` con su causa si: no se reconoce la especialista, la fecha falta o es futura, un importe no se entiende, **el monto no es el precio actual del catálogo menos el descuento**, falta el método de pago, o `sales` rechaza la venta (p. ej. sin regla de comisión en esa fecha).
- `GET /api/v1/importaciones/` lista las 50 cargas más recientes para retomarlas.
- La importación pasa a `CONFIRMADA` cuando no quedan filas pendientes.

Contrato: `proponer_mapeo`, `registrar_revision`, `obtener_revision`, `revisar_filas` y `confirmar`. Usa los contratos de `catalog`, `sales` y `audit`. Tablas propias: `importacion` y `fila_importacion`, con RLS y auditoría; `servicio_id`, `venta_id` y `usuario_id` son referencias por ID.

Eventos publicados o consumidos en esta etapa: ninguno.

## Precios anteriores (F06)

Cada fila indica `precio_distinto` {planilla, catalogo}. `confirmar` acepta `precio_de_planilla: [fila_id]`: solo esas filas se registran con el precio de la planilla (queda en la observación y en la auditoría). `sales` solo admite `precio_historico` con origen `IMPORTACION` y permiso `IMPORTACION_GESTIONAR`; el API de ventas no lo expone.

## Combos (F06-T3)

`POST importaciones/{id}/filas/{fila}/division/` {partes:[{servicio_id, monto}]}: 2 a 6 partes que suman lo cobrado, ninguna sobre el precio de lista. Al confirmar sale **una venta con una línea por servicio**; la diferencia con el precio de lista es descuento «Combo importado» (decisión de la administradora; aplica el máximo de descuento del salón y la política de comisión). La propina va en la primera línea. La división de filas aceptadas con el mismo texto se devuelve como `division_sugerida` (solo sugiere).
