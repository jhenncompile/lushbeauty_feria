# F10 · dss-recomendacion-decisiones

**Plataformas:** BE · WEB  **Semana:** 6  **Estado:** T1–T7 implementadas

## Resultado esperado
Cerrar el ciclo de decisión completo: recomendación explicable, aprobación humana y seguimiento posterior.
**Métrica:** un caso completo ejecutable de punta a punta (criterio de aceptación global del cap. 04); rúbrica de 5 puntos del Anexo Q.

## Alcance
- Dentro: `recommendations` con los seis elementos obligatorios, estado de evidencia, aprobación de la administradora, `decision_outcomes` con resultado esperado, fecha de revisión y resultado observado, bitácora que no reescribe el escenario original.
- Fuera: atribución causal automática, cambios automáticos de remuneración.

## Requisitos cubiertos
DSS-05, DSS-06, DSS-07 · DSS-CP05, DSS-CP06, DSS-CP07 · Fichas DEC-01, DEC-03 · Anexo Q

## Tareas
- [x] **F10-T1 [BE]** Recomendación con problema, alternativas y criterios, procedencia, operaciones, supuestos y límites, alternativa sugerida. *RED:* falta alguno de los seis elementos. *Acept.:* no se emite la recomendación. **Esquema DB (hueco):** `decision.recomendacion` es texto libre; los seis elementos no tienen columnas. Armar la recomendación en el servicio y guardarla serializada, o añadir un `jsonb` (decisión 14). **Hecho:** módulo `recommendations`; la recomendación se guarda en `decision.recomendacion` (`jsonb`).
- [x] **F10-T2 [BE]** Caso de datos insuficientes. *RED:* costos o precios ausentes. *Acept.:* «evidencia insuficiente» y qué dato falta. **Hecho:** evidencia insuficiente con el escenario y el dato faltante, sin ranking ni sugerencia.
- [x] **F10-T3 [BE]** Aprobación humana y permisos. *RED:* DSS-CP06, un usuario sin rol de administración intenta aprobar. *Acept.:* se rechaza; nada se aplica sin aprobación. **Esquema DB:** aprobar exige `DECISION_APROBAR`, escenario elegido y `fecha_revision`. Aprobar no cambia precios ni comisiones: eso sería otra acción humana. **Hecho:** aprobar y rechazar con `DECISION_APROBAR`; el permiso se exige en la API, no con el trigger `fn_exigir_permiso` del esquema.
- [x] **F10-T4 [BE]** *(reducida: sin tabla propia)* `decision_outcomes` = columnas de `decision` (`valor_esperado`, `fecha_revision`, `valor_observado`, `comentario_revision`, estado REVISADA): guardar motivo, responsable, supuestos, esperado, fecha de revisión y observado. *RED:* DSS-CP07, editar el escenario original. *Acept.:* el historial es inmutable. **Esquema DB (hueco):** el trigger congela los escenarios, pero la fila `decision` (pesos, supuestos) se puede editar tras aprobar. Propuesta: trigger análogo a `fn_liquidacion_inmutable` que solo permita registrar el resultado observado. **Hecho:** módulo `decision_outcomes` y trigger `fn_decision_inmutable`.
- [x] **F10-T5 [WEB]** Pantalla de recomendación con advertencias y botón «Aprobar» (rol administradora). *Acept.:* se ve qué es supuesto y qué es observado. **Hecho:** recomendación con evidencia, datos faltantes, observado/supuesto y límites; aprobar y rechazar con confirmación.
- [x] **F10-T6 [WEB]** Pantalla de seguimiento de decisiones y registro del resultado observado. *Acept.:* la coincidencia temporal no se presenta como causalidad. **Hecho:** registro del resultado observado y bitácora con la nota de no causalidad.
- [x] **F10-T7 [TRANS]** Datos sintéticos para el caso de la feria (DEC-01/02/03). *Acept.:* el recorrido completo corre en el entorno demo. **Hecho:** `seed_demo` deja una decisión abierta (DEC-01/02) y otra revisada (DEC-03), con datos ficticios.

## Dependencias
F08, F09. La tabla `decision` es de `decision_scenarios`; F10 la usa por su contrato.

## Evidencia
Web (`feat/f08-web-decisiones`, 2026-12-05): pruebas del cliente con respuestas simuladas, lint y build; cuerpos de escritura probados contra el API real en una transacción revertida; lectura vista en Chromium contra la demo a 1280 y 390 px. No verificado: escritura pulsando en el navegador, CI en GitHub, lector de pantalla. La revisión de interfaz la hizo quien la escribió. Las pantallas móviles siguen con datos sintéticos.

T1–T4 (`feat/f10-recomendacion-decisiones`): RED observado antes de implementar. Pruebas: seis elementos, evidencia insuficiente, anulación al cambiar escenarios o pesos, DSS-CP05/06/07, aprobación y rechazo, seguimiento único, bitácora, aislamiento y bloqueo en la base. No verificado: CI en GitHub, uso desde la web, concurrencia real y la rúbrica del Anexo Q. T7: prueba de `seed_demo` sobre DEC-01/02/03 e idempotencia; se escribió junto con el código, sin observar el RED.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

## Siguiente paso
Recorrer el flujo completo a mano en el navegador antes de la feria; después, F11 o F12.
