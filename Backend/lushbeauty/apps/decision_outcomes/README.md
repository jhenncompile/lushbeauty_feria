# Seguimiento de decisiones

Registra una sola vez el resultado observado de una decisión aprobada (pasa a `REVISADA`) y lista la bitácora de decisiones tomadas. No atribuye causas.

- `POST /api/v1/decisiones/{id}/seguimiento/` (`valor_observado`, `comentario` obligatorio): permiso `DECISION_APROBAR`.
- `GET /api/v1/decisiones/bitacora/`: permiso `DECISION_ANALIZAR`. `diferencia` = observado − esperado.

En `comentario` se anotan los factores externos y si se mantiene o revisa la política (ficha DEC-03): no hay un campo propio para esto último.

Contrato: `registrar_resultado`, `bitacora`. Sin tablas propias: usa el contrato de `decision_scenarios`. No publica ni consume eventos.
