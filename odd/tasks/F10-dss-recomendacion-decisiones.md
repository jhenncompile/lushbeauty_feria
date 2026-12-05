# F10 · dss-recomendacion-decisiones

**Plataformas:** BE · WEB  **Semana:** 6  **Estado:** T1–T4 implementadas (backend); UI en maqueta; falta T7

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
- [~] **F10-T5 [WEB]** Pantalla de recomendación con advertencias y botón «Aprobar» (rol administradora). *Acept.:* se ve qué es supuesto y qué es observado. **Auditoría 2026-11-26:** Existe: Pantalla de recomendación en maqueta. Falta: Conectar y mostrar supuesto vs observado. Bloquea: T1–T3.
- [~] **F10-T6 [WEB]** Pantalla de seguimiento de decisiones y registro del resultado observado. *Acept.:* la coincidencia temporal no se presenta como causalidad. **Auditoría 2026-11-26:** Existe: Historial de decisiones en maqueta. Falta: Registro del resultado observado sin sugerir causalidad. Bloquea: T4.
- [ ] **F10-T7 [TRANS]** Datos sintéticos para el caso de la feria (DEC-01/02/03). *Acept.:* el recorrido completo corre en el entorno demo. **Auditoría 2026-11-26:** Existe: `seed_demo` no incluye casos DSS. Falta: Datos sintéticos DEC-01/02/03. Bloquea: F08/F09.

## Dependencias
F08, F09. La tabla `decision` es de `decision_scenarios`; F10 la usa por su contrato.

## Evidencia
T1–T4 (`feat/f10-recomendacion-decisiones`): RED observado antes de implementar. Pruebas: seis elementos, evidencia insuficiente, anulación al cambiar escenarios o pesos, DSS-CP05/06/07, aprobación y rechazo, seguimiento único, bitácora, aislamiento y bloqueo en la base. No verificado: CI en GitHub, uso desde la web, concurrencia real y la rúbrica del Anexo Q. El caso completo corre en las pruebas, no todavía en el entorno demo (T7).

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

## Siguiente paso
F10-T7 (casos DEC-01/02/03 en `seed_demo`) y conectar F10-T5/T6 a la API.
