# F07 · dashboard-financiero

**Plataformas:** BE · WEB  **Semanas:** 3-4  **Estado:** T1–T4 implementadas (API y web)

## Resultado esperado
Un panel que responde en segundos: cuánto se vendió, cobró, descontó y se debe a las especialistas.
**Métrica:** cada cifra del panel coincide con el reporte fuente (conciliación 100 %).

## Alcance
- Dentro: ventas brutas y netas, descuentos, comisiones estimadas, propinas, pagos por método, cierres pendientes; filtros por período, especialista y servicio; distinción cobrado vs no confirmado.
- Fuera: analítica avanzada y proyecciones.

## Requisitos cubiertos
RF-15 · cap. 08 (centro de inteligencia financiera)

## Tareas
- [x] **F07-T1 [BE]** Consultas agregadas con filtros y permisos. *RED:* el total del panel ≠ suma de pagos confirmados. *Acept.:* ningún importe no confirmado cuenta como cobrado (solo `venta.estado = CONFIRMADA`; el esquema no trae vistas de reporte, las consultas son del módulo). **Hecho** (`feat/f07-dashboard-backend`): módulo `analytics`, `GET /api/v1/analytics/panel/`; solo ventas CONFIRMADAS, y el total coincide con la suma de pagos (por RN-04). Sin tablas nuevas. **Auditoría 2026-11-26:** Existe: `GET /api/v1/analytics/panel/`: solo CONFIRMADAS; total = suma de pagos (probado). Falta: Sin índices específicos: medir con meses de ventas. Bloquea: Nada.
- [x] **F07-T2 [BE]** Una especialista ve solo lo suyo. *RED:* consulta de otra especialista. *Acept.:* se rechaza. **Hecho:** la especialista ve solo lo suyo (el servidor fija su identidad); pedir a otra da 403 y `ACCESO_DENEGADO`. **Auditoría 2026-11-26:** Existe: La especialista ve solo lo suyo; pedir a otra da 403 y bitácora. Falta: Nada. Bloquea: Nada.
- [x] **F07-T3 [WEB]** Tablero con tarjetas, filtros y desglose por método de pago. *Acept.:* cada cifra enlaza a su reporte fuente. **Hecho:** `/web/panel` consume el API con filtros de período y especialista, método de pago y enlaces a ventas, nómina y caja. Límites: sin filtro por servicio (el API no lo ofrece), los enlaces no trasladan el período y «Requiere atención» no se muestra.
- [x] **F07-T4 [WEB]** Estados vacíos y de carga. *Acept.:* cuando no hay datos, el panel lo dice en lugar de mostrar 0 como si fuera real. **Hecho:** estados de carga, error con reintento y «sin datos» según `hay_datos`.

## Dependencias
F01, F03, F04.

## Evidencia
T3/T4 (`feat/f07-web-panel`, 2026-12-05): RED observado; pruebas del cliente con respuestas simuladas, lint y build; en Chromium contra la demo se vio el estado «sin datos». No verificado: las cifras en el navegador (la demo no tiene ventas en el mes en curso) ni la CI.

UI (parcial, `feat/f07-ui-panel`): `pnpm test` 83 pruebas en verde (cifras 2.320 / 2.206 / 114 = 4,9 % / 812,00; total por especialista coincide con las tarjetas; una especialista no accede; la administradora en pantalla ancha entra al panel web). `pnpm lint` y `pnpm build` sin errores. Revisión visual con capturas de Playwright en 390px y 1440px de Hoy, Registrar, Nómina, Panel y Ventas; se corrigieron enlaces subrayados y tablas con saltos de línea. No se revisó visualmente Descuento, Guardado, Caja ni Sincronización. Las cifras son del diseño, no del salón. F07-T4 (vacíos y carga) no se hizo.

Backend (`feat/f07-dashboard-backend`): `manage.py test` 174 pruebas OK en el contenedor `api` (7 de dominio sin base de datos; 12 de API: total = suma de pagos por método, anuladas excluidas, comisión del snapshot, filtro por especialista, «sin datos», rangos inválidos, lector, aislamiento entre salones, 401, y la especialista que solo ve lo suyo con 403 y bitácora al pedir a otra). No verificado: la CI en GitHub, la pantalla contra el API real, ni el rendimiento con meses de ventas (las consultas agregan en la base, sin índices nuevos). Dos errores míos de aritmética y de orden en los tests se corrigieron; el código no cambió. Tests escritos junto con el código, sin observar el RED por separado.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

2026-12-05 (`feat/f07-filtro-servicio`): filtro por servicio en API y web, pedido por la usuaria. RED y GREEN.

## Siguiente paso
El filtro por servicio ya está integrado (`feat/f07-filtro-servicio`). Sin pendientes de código.
