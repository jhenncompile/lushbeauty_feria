# Recomendaciones y aprobación

Arma una recomendación explicable con resultados ya calculados (texto fijo, sin IA) y registra la decisión humana.

## Reglas

- Seis elementos obligatorios: `problema`, `alternativas_y_criterios`, `procedencia`, `operaciones`, `supuestos_y_limites`, `alternativa_sugerida`. Si falta uno, no se emite.
- Si un escenario elegible no tiene costo de materiales, `estado_evidencia` es `INSUFICIENTE`: se indica el dato faltante y no hay ranking ni sugerencia.
- Cambiar escenarios o pesos anula la recomendación vigente.
- Para aprobar: recomendación vigente, escenario no excluido, motivo y fecha de revisión de hoy en adelante. La administradora puede elegir otra alternativa que la sugerida, también con evidencia insuficiente.
- `valor_esperado` es la contribución total del escenario elegido (vacío si falta el costo).
- Aprobar no cambia precios ni comisiones.

## API

| Método y ruta | Permiso |
|---|---|
| `POST` y `GET /api/v1/decisiones/{id}/recomendacion/` | `DECISION_ANALIZAR` |
| `POST /api/v1/decisiones/{id}/aprobar/` (`escenario_id`, `motivo`, `fecha_revision`) | `DECISION_APROBAR` |
| `POST /api/v1/decisiones/{id}/rechazar/` (`motivo`) | `DECISION_APROBAR` |

Contrato: `emitir`, `obtener`, `aprobar`, `rechazar`. Sin tablas propias: escribe por el contrato de `decision_scenarios`. No publica ni consume eventos.
