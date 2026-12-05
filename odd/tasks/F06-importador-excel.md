# F06 · importador-excel

**Plataformas:** BE · WEB  **Semana:** 3  **Estado:** T1, T4 y T7 implementadas; T3 parcial (duplicados); T6 en maqueta; decisiones 11 y 12 abiertas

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
- [ ] **F06-T2 [BE]** Normalización + aliases + RapidFuzz. **Esquema DB:** no hay tabla de aliases; los alias salen de `fila_importacion` (filas ACEPTADAS: `texto_servicio` → `servicio_id`). Reduce el trabajo, pero toca «aliases aprendidos», que el INDEX deja fuera del MVP: confirmar con el equipo (decisión 11). *RED:* CP-05, importar « PEDI» y «PEDI». *Acept.:* se sugiere un mismo servicio antes de aprobar. **Auditoría 2026-11-26:** Existe: Nada. Falta: Normalización, alias y coincidencia difusa. Bloquea: Decisión 11 (¿alias aprendidos en el MVP?).
- [~] **F06-T3 [BE]** Combos y duplicados. **Esquema DB:** el archivo repetido ya se rechaza (`UNIQUE (salon, hash_archivo)`); el duplicado por fila no tiene restricción y es regla del servicio. *RED:* un combo conocido y una fila duplicada. *Acept.:* el combo se descompone por regla y el duplicado se marca. **Hecho:** marca de fila duplicada dentro de la misma hoja. **Falta:** descomposición de combos; ni el catálogo ni el esquema guardan reglas de combos y la administradora debe definirlas.
- [x] **F06-T4 [BE]** *(reducida: el modelo ya existe)* `importacion` + `fila_importacion` (hoja, fila, `datos_originales`, estado, observación) en lugar de un modelo `Incidencia`. *Acept.:* RF-14 trazable fila por fila. **Hecho:** `POST /api/v1/importaciones/revision/` y `GET /api/v1/importaciones/{id}/` (ver README del módulo).
- [ ] **F06-T5 [BE]** `POST /importaciones/{id}/confirmar/` en transacción. *RED:* falla a mitad de la importación. *Acept.:* no queda un estado parcial. **Esquema DB (riesgo):** una venta CONFIRMADA exige pagos = líneas y cada línea exige especialista y una regla de comisión vigente en la fecha. Si la planilla no trae método de pago o la regla no existe, la fila queda en revisión y no se confirma. Decidir cómo se asigna el pago de lo importado (decisión 12). **Auditoría 2026-11-26:** Existe: Se puede crear una venta confirmada con `registrar_venta` (exige pagos = líneas, especialista y comisión vigente). Falta: Confirmación en transacción; origen `IMPORTACION`; regla de pago para filas sin método. Bloquea: Decisión 12 (pago de ventas importadas) y que exista regla de comisión en las fechas importadas.
- [~] **F06-T6 [WEB]** Vista previa con filas aceptadas/revisar/rechazadas y corrección manual. *Acept.:* HU-05, reporte antes de confirmar. **Auditoría 2026-11-26:** Existe: Pantallas de carga y revisión con fixtures (`imports`). Falta: Conectar al backend; corrección manual. Bloquea: F06-T1…T5.
- [x] **F06-T7 [TRANS]** [Archivo XLSX sintético](../../Backend/lushbeauty/apps/imports/tests/fixtures/ventas-sinteticas.xlsx) para demo y pruebas. Incluye variantes de nombres, un combo y una fila duplicada.

## Dependencias
F01 (catálogo). El Anexo F describe el formato de referencia. El fixture de prueba se creó con datos sintéticos.

## Evidencia
T1 y T7: se observó el RED con seis respuestas 404 antes de habilitar la ruta. La suite Django pasó 306 pruebas con PostgreSQL 17 y cuentas sintéticas. Las pruebas de previsualización verifican las dos hojas del fixture, los encabezados ambiguos, los archivos inválidos o vacíos y el acceso con tokens de administradora y especialista. La detección se limita a las primeras 20 filas de cada hoja.

T4 y duplicados de T3 (`feat/f06-trazabilidad-filas`): RED observado (las pruebas nuevas fallaron con 404) antes de la implementación. Pruebas: estado y causa por fila, duplicado del fixture, hojas omitidas, archivo repetido (409), aislamiento por salón, permiso, mapeos inválidos sin guardado y límite de filas. No verificado: la CI en GitHub ni la pantalla web contra estos endpoints.

## Siguiente paso
Conectar F06-T6 (vista previa) a la revisión y definir la corrección manual de filas. Resolver las decisiones 11 y 12 y las reglas de combos para cerrar T2, T3 y T5.
