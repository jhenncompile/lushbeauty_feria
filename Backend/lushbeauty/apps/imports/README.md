# Importación de planillas

Prepara el mapeo de columnas de planillas de ventas para revisión de la administradora.

El contrato público `proponer_mapeo` recibe un archivo binario y devuelve la propuesta por hoja. `POST /api/v1/importaciones/` recibe el campo multipart `archivo` y requiere `IMPORTACION_GESTIONAR`. Devuelve el índice de la fila desde 1, las letras de columna, los encabezados originales y las sugerencias. Un valor nulo en `campo_sugerido` deja la asignación a revisión manual.

La propuesta busca encabezados en las primeras 20 filas. Acepta hasta 30 hojas, 128 columnas por hoja y 5 MiB de archivo. El contrato devuelve solo los encabezados propuestos. La prueba y la demo usan `tests/fixtures/ventas-sinteticas.xlsx`.

Eventos publicados o consumidos en esta etapa: ninguno.
