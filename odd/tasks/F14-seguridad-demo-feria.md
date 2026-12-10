# F14 · seguridad-demo-feria

**Plataformas:** TRANS · todas  **Semanas:** 7-8  **Estado:** T1–T4 hechas; T5 y T6 parciales (requieren personas)

## Resultado esperado
Un sistema que se puede demostrar con seguridad y sin sorpresas ante el jurado.
**Métrica:** los 10 CP y los 7 DSS-CP pasan; el guion de 5 minutos corre completo en el entorno local; checklist del Anexo N al 100 %.

## Alcance
- Dentro: pruebas de aislamiento (RLS), permisos y secretos, datos sintéticos, ambientes separados (dev/demo/piloto), respaldo y restauración verificada, guion y contingencia.
- Fuera: nuevas funciones.

## Requisitos cubiertos
RF-19, RF-20 · RN-06, RN-08 · CP-06 · Anexo N · cap. 14 (guion, riesgos, definición de terminado)

## Tareas
- [x] **F14-T1 [TRANS]** Suite de seguridad: cruce de salones, especialista vs nómina ajena, enlaces vencidos, logs sin datos sensibles. *Acept.:* pasa en CI. Incluir: la RLS con un rol sin privilegios, los triggers (RN-02, RN-04, RN-05, DSS-CP07) probados directo contra la BD, y que una especialista no lee la nómina de otra (la RLS no lo cubre). **Hecho:** pruebas globales (toda ruta exige sesión, RLS forzada en toda tabla con salón, rol sin privilegios, registros sin claves ni tokens) más las de cada módulo; enlaces vencidos en `test_enlace`. Corren en la CI.
- [x] **F14-T2 [TRANS]** Datos ficticios y cuenta demo sin acceso a datos reales de nómina. *Acept.:* la base real nunca se usa en la demo. **Hecho:** `seed_demo` se niega fuera de depuración y en `LUSH_ENTORNO=piloto`; base propia documentada. Depende de configurar el equipo del piloto.
- [x] **F14-T3 [TRANS]** Respaldo y restauración en un entorno de prueba. *Acept.:* se prueba la restauración, no solo el respaldo; tras restaurar siguen activos triggers, RLS y vistas. **Hecho:** `scripts/respaldar.sh` y `scripts/probar_restauracion.sh`, ejecutados sobre la base de desarrollo; coinciden triggers, políticas, restricciones y filas. El esquema no tiene vistas.
- [x] **F14-T4 [TRANS]** Ejecución completa de CP-01..10 y DSS-CP01..07 con evidencia. *Acept.:* informe con aprobado/fallido y causas. **Hecho:** `scripts/informe_casos.py` → `docs/pruebas/informe-casos.md`; 17 casos aprobados con sus límites. Es evidencia automática, no prueba con usuarias.
- [~] **F14-T5 [TRANS]** Guion de 5 minutos (Excel → importar → venta offline → dashboard → What-If → matriz → Insight → aprobación), video de contingencia, teléfono con PWA y cola verificada. *Acept.:* ensayo completo cronometrado. **Parcial:** guion en `docs/demo/guion.md` y planilla de demo. **Falta (requiere personas):** ensayo cronometrado, video, teléfono y responsables.
- [~] **F14-T6 [TRANS]** Definición de terminado por función: UI usable, validaciones, pruebas, permisos y documentación. *Acept.:* checklist firmado por feature. **Parcial:** `docs/pruebas/definicion-de-terminado.md`. **Falta:** las firmas.
- [x] **F14-T7 [WEB+MOB]** *(añadida, 2026-12-05)* Con sesión, el celular de la administradora no muestra datos de maqueta. *RED:* `/hoy`, `/guard`, `/insight`, `/importar` y `/decisiones*` mostraban cifras de ejemplo. *Acept.:* usan el servidor; sin sesión se conserva la maqueta.
- [x] **F14-T8 [WEB]** *(añadida, 2026-12-05)* Auditoría, servicios del Catálogo y usuarias de Ajustes salen del servidor; sin botones que no hagan nada. *RED:* mostraban datos de ejemplo. *Acept.:* con sesión no queda dato de maqueta en esas secciones.
- [x] **F14-T9 [TRANS]** *(añadida, 2026-12-05)* Despliegue en servidor con dominio: Compose de producción, Caddy con HTTPS, gunicorn, límite de intentos de ingreso, IP real tras el proxy y `crear_cuenta`. *Acept.:* `docs/despliegue.md` permite levantar y crear la primera cuenta.
- [x] **F14-T10 [WEB]** *(añadida, 2026-12-05)* Ventas muestra la columna «Estado» completa y la sesión sobrevive a recargar la página (se revalida con `/api/auth/me`). *RED:* sin la sesión guardada, la prueba de restaurar fallaba. *Acept.:* F5 no pide ingresar de nuevo.

## Dependencias
Todas las anteriores. Plan sin IA: la caja funciona aunque Insight esté caído.

## Evidencia
`feat/f14-seguridad` (2026-12-05): ver `docs/pruebas/informe-casos.md`. No verificado: ensayo, teléfono físico, restauración en otro equipo.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

Pantallas conectadas (`feat/f14-t7-pantallas-conectadas`, 2026-12-05): RED observado; `pnpm test` 183, lint y build OK; vistas a 390 px en Brave contra datos de prueba. Límites: las rutas de Decisiones comparten una sola vista; la tabla de Guard se desplaza en horizontal; sin revisor aparte ni teléfono físico.

Auditoría, catálogo y ajustes (`feat/f14-t8-auditoria-catalogo-ajustes`, 2026-12-05): RED observado; `pnpm test` 187, lint y build OK; auditoría y ajustes vistos en Brave; la lista de servicios del catálogo solo por prueba. Límites: sin edición de catálogo; auditoría sin filtro de período (últimos 100) y con nombres de campo técnicos; tope de descuento y combos ocultos con sesión (no hay endpoint).

Despliegue (`feat/f14-t9-despliegue`): RED observado; 437 pruebas de backend OK; compose y Caddyfile validados; imágenes de producción construyen. Sin probar en un servidor real (certificado, reinicio, PWA instalada desde el dominio).

Detalles de demo (`feat/f14-t10-detalles-demo`, 2026-12-05): RED observado; `pnpm test` 190, lint y build OK; Ventas y recarga vistas en Brave. La sesión se guarda en `sessionStorage` (solo la pestaña), no en disco. El botón «Simular sin conexión» solo existe en desarrollo (`import.meta.env.DEV`), no en el build de producción. Sin probar: recarga sin conexión en el celular.

**Historial de muestra** (`feat/f14-seed-muestra`, 2026-12-09): `seed_muestra` carga 14 semanas inventadas en un salón aparte. `manage.py test apps.demo`: 13 pruebas OK. Cargado en la base de desarrollo (705 ventas, 233 cierres, 30 liquidaciones, 3 decisiones, 37 alertas); la segunda corrida creó 0. No verificado: las pantallas en el navegador con estos datos.

**Pantallas sin tanto desplazamiento** (`fix/f14-pantallas-en-viewport`, 2026-12-09): listas y tablas largas se desplazan dentro de su caja, panel, caja y catálogo reacomodados y alertas en fichas en celular. `pnpm test` 190 OK, `lint` y `build` sin errores. Medido con Chromium (1366×650, 1920×960 y 390×780) sobre el salón de muestra: ventas pasó de 89,6 a 1,9 alturas de pantalla; ninguna pantalla medida supera 2,3. No verificado: teléfono físico, lector de pantalla ni revisión por otra persona.

**Segunda pasada** (`fix/f14-pantallas-sin-scroll`, 2026-12-09): secciones en ajustes, catálogo, caja (celular) y el detalle de decisiones; ventas con detalle al lado; total y guardar fijos al registrar. `pnpm test` 190 OK (6 pruebas actualizadas para abrir la sección). En 1366×650 las pantallas web medidas quedan entre 1,0 y 1,3 alturas; en celular, registrar sigue en 2,0 con el botón fijo.

**Tercera pasada** (`fix/f14-alto-segun-ventana`, 2026-12-09): las listas y tablas miden el espacio real de la ventana (`useAltoDisponible`). Web de escritorio sin bajar la página en 1920×960, 1536×730 y 1366×650; en 1280×600 Decisiones excede 23 px. `pnpm test` 190 OK. El celular sigue desplazándose.

## Siguiente paso
Ensayar el guion, grabar el video, probar el teléfono y firmar el checklist.
