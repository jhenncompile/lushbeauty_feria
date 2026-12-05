# F06 · importador-excel

**Plataformas:** BE · WEB  **Semana:** 3  **Estado:** T1–T7 implementadas

## Resultado esperado
Importar la planilla actual del salón con mapeo, normalización y revisión humana antes de confirmar.
**Métrica:** el 100 % de las filas queda como aceptada, pendiente o rechazada con causa; 0 filas integradas en silencio.

## Alcance
- Dentro: carga `.xlsx` (openpyxl), mapeo de hojas/columnas, normalización, aliases, RapidFuzz con umbral conservador, descomposición de combos con reglas explícitas, trazabilidad por fila, confirmación en una transacción.
- Fuera: LLM de interpretación (opcional posterior), aprendizaje de aliases.

## Requisitos cubiertos
RF-12, RF-13, RF-14 · HU-05 · CP-05

## Tareas
- [x] **F06-T1 [BE]** `POST /api/v1/importaciones/` lee el XLSX y propone el mapeo de columnas. *RED:* hojas con encabezados distintos. *Acept.:* propuesta por hoja sin escribir ventas. Usa `openpyxl` y exige el permiso `IMPORTACION_GESTIONAR`.
- [x] **F06-T2 [BE]** Normalización + aliases + RapidFuzz. **Esquema DB:** no hay tabla de aliases; los alias salen de `fila_importacion` (filas ACEPTADAS: `texto_servicio` → `servicio_id`). Reduce el trabajo, pero toca «aliases aprendidos», que el INDEX deja fuera del MVP: confirmar con el equipo (decisión 11). *RED:* CP-05, importar « PEDI» y «PEDI». *Acept.:* se sugiere un mismo servicio antes de aprobar. **Hecho** (decisión 11: solo sugerir): normalización, equivalencias de filas aceptadas y RapidFuzz; CP-05 probado.
- [x] **F06-T3 [BE]** Combos y duplicados. **Esquema DB:** el archivo repetido ya se rechaza (`UNIQUE (salon, hash_archivo)`); el duplicado por fila no tiene restricción y es regla del servicio. *RED:* un combo conocido y una fila duplicada. *Acept.:* el combo se descompone por regla y el duplicado se marca. **Hecho:** marca de fila duplicada dentro de la misma hoja y, para combos (decisión: dividir al revisar), reparto de la fila en 2–6 servicios cuyo total es lo cobrado; la diferencia con el precio de lista es descuento «Combo importado»; la división se recuerda y se sugiere.
- [x] **F06-T4 [BE]** *(reducida: el modelo ya existe)* `importacion` + `fila_importacion` (hoja, fila, `datos_originales`, estado, observación) en lugar de un modelo `Incidencia`. *Acept.:* RF-14 trazable fila por fila. **Hecho:** `POST /api/v1/importaciones/revision/` y `GET /api/v1/importaciones/{id}/` (ver README del módulo).
- [x] **F06-T5 [BE]** `POST /importaciones/{id}/confirmar/` en transacción. *RED:* falla a mitad de la importación. *Acept.:* no queda un estado parcial. **Esquema DB (riesgo):** una venta CONFIRMADA exige pagos = líneas y cada línea exige especialista y una regla de comisión vigente en la fecha. Si la planilla no trae método de pago o la regla no existe, la fila queda en revisión y no se confirma. Decidir cómo se asigna el pago de lo importado (decisión 12). **Hecho** (decisión 12: la administradora elige el método al confirmar y queda registrado): confirmación en una transacción; se añadió `importacion.mapeo`.
- [x] **F06-T6 [WEB]** Vista previa con filas aceptadas/revisar/rechazadas y corrección manual. *Acept.:* HU-05, reporte antes de confirmar. **Hecho:** `/web/importar` con sesión: mapeo, retomar cargas, aceptar/rechazar filas y confirmar con aviso. La corrección es de servicio, método y especialista; los importes no se editan.
- [x] **F06-T7 [TRANS]** [Archivo XLSX sintético](../../Backend/lushbeauty/apps/imports/tests/fixtures/ventas-sinteticas.xlsx) para demo y pruebas. Incluye variantes de nombres, un combo y una fila duplicada.

## Dependencias
F01 (catálogo). El Anexo F describe el formato de referencia. El fixture de prueba se creó con datos sintéticos.

## Evidencia
T6 (`feat/f06-web-importar`): pruebas del cliente con respuestas simuladas (escritas antes que la pantalla, sin ejecutar el RED), lint y build; recorrido de la API real con la planilla sintética en una transacción revertida. No verificado: la pantalla en un navegador. La planilla sintética no trae especialista, así que sus filas no se pueden confirmar.

T2 y T5 (`feat/f06-alias-confirmacion`, 2026-12-05): RED observado; pruebas de CP-05, equivalencias, idempotencia, método elegido, filas no convertibles, fallo a mitad sin estado parcial y permisos. No verificado: CI en GitHub, confirmación concurrente y una planilla real. Límite: no se importan ventas cuyo monto difiera del precio actual del catálogo.

Precios anteriores (`feat/f06-precio-historico`, 2026-12-05, decisión de la usuaria «aceptar confirmando»): las filas que la administradora marca se registran con el precio de la planilla, con observación y auditoría; el resto sigue igual. RED y GREEN en API y web. No visto en un navegador real. Este cambio levanta el límite anterior.

T1 y T7: se observó el RED con seis respuestas 404 antes de habilitar la ruta. La suite Django pasó 306 pruebas con PostgreSQL 17 y cuentas sintéticas. Las pruebas de previsualización verifican las dos hojas del fixture, los encabezados ambiguos, los archivos inválidos o vacíos y el acceso con tokens de administradora y especialista. La detección se limita a las primeras 20 filas de cada hoja.

T4 y duplicados de T3 (`feat/f06-trazabilidad-filas`): RED observado (las pruebas nuevas fallaron con 404) antes de la implementación. Pruebas: estado y causa por fila, duplicado del fixture, hojas omitidas, archivo repetido (409), aislamiento por salón, permiso, mapeos inválidos sin guardado y límite de filas. No verificado: la CI en GitHub ni la pantalla web contra estos endpoints.

2026-12-05 (`feat/f06-especialista-al-confirmar`): la administradora elige la especialista de las filas que no la indican (decisión del usuario); RED y GREEN en API y web.

Combos (`feat/f06-t3-combos`, 2026-12-05): RED y GREEN en API y web; el diálogo se vio en Chromium (1280 y 390 px) sin guardar una división contra el servidor desde el navegador. Límites: un descuento sobre el máximo del salón deja la fila pendiente; una parte no puede superar el precio de lista.

## Siguiente paso
Probar con una planilla real y los combos reales del salón.
