# Evaluación por criterios

Matriz ponderada exploratoria sobre los escenarios de una decisión, con exclusiones y sensibilidad. No es un MCDA exhaustivo.

## Reglas

- Puntaje = suma de `peso × puntuación` (escala 1–5), a 2 decimales. Las puntuaciones iguales comparten posición.
- Antes de puntuar se excluyen los escenarios cuyo descuento supera `descuento_maximo` del salón.
- Sensibilidad a pesos: se mueve el peso de contribución de 0 a 100 % de 1 en 1 y los demás se reparten en proporción. La explicación es texto fijo a partir de las puntuaciones.
- Sensibilidad a la demanda: varía la cantidad de un escenario (90 a 140 por defecto) y muestra cuál aporta más contribución total. **No cambia el ranking:** el puntaje de contribución es un juicio manual.

## API (permiso `DECISION_ANALIZAR`)

| Método y ruta | Uso |
|---|---|
| `GET /api/v1/decisiones/{id}/matriz/?peso_contribucion=0.75` | Ranking, excluidas, tramos de sensibilidad y, si se pide, un punto concreto |
| `PUT /api/v1/decisiones/{id}/pesos/` | `contribucion`, `liquidez`, `riesgo`, `facilidad` (fracciones). Si no suman 1 responde 422 con `pesos_normalizados`; solo `normalizar: true` los aplica |
| `GET /api/v1/decisiones/{id}/sensibilidad-demanda/?escenario={id}&desde=90&hasta=140` | Sensibilidad a la demanda |

Contrato: `obtener_matriz`, `cambiar_pesos`, `sensibilidad_demanda`, `EvaluacionRechazada`. Sin tablas propias: lee y escribe por el contrato de `decision_scenarios`. No publica ni consume eventos.
