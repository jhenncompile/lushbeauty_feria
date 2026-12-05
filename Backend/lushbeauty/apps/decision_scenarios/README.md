# Escenarios de decisión (What-If)

Guarda decisiones `EN_ANALISIS` con sus escenarios y los compara. Solo escribe sus tablas: no modifica ventas, remuneraciones ni políticas. Los cálculos son de `financial_models`.

## API (permiso `DECISION_ANALIZAR`)

| Método y ruta | Uso |
|---|---|
| `POST /api/v1/decisiones/` | `servicio_id`, `tipo` (`DESCUENTO`, `PRECIO`, `COMISION`), `titulo`, `supuestos` y `escenarios` (3 a 10) |
| `GET /api/v1/decisiones/` | Lista las decisiones |
| `GET /api/v1/decisiones/{id}/?referencia={escenario}` | Compara; con `referencia` añade el volumen mínimo para igualarla |
| `POST /api/v1/decisiones/{id}/escenarios/` | Añade un escenario |
| `PUT /api/v1/decisiones/{id}/escenarios/{escenario}/` | Reemplaza un escenario |

Cada escenario exige `nombre`, `precio_lista`, `tasa_descuento`, `tasa_comision`, `base_comision`, `costo_materiales` (`null` si no se conoce), `cantidad_supuesta` y cuatro puntajes de 1 a 5. Las tasas son fracciones (0.10 = 10 %).

La respuesta se rotula `naturaleza: SIMULACION`. Sin costo de materiales, `evidencia` es `INSUFICIENTE` y no hay contribución. `registro` (fecha y responsable) sale de la bitácora. Una decisión que ya no está `EN_ANALISIS` no admite cambios (409 y trigger).

## Datos

Tablas `decision` y `escenario`, con RLS y auditoría. `servicio_id` y `creada_por` son referencias por ID. `decision` guarda además la recomendación (`jsonb`), la aprobación y el seguimiento; un trigger impide reescribir una decisión tomada. Los pesos por defecto (40/25/20/15) son de ejemplo (decisión abierta 4).

Contrato: `crear_decision`, `agregar_escenario`, `editar_escenario`, `comparar`, `listar`, `fijar_pesos`, `DecisionRechazada`, y para F10: `bloquear_en_analisis`, `expediente`, `expedientes`, `guardar_recomendacion`, `registrar_aprobacion`, `registrar_rechazo`, `registrar_seguimiento`. `comparar` incluye los pesos de la decisión. No publica ni consume eventos.
