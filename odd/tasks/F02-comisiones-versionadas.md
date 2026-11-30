# F02 · comisiones-versionadas

**Plataformas:** BE · WEB  **Semana:** 2  **Estado:** T1–T4 implementadas y verificadas con datos sintéticos

## Resultado esperado
La comisión de cada línea se calcula con la regla vigente al vender y nunca se recalcula hacia atrás.
**Métrica:** diferencia entre comisión del sistema y cálculo manual de referencia = Bs 0,00 (ficha C.2).

## Alcance
- Dentro: `ReglaComision` con porcentaje, base (lista o neto), vigencia y motivo del cambio; snapshot de tasa y política en cada `LineaVenta`.
- Fuera: simulación de políticas (F08).

## Requisitos cubiertos
RF-05 · RN-02 · HU-03 · CP-02, CP-09

## Tareas
- [x] **F02-T1 [BE]** Entidad versionada `ReglaComision` (porcentaje, base, `fecha_inicio`, motivo). *RED:* dos reglas con vigencia solapada. *Acept.:* se rechaza el solapamiento. **Esquema DB (huecos):** `regla_comision` no tiene `motivo` (lo pide HU-03) ni una restricción de no solapamiento, aunque la extensión `btree_gist` está cargada y sin uso. Propuesta de cambio al esquema: columna `motivo` y `EXCLUDE USING gist (salon_id WITH =, coalesce(especialista_id, uuid_nil) WITH =, daterange(vigente_desde, vigente_hasta, '[]') WITH &&)`. La regla de precedencia (específica antes que general) va en `domain/`. **Hecho** (`feat/f02-comisiones-versionadas`): módulo `commissions`, tabla `regla_comision` con `motivo`; la superposición se rechaza en el dominio y en la base (`EXCLUDE` con `btree_gist`). Una versión nueva cierra la abierta del ámbito el día anterior. **Auditoría 2026-11-26:** Existe: Módulo `commissions`: `regla_comision` con motivo y `EXCLUDE` contra solapes. Falta: Nada. Bloquea: Nada.
- [x] **F02-T2 [BE]** Cálculo por línea con snapshot. *RED:* CP-02 (35 % sobre lista Bs 120 → Bs 42,00). *Acept.:* se guardan tasa, base y política aplicada en la línea. **Esquema DB:** la línea guarda `regla_comision_id`, `base_comision` y `tasa_comision`; la base se elige por regla (enum `PRECIO_LISTA`/`PRECIO_COBRADO`), lo que cubre la decisión 2 sin fijarla globalmente. **Hecho:** `sales` guarda `regla_comision_id`, `base_comision`, `tasa_comision` y `comision` en cada línea; la base verifica la fórmula (`ck_linea_venta_07`). CP-02 (35 % sobre lista Bs 120 → Bs 42,00) pasa. Se usa la regla vigente el día del servicio. **Auditoría 2026-11-26:** Existe: Snapshot por línea (regla, base, tasa, comisión) y fórmula verificada por la base; CP-02 pasa. Falta: Las ventas anteriores a F02 tienen el snapshot nulo (no se les inventó comisión). Bloquea: Nada.
- [x] **F02-T3 [BE]** Inmutabilidad histórica. *RED:* CP-09, modificar una política ya aplicada. *Acept.:* las ventas históricas no se recalculan. **Hecho:** CP-09: cambiar la política no toca ventas pasadas, y la línea y la regla publicada son inmutables por trigger. **Auditoría 2026-11-26:** Existe: CP-09: cambiar la política no recalcula; trigger impide editar o borrar una regla publicada. Falta: Nada. Bloquea: Nada.
- [x] **F02-T4 [WEB]** En «Catálogo y reglas», la administradora publica una versión general o por especialista con porcentaje, base, fecha de inicio y motivo. El historial muestra versiones vigentes, futuras y anteriores. Después del alta se vuelve a consultar el API para mostrar el cierre de la versión anterior. Si se rechaza la publicación, se conservan los campos del formulario.

## Dependencias
F01. **Validación antes del piloto:** la administradora debe confirmar porcentaje y base para cada regla real. El formulario pide que elija explícitamente entre lista e importe cobrado.

### Cierre de T4
- [x] **[WEB]** Mostrar versiones generales y por especialista, con vigencia y motivo. Publicar una versión con porcentaje, base, inicio y motivo elegidos por la administradora. *RED:* la pantalla autenticada no lee el historial ni envía una nueva versión. *Acept.:* tras publicar se consulta el historial actualizado y se conserva la versión anterior con su cierre. Si el API rechaza el cambio, se conservan los campos del formulario.

## Evidencia
UI (parcial, `feat/f02-ui-catalogo-politicas`): `pnpm test` 34 pruebas en verde (la pantalla lista los 6 servicios y muestra 35 % y 10 % rotulados como ilustrativos; una especialista no accede), `pnpm lint` y `pnpm build` sin errores. No se inspeccionó visualmente. Los valores 35 % «sobre lista» y 10 % son del diseño, no decisiones de negocio (decisiones abiertas 2 y 6).

Backend (`feat/f02-comisiones-versionadas`): `manage.py test` 131 pruebas OK en el contenedor `api` (20 de dominio sin base de datos, incluida CP-02; 14 de API y base de `commissions`: versionado, motivo, 403 con bitácora, aislamiento, `EXCLUDE`, trigger de inmutabilidad, RLS; 8 de `sales` sobre el snapshot, regla propia vs. general, vigencia por día, venta sin regla y fórmula en la base). `migrate` y `seed_demo` verificados sobre la base de desarrollo. **Decisión 2:** se resolvió *por regla* (cada versión elige `PRECIO_LISTA` o `PRECIO_COBRADO`); los porcentajes de la demo son de ejemplo y la administradora debe confirmar cuál usa. No verificado: la CI en GitHub, la pantalla (T4) ni la métrica contra un cálculo manual real de la ficha C.2. Las 3 ventas demo anteriores a F02 de una base ya sembrada quedan sin comisión (snapshot nulo); una base nueva no tiene ese caso. Los tests se escribieron junto con el código; no se observó el RED por separado.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

**Cierre de T4.** Las dos pruebas de interfaz fallaron antes del cambio y pasan al conectar el API. Cubren publicación general, consulta de la versión anterior cerrada y rechazo de una versión por especialista sin perder sus datos. Pasaron 131 pruebas web, lint y compilación. Sobre PostgreSQL 17 pasaron las 88 pruebas de `commissions` y `sales`.

**Flujo integrado con Chromium.** Una venta sintética con Bs 120 de lista y Bs 112 cobrados guardó Bs 42,00 de comisión. Se publicó desde «Catálogo y reglas» una regla de 37,25 % sobre cobrado y se comprobó en el historial el motivo y el fin de la regla anterior. La primera venta conservó Bs 42,00 y una venta nueva con el mismo cobro guardó Bs 41,72. Los porcentajes se usaron exclusivamente en la base de prueba.

## Siguiente paso
Continuar con F03-T5 y F03-T6 para conectar las vistas de liquidación al API. Para el piloto, confirmar las políticas reales con la administradora y medir la diferencia contra el cálculo manual en la ficha C.2.
