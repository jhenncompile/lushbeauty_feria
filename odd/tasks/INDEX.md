# Backlog ODD · Lush Beauty Smart

Fuente: `docs/latex/latex/chapters/` (cap. 04, 08, 09, 10, 14 y Anexos H, I, J, K, L, N, P, Q).
Convención ODD: un documento por feature en `odd/tasks/<feature>.md`; tareas test-first (RED → GREEN → REFACTOR); commits de ~400 líneas; la evidencia se completa al cerrar cada feature.
Etiquetas: `[BE]` backend Django/DRF · `[WEB]` vista de administradora · `[MOB]` vista de especialista (misma PWA) · `[TRANS]` seguridad, n8n, despliegue, pruebas.

## Orden y estado

| Sem | Feature | Estado | Prioridad |
|---|---|---|---|
| 1-2 | [F00 foundation](F00-foundation.md) | Hecho (CI y Docker verificados el 2026-12-05) | Protegida |
| 2 | [F01 caja-ventas-pagos](F01-caja-ventas-pagos.md) | T1–T7 implementadas; alta, listado y anulación web, y registro rápido PWA en línea verificados contra el API | Protegida |
| 2 | [F02 comisiones-versionadas](F02-comisiones-versionadas.md) | T1–T4 implementadas; historial y publicación de versiones verificados contra el API | Protegida |
| 2 | [F03 liquidacion-semanal](F03-liquidacion-semanal.md) | T1–T7 implementadas; administración y PWA conectadas, fichas C.1/C.2 disponibles; pendiente el piloto | Protegida |
| 2 | [F04 cierre-caja](F04-cierre-caja.md) | T1–T4 implementadas; conteo y aprobación por método con historial verificado | Protegida |
| 3 | [F05 pwa-offline-sync](F05-pwa-offline-sync.md) | T1–T6 hechas (teléfono por USB) | Alta |
| 3 | [F06 importador-excel](F06-importador-excel.md) | T1–T7 implementadas | Alta |
| 3-4 | [F07 dashboard-financiero](F07-dashboard-financiero.md) | T1–T4 implementadas; web conectada | Alta |
| 4 | [F08 dss-contribucion-whatif](F08-dss-contribucion-whatif.md) | T1–T6 implementadas; faltan costos reales (decisión 3) | Protegida (ciclo DSS) |
| 5 | [F09 dss-matriz-sensibilidad](F09-dss-matriz-sensibilidad.md) | T1–T4 implementadas; decisión 4 | Protegida (ciclo DSS) |
| 6 | [F10 dss-recomendacion-decisiones](F10-dss-recomendacion-decisiones.md) | T1–T7 implementadas (API, web y casos demo) | Protegida (ciclo DSS) |
| 6-7 | [F11 lush-insight](F11-lush-insight.md) | T1–T5 implementadas sin IA externa (reglas); T6 no aplica | Recortable |
| 7 | [F12 lush-guard](F12-lush-guard.md) | T1–T4 implementadas (reglas, estados y web); T5 opcional pendiente | Recortable |
| 7 | [F13 n8n-outbox](F13-n8n-outbox.md) | T1–T6 hechas; flujo n8n probado en local con buzón de prueba (falta SMTP real) | Recortable (un flujo mínimo) |
| 7-8 | [F14 seguridad-demo-feria](F14-seguridad-demo-feria.md) | T1–T4 hechas; ensayo y firmas pendientes | Protegida |
| 8 | [F15 app-movil](F15-app-movil.md) | T1–T7 implementadas y probadas contra el API; falta probar en teléfono | Alta |

Si falta tiempo (cap. 14): se protege el ciclo completo de F00–F04 + F08–F10 y un flujo de F13; se aplazan IA generativa avanzada, ML y optimización.

## Vistas por plataforma

**Mobile (especialista, PWA)**: F01-T6 registro rápido · F03-T6 «Mi liquidación» · F05-T3/T4/T5/T6 cola offline, sincronizador, estados y pruebas de campo.

**Web (administradora)**: F00-T5 shell y login · F01-T5 venta · F02-T4 políticas · F03-T5 liquidación · F04-T4 cierre · F06-T6 vista previa de importación · F07-T3/T4 dashboard · F08-T5/T6 escenarios · F09-T4 matriz · F10-T5/T6 recomendación y seguimiento · F11-T5 chat · F12-T4 alertas · F13-T6 eventos.

**Mobile Flutter (réplica de las vistas de especialista, decisión «ambas»)**: conectadas al API en `Mobile/lushbeauty` (F15): ingreso, Hoy, registrar/descuento/guardado, sincronización, Mi liquidación y cierre de caja. Ver `Mobile/lushbeauty/DESIGN.md`.

**Backend hecho**: F00-T2/T3/T4/T7 · F01-T1..T4, T7 · F02-T1..T3 · F04-T1..T3 · F03-T1..T4, T6 · F05-T1, T2 · F06-T1..T6 · F07-T1/T2 · F08-T1..T4 · F09-T1..T3 · F10-T1..T4 · F11-T1..T4 · F12-T1..T3 · F13-T1, T2, T5.
**Backend pendiente**: F12-T5.

**Transversal**: hecho F00-T1/T6, F13-T4 (n8n probado en local), F14-T1..T4 (seguridad, demo, restauración e informe de casos), instrumentación F03-T7 y planilla sintética F06-T7 y casos de decisión F10-T7. Pendiente F14-T5/T6 (requieren personas).

**Endpoints consumidos por la web:** `POST /api/auth/login`, alta, listado y anulación de ventas, catálogo de servicios, especialistas y clientas para el registro, historial y publicación de políticas de comisión, administración de nómina y «Mi liquidación», resumen e historial de caja, registro y aprobación de cierres, ciclo de decisiones (escenarios, matriz, recomendación, aprobación y seguimiento), importación de planillas, panel financiero, alertas y consultas de Insight y estado de los avisos. La PWA consulta la ficha activa de la especialista para registrar la venta. Flutter usa ingreso, catálogo, ventas, caja y «Mi liquidación».

**Integraciones web pendientes:** `/api/auth/me` (restaurar sesión) y edición del catálogo.

## Revisión contra el esquema de BD (`db/LushBeauty_feria_postgresql.sql`)

El esquema ya implementa varias reglas en la base (RLS, auditoría por trigger, inmutabilidad de líneas y liquidaciones, RN-04, idempotencia, outbox único). Efecto en el backlog:

- **Reducidas:** F00-T4 (auditoría: queda la inyección de contexto y las acciones que el trigger no ve), F03-T1 (la propina es columna de la línea), F06-T4 (el modelo existe), F08-T1 (sin vigencia ni fuente), F10-T4 (sin tabla propia), F12-T1 (reglas fijas) y F12-T3 (dos estados).
- **Añadidas:** F00-T7 (migración base e historial por usuario) y F01-T7 (CRUD de catálogo, clientes y especialistas, que nadie construía).
- **Con restricciones nuevas en el criterio de aceptación:** F00-T2/T3, F01-T1..T4, F02-T1/T2, F03-T2..T3, F04-T2/T3, F05-T1/T2, F06-T2/T3/T5, F08-T2/T4, F09-T1/T2, F10-T1/T3, F13-T1/T2, F14-T1/T3.
- **Cambia la implementación:** (a) la fórmula de la liquidación incluye el sueldo fijo; (b) el cierre de caja es por método; (c) los alias de F06 salen de filas aceptadas; (d) un escenario no existe sin su `decision`; (e) los procesos sin petición (outbox) deben fijar `app.salon_id`; (f) la excepción de un trigger hace rollback, así que auditoría de intentos y alertas se escriben en otra transacción.
- **Resuelve a medias decisiones abiertas:** la 2 (la base se elige por regla), la 1 (propuesta `round(x, 2)`), la 3 (el costo es nullable, pero sin vigencia). Las 4, 5 y 6 siguen abiertas; el esquema trae pesos por defecto 40/25/20/15, que son de ejemplo.

## Cobertura de requisitos

| Requisito | Feature |
|---|---|
| RF-01..04 | F01 |
| RF-05 | F02 |
| RF-06, 07, 09 | F03 |
| RF-08 | F04 |
| RF-10, 11 | F05 |
| RF-12..14 | F06 |
| RF-15 | F07 |
| RF-16 | F11 |
| RF-17 | F12 |
| RF-18 | F13 |
| RF-19, 20 | F00, F14 |
| HU-01, 10 | F01 |
| HU-02 | F05 |
| HU-03 | F02 |
| HU-04, 09 | F03 |
| HU-05 | F06 |
| HU-06 | F11 |
| HU-07 | F12 |
| HU-08 | F13 |
| DSS-01, 02 | F08 |
| DSS-03, 04 | F09 |
| DSS-05, 06, 07 | F10 |
| CP-01 | F01 |
| CP-02, 09 | F02 |
| CP-03, 04 | F05 |
| CP-05 | F06 |
| CP-06 | F03, F14 |
| CP-07 | F11 |
| CP-08, 10 | F13 |
| DSS-CP01, 02, 04, 05 | F08 |
| DSS-CP03 | F09 |
| DSS-CP06, 07 | F10 |
| RN-01..08 | F01, F02, F03, F05, F11, F13 (RN-07 en F11 y F12) |

## Fase posterior (fuera del MVP)
DSS-08 (proyección de caja) · DSS-09 (optimización de capacidad) · DSS-10 (pronósticos ML) · React Native/Expo · agenda · inventario · WhatsApp oficial · aliases aprendidos del historial.

## Decisiones abiertas que bloquean tasks (validar con la administradora)
1. ~~Redondeo de moneda (RN-03)~~ **Cerrada (2026-12-05): al centavo, mitad hacia arriba** → F01.
2. ~~Base de comisión~~ Resuelta técnicamente **por regla** (cada versión elige lista o neto); la administradora debe confirmar cuál usar → F02.
3. Costos de materiales por servicio: **por ahora de ejemplo** (2026-12-05); la administradora debe cargar los reales en `/web/catalogo` → F08.
4. ~~Pesos de la matriz multicriterio~~ **Cerrada (2026-12-05): 40/25/20/15** (contribución, liquidez, riesgo, facilidad), ajustables por decisión → F09.
5. Fecha real de la feria: **aún sin definir** (2026-12-05) → todo el calendario.
6. ~~Día de corte semanal y política de propinas~~ **Adoptada como valor inicial**: semana lunes–domingo (configurable por salón) y propina 100 % de la especialista; la administradora debe confirmarla, y confirmar si el sueldo fijo es semanal → F03.
7. ~~**Esquema único vs. módulos**~~ **Cerrada: migraciones por módulo** (sin FK entre módulos; `db/…sql` es la referencia). Texto original: `db/…sql` tiene unas 60 claves foráneas compuestas entre tablas de lo que serían módulos distintos (p. ej. `linea_venta` → `servicio`, `especialista`, `regla_comision`, `liquidacion`), y la tabla `decision` es compartida por F08, F09 y F10. `AGENTS.md` regla 2 prohíbe FK entre módulos. Hay que decidir: relajar la regla (misma BD, FK dentro de ella, módulos que hablan por servicios) o rediseñar el esquema. Afecta F00-T7 y a toda la estructura de `persistence/`.
8. ~~Umbral de descuento~~ **Cerrada (2026-12-05): requiere aprobación sobre 10 %**; máximo del salón 50 % → F01-T2.
9. ~~Eventos de cierre de caja~~ **Cerrada: un evento por método aprobado, nombre `cierre_caja.aprobado`** (entidad = id del cierre) → F04-T3, F13.
10. ~~Dónde guardar la causa de un conflicto de sincronización~~ **Cerrada: en el servidor** (tabla `incidencia_sync`, visible en `/web/ventas`) → F05-T2.
11. ~~Aliases aprendidos~~ **Cerrada (2026-12-05): solo sugerir** a partir de filas aceptadas → F06-T2.
12. ~~Pago de ventas importadas sin método~~ **Cerrada: lo elige la administradora al confirmar** y queda registrado → F06-T5.
13. ~~Costos de materiales con vigencia y fuente~~ **Cerrada: historial en `catalog` (`costo_material`)** → F08-T1.
14. ~~Estructura de la recomendación~~ **Cerrada: `jsonb`** en `decision.recomendacion` → F10-T1.
15. ~~Estados de alerta~~ **Cerrada: bastan PENDIENTE y REVISADA** → F12-T3.
16. ~~Proveedor de IA para Insight~~ **Cerrada: sin IA externa** (reglas y plantillas) → F11.

**Diferencias aplicadas en las migraciones respecto de `db/…sql`:** `decision.recomendacion` es `jsonb`; trigger `fn_decision_inmutable`; no se crea la vista `v_ranking_escenario` (lee `salon`); `importacion.mapeo` (jsonb) guarda las columnas confirmadas.

**Cambios propuestos al esquema (no aplicados):** `regla_comision.motivo` y restricción `EXCLUDE` de solapamiento; `tipo_alerta` con conflicto de sincronización; `descuento` con aprobador.
