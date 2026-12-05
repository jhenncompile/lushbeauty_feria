# analytics

**Responsabilidad:** panel financiero de la administradora: ventas brutas, cobrado neto, descuentos, comisiones estimadas, propinas, cobrado por método y por especialista, y lo que requiere atención.

**Contrato público (`index.ts`):** `WebPanelPage`.

**Dependencias:** solo `shared` (`layout`, `money`, `ui`). Los enlaces a otras pantallas usan las rutas de `shared/layout`, no importan otros módulos.

**Reglas puras (`domain/metrics.ts`):** porcentajes con enteros (barras en % entero; descuentos con un decimal).

**Eventos:** no emite. Con backend consumirá las ventas confirmadas y los cierres (F07-T1/T2).

**Estado:** con sesión, `/web/panel` consume `GET /api/v1/analytics/panel/` (`api/panel.ts`, `pages/PanelConectado.tsx`) con filtros de período y especialista, estados de carga y «sin datos», y enlaces a ventas, nómina y caja para la administradora. Los enlaces abren la pantalla, sin trasladar el período. Sin sesión se muestra la maqueta rotulada «Ilustrativo».

**Pendiente:** filtro por servicio (el API no lo ofrece) y el bloque «Requiere atención» con datos reales.

El panel filtra también por servicio (`servicio_id`); con ese filtro no hay desglose por método de pago.
