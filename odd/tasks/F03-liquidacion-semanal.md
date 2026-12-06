# F03 · liquidacion-semanal

**Plataformas:** BE · WEB · MOB  **Semana:** 2  **Estado:** T1–T7 implementadas y verificadas con datos sintéticos; pendiente el piloto

## Resultado esperado
Generar, verificar y aprobar la liquidación semanal por especialista, con comprobante, en una fracción del tiempo actual.
**Métrica:** tiempo de liquidación semanal vs línea base retrospectiva (Hi principal); errores de cálculo vs línea base.

## Alcance
- Dentro: propinas y deducciones, liquidación `borrador → verificada → aprobada`, versionada e inmutable tras aprobar, PDF por especialista, exportación XLSX, vista propia de la especialista, instrumentación de tiempos.
- Fuera: envío automático (F13).

## Requisitos cubiertos
RF-06, RF-07, RF-09 · RN-05, RN-06, RN-08 · HU-04, HU-09

## Tareas
- [x] **F03-T1 [BE]** *(reducida)* Deducciones con motivo sobre `movimiento_nomina`; la propina ya es columna de `linea_venta` (`propina`, `metodo_propina`), no una entidad aparte. *RED:* deducción sin motivo o con monto positivo. *Acept.:* se rechaza (la BD ya lo exige; el servicio da el mensaje). **Hecho** (`feat/f03-liquidacion-base`): `POST /api/v1/nomina/deducciones/` con tipo `ADELANTO`/`FALTA`/`MATERIAL`, monto negativo y motivo obligatorio (positivo o sin motivo se rechaza, y la base lo vuelve a exigir); auditada, sin borrado, no acepta semanas aprobadas.
- [x] **F03-T2 [BE]** `POST /liquidaciones/generar/` crea el borrador para el período; `Detalle` reproducible por concepto. *RED:* el total no coincide con la suma de comisiones + propinas − deducciones. *Acept.:* total verificable. **Esquema DB:** la fórmula incluye el sueldo fijo: `neto − excedente = sueldo_fijo + comisión + propina + movimientos`. Si el total es negativo, `neto = 0` y la diferencia queda como `excedente` (que pasa al período siguiente como movimiento `EXCEDENTE`). Una línea se liga a una liquidación con `liquidacion_id`; la clave `(salon, especialista, periodo_inicio)` es única. El día de corte sigue abierto (decisión 6). **Hecho (una especialista por llamada):** `POST /api/v1/nomina/liquidaciones/generar/` crea o recalcula el borrador de la semana; fórmula con sueldo fijo, comisión, propina y movimientos; excedente y arrastre `EXCEDENTE`; detalle por línea y movimiento reproducible; el total cuadra con la restricción de la base. **Decisión 6 adoptada como valor inicial** (semana lun–dom configurable por salón; propina 100 % de la especialista). **Falta:** generar para todas las especialistas a la vez.
- [x] **F03-T3 [BE]** `POST /liquidaciones/{id}/aprobar/` y congelación. *RED:* editar una liquidación aprobada. *Acept.:* se rechaza; la corrección genera ajuste auditado (RN-05). **Esquema DB:** aprobada, solo cambian `estado` (→ PAGADA) y `comprobante_url`; aprobar exige `LIQUIDACION_APROBAR`. Agregar a esta tarea el paso «marcar pagada». **Hecho** (`feat/f03-t3-aprobar-congelar`): `POST …/liquidaciones/<id>/aprobar/` recalcula, liga líneas y movimientos, congela (RN-05, y la base lo impide), audita y deja `liquidacion.aprobada` en el outbox en la misma transacción; `POST …/<id>/pagar/` (APROBADA → PAGADA, con comprobante). Anular una venta ya liquidada ya no se bloquea: la semana aprobada queda intacta y una semana posterior descuenta la comisión y la propina de esa línea como `AJUSTE`, una sola vez. **Falta:** el comprobante PDF (T4) y probar el evento contra n8n (F13-T4).
- [x] **F03-T4 [BE]** PDF por especialista y XLSX. *Acept.:* HU-04, un PDF por especialista; solo accesible a su destinataria (RN-08). **Hecho** (`feat/f03-t4-pdf-xlsx`): comprobante PDF con ReportLab (administradora y destinataria; solo aprobada o pagada) y resumen XLSX con `openpyxl` (solo administradora, filtro por período); RN-08: el PDF ajeno da 403 y `ACCESO_DENEGADO`; cada descarga deja `EXPORTAR` en la bitácora. **Falta:** el enlace temporal para enviarlo (F13-T3) y la vista que lo descargue.
- [x] **F03-T5 [WEB]** La administradora genera y revisa un borrador por especialista, consulta importes y movimientos del servidor, registra deducciones con motivo, aprueba y registra un pago ya efectuado. Descarga el PDF y el resumen XLSX. Ventas registra propinas por línea con su método de pago para incluirlas en nómina.
- [x] **F03-T6 [MOB]** «Mi liquidación» consulta solo los endpoints de la destinataria en la PWA, muestra las semanas aprobadas o pagadas y permite descargar su PDF autorizado. CP-06 devuelve 403 y registra `ACCESO_DENEGADO` ante una consulta ajena. Flutter conserva sus datos sintéticos.
- [x] **F03-T7 [TRANS]** La vista de administración permite iniciar y detener un cronómetro. Exporta C.1 con inicio, fin y duración, y C.2 con el identificador de cada línea, la comisión guardada y columnas para completar la referencia manual. Pendiente aplicar las fichas a la línea base y al piloto.
- [x] **F03-T8 [BE+WEB]** *(añadida, 2026-12-05)* Ventas que llegan tarde. *RED:* venta registrada con su semana ya aprobada; el borrador siguiente no la trae y su comisión no se paga nunca. *Acept.:* entra en la siguiente liquidación, en «Servicios de semanas anteriores» (pantalla y PDF), se paga una sola vez y la semana aprobada no cambia. Decisión del usuario.

## Dependencias
F01, F02. **Validación antes del piloto:** confirmar corte semanal, propinas, periodicidad del sueldo fijo y ajustes con la administradora. La interfaz usa períodos e importes del servidor.

### Pruebas de integración y piloto
- [x] **[WEB]** Generar, revisar, registrar deducciones, aprobar y descargar desde el API. *RED:* la interfaz autenticada no envía el borrador ni sus deducciones. *Acept.:* lista y detalle reflejan los importes y estados del servidor.
- [x] **[MOB]** Consultar liquidaciones propias y descargar su PDF con autorización. *RED:* la vista usa el nombre del usuario y datos en memoria. *Acept.:* consume solo el API de vista propia.
- [x] **[TRANS]** Cronometrar el proceso y exportar C.1/C.2 usando datos del servidor para la conciliación. La línea base y las referencias se levantan durante el piloto.

## Evidencia
UI (parcial, `feat/f03-ui-liquidacion`): `pnpm test` 52 pruebas en verde. Dominio: comisión de Paty Bs 161,00 sobre lista vs Bs 154,70 sobre cobrado (diferencia Bs 6,30), neto Bs 146,00 y total Bs 817,00. Pantallas: aprobar lleva a «aprobada»; sin conexión el botón queda deshabilitado con explicación; el aviso fallido se reintenta sin tocar la liquidación; una especialista solo ve su neto y no puede abrir `/nomina`. `pnpm lint` y `pnpm build` sin errores. No se inspeccionó visualmente. Limitación: solo Paty tiene detalle por línea en los datos sintéticos; Katherine y Marisol muestran el resumen y un aviso.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

Backend (`feat/f03-liquidacion-base`): `manage.py test` 249 pruebas OK en el contenedor `api` (12 de dominio sin base de datos: períodos con cualquier día de corte, fórmula, excedente, validación de deducciones; 21 de API y base: deducciones, total verificable, solo confirmadas y de esa especialista, regenerar sin duplicar, el borrador no bloquea anular, excedente que pasa a la semana siguiente, semana aprobada no se recalcula, día de corte del salón, líneas sin comisión, permisos con bitácora, aislamiento, RN-05 y `neto` que no cuadra). `migrate` aplicado en desarrollo. No verificado: la CI en GitHub, ni que el sueldo fijo sea semanal, ni con datos reales de una semana. Tests escritos junto con el código, sin observar el RED por separado.

Aprobación (`feat/f03-t3-aprobar-congelar`): 21 pruebas nuevas (`payroll/tests/test_aprobacion.py`: congelación de líneas y movimientos, recálculo al aprobar, detalle de la aprobada, 409 al reaprobar, permisos y aislamiento, auditoría y evento sin importes, deshacer todo si falla el evento, entrega por el publicador, inmutabilidad en la base, pago con comprobante, ajustes por venta anulada sin duplicar) y una de `sales` actualizada (anular una venta liquidada ya es posible); suite del backend 270 pruebas OK. No verificado: envío a n8n real, la CI en GitHub, ni el ajuste con una semana real de datos.

Vista propia (`feat/f03-t6-mi-liquidacion`): 9 pruebas nuevas (`payroll/tests/test_propia.py`: ve la suya con detalle, CP-06 con bitácora y sin filtrar datos, el listado excluye ajenas y borradores, id inexistente igual que ajeno, otro salón, especialista sin ficha, administradora y lector sin vista propia, 401, rutas de administración cerradas); suite del backend 279 pruebas OK. Supuesto sin validar: la especialista no ve borradores. No verificado: con la UI ni la CI en GitHub.

Documentos (`feat/f03-t4-pdf-xlsx`): 16 pruebas nuevas (`payroll/tests/test_documentos.py`: formato de dinero, neutralización de fórmulas, XLSX con números y fechas reales, PDF de una aprobada con los datos de su destinataria, la especialista sin datos de otra, RN-08 con bitácora, borrador sin comprobante, otro salón, 401/404, `EXPORTAR` sin contenido, XLSX con filtro y permisos); suite del backend 295 pruebas OK. Revisé a mano una imagen del PDF generado: es legible y ordenado. No verificado: en Excel real ni en una impresora, tipografías con caracteres fuera de Latin-1 (p. ej. nombres con emojis o escrituras no latinas), ni la CI en GitHub.

**Cierre (2026-11-30).** Las pruebas de interfaz fallaron antes de la integración y pasan con el API conectado. Pasaron 133 pruebas web, lint y compilación. Pasaron 133 pruebas de nómina y ventas sobre PostgreSQL 17.

**Flujo integrado.** Chromium ejecutó la compilación de producción contra un salón sintético. Se registró una venta de Bs 120 más Bs 5 de propina, se generó el borrador y se registró Bs 2,50 de deducción. Se verificaron la aprobación, el registro del pago, el PDF de administración, el XLSX del período y el contenido de los CSV C.1 y C.2. La PWA a 390 px mostró solo la liquidación propia y descargó su PDF. El API devolvió 403 al solicitar otra liquidación del mismo salón. El cronómetro se reinicia al salir de la vista.

Ventas tardías (`fix/f03-ventas-tardias`, 2026-12-05): el fallo se halló probando a mano (Bs 126 sin liquidar en datos de prueba). RED observado en API y web; `apps.payroll` 88 pruebas OK; `pnpm test` 172, lint y build OK. En Brave, el borrador recalculado de la semana siguiente mostró los Bs 126. No verificado: PDF a la vista, teléfono. La revisión visual la hizo quien escribió el cambio.

## Siguiente paso
Pendientes observados, sin arreglar: (a) un borrador guardado muestra totales antiguos hasta «Recalcular» (aprobar sí recalcula, pero la confirmación enseña el neto viejo); (b) por lectura de código, un `AJUSTE` o `EXCEDENTE` fechado en una semana cuyo borrador nunca se aprueba podría no entrar en semanas posteriores; falta reproducirlo.

Completar F04-T4 con la aprobación del cierre de caja desde la web. En el piloto, confirmar las reglas de negocio y levantar las fichas C.1/C.2 para comparar duración e importes con la línea base. La administración genera una especialista por vez. F13 usará los comprobantes para el envío autorizado.
