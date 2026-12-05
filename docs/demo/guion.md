# Guion de demostración (5 minutos) — F14-T5

Pregunta central: **¿conviene aplicar una promoción del 10 % en manicura?** Solo datos ficticios.
**Estado:** guion sin ensayar ni cronometrar; los tiempos son el presupuesto. Responsables: _por asignar_.

## Preparación (antes de la feria)

1. En el equipo de la demo, `.env` con `LUSH_ENTORNO=demo` y una base propia (`POSTGRES_DB=lushbeauty_demo`, definida antes de crear el volumen).
2. `docker compose up -d` · `docker compose exec api python manage.py seed_demo`
3. Planilla del día (las ventas caen en el mes en curso):
   `docker compose exec api python manage.py planilla_demo planilla-demo.xlsx` → queda en `Backend/lushbeauty/planilla-demo.xlsx`.
4. Web en `http://localhost:5180`. Cuentas en `Backend/lushbeauty/apps/demo/README.md`.
5. Teléfono con la PWA instalada y sesión de especialista; probar la cola cortando la red.
6. Respaldo: `scripts/respaldar.sh`. Video de contingencia grabado.

## Recorrido

| Tiempo | Paso | Dónde | Qué mostrar |
|---|---|---|---|
| 0:00–0:30 | 1. El problema | La planilla abierta | Nombres inconsistentes (« PEDI», «PEDI»), una fila sin especialista, un combo. |
| 0:30–1:30 | 2. Importar | `/web/importar` | Mapear (marcar la columna «Especialista»), aceptar las 4 sugeridas, rechazar el combo con motivo, elegir especialista y método para las filas que faltan, confirmar: 4 ventas. |
| 1:30–2:10 | 3. Venta sin conexión | Teléfono, `/registrar` | Modo avión, registrar, ver «pendiente», reconectar: una sola venta. |
| 2:10–2:40 | 4. Panel | `/web/panel` | Cobrado, comisiones y métodos del mes. |
| 2:40–3:20 | 5. What-If | `/web/decisiones` → promoción en manicura | Tres escenarios y servicios necesarios para igualar (127 con 10 %). |
| 3:20–3:50 | 6. Matriz | La misma pantalla | Puntajes, franjas de sensibilidad: la preferida cambia cerca del 70 % de peso en contribución. |
| 3:50–4:20 | 7. Insight | `/web/insight` | «¿Cuánto se cobró en caja este mes?» y «¿Cuál es la utilidad neta?» (se niega). Abrir el reporte fuente. |
| 4:20–5:00 | 8. Decidir | `/web/decisiones` | Generar recomendación, aprobar con motivo y fecha de revisión; ver la bitácora. |

## Qué decir con cuidado

- Insight funciona con reglas, **no usa IA generativa** y no envía datos fuera.
- La contribución **no es utilidad neta**; cantidades y puntajes son supuestos.
- El flujo n8n está exportado pero **no probado**: no mostrarlo como funcionando hasta ejecutarlo.
- La recomendación sugiere; decide la administradora y nada se aplica solo.

## Contingencia

- Sin red del lugar: todo corre en el equipo; el teléfono necesita la misma red local.
- Falla una pantalla: seguir con la siguiente; si falla el equipo, el video.
- Repetir el ensayo: una decisión aprobada y lo importado **no se borran**. Para empezar de cero **solo en el equipo de demo** hay que eliminar su volumen (`docker compose down -v`, destruye toda la base) y repetir la preparación.
