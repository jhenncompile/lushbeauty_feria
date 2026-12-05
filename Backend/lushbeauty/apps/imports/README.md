# Importación de planillas

Prepara el mapeo de columnas de planillas de ventas para revisión de la administradora.

El contrato público `proponer_mapeo` recibe un archivo binario y devuelve la propuesta por hoja. `POST /api/v1/importaciones/` recibe el campo multipart `archivo` y requiere `IMPORTACION_GESTIONAR`. Devuelve el índice de la fila desde 1, las letras de columna, los encabezados originales y las sugerencias. Un valor nulo en `campo_sugerido` deja la asignación a revisión manual.

La propuesta busca encabezados en las primeras 20 filas. Acepta hasta 30 hojas, 128 columnas por hoja y 5 MiB de archivo. El contrato devuelve solo los encabezados propuestos. La prueba y la demo usan `tests/fixtures/ventas-sinteticas.xlsx`.

## Revisión fila por fila

`POST /api/v1/importaciones/revision/` recibe `archivo` y `mapeo`, un JSON con el mapeo que confirmó la administradora: `[{"hoja": "…", "fila_encabezado": 2, "columnas": {"servicio": "C", "fecha": "A"}}]`. Cada hoja exige la columna `servicio`. Guarda en una transacción la importación (`EN_REVISION`) y todas las filas con datos, sin crear ventas:

- `RECHAZADA` con causa si falta el servicio o supera 160 caracteres.
- `PENDIENTE` en los demás casos. Una fila idéntica a otra anterior de la misma hoja (sin distinguir mayúsculas, tildes ni signos) lleva la observación «Posible duplicado de la fila N.».
- Ninguna fila pasa a `ACEPTADA` en esta etapa.

Admite 2000 filas por carga y rechaza el archivo completo si las supera. El mismo archivo en el mismo salón responde 409 `ARCHIVO_REPETIDO`. La respuesta del POST lista en `hojas_omitidas` las hojas que no se mapearon. `GET /api/v1/importaciones/{id}/` devuelve el reporte. Ambos requieren `IMPORTACION_GESTIONAR`.

Contrato: `proponer_mapeo`, `registrar_revision` y `obtener_revision`. Tablas propias: `importacion` y `fila_importacion`, con RLS y auditoría; `servicio_id`, `venta_id` y `usuario_id` son referencias por ID.

Eventos publicados o consumidos en esta etapa: ninguno.
