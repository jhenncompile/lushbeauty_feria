# sales

**Responsabilidad:** registrar ventas y pagos, mostrar el resumen del día y listar y anular ventas.

**Contrato público (`index.ts`):** `SalesProvider` y las pantallas `HoyPage`, `RegistrarPage`, `DescuentoPage`, `GuardadoPage`, `WebVentasPage`.

**Registro con sesión real:** la administradora elige servicios, especialistas y clienta en el catálogo del salón. Puede agregar líneas y dividir pagos. La especialista usa su ficha activa y registra una línea con un método desde la PWA. Ambas envían a `POST /api/v1/ventas/` y muestran los importes y la comisión guardados por el servidor. Mientras se reintenta una respuesta incierta se conserva el cuerpo original, incluido `uuid_cliente`.

**Validación:** el borrador suma centavos enteros, exige motivo para descuentos y valida el cuadre de los pagos. La propina se registra por línea con su propio método y se suma en la liquidación. El servidor valida las reglas de descuento y calcula el importe y el snapshot de comisión. El listado muestra los importes históricos y conserva las ventas anuladas.

**Dependencias:** contratos HTTP de ventas y catálogo y API pública de `identity`. `HoyPage` y las vistas de ejemplo sin sesión real conservan datos sintéticos. El registro sin conexión corresponde a F05.

**Eventos:** ninguno.

**Rechazos de sincronización:** `components/ConflictosSync.tsx` los lista en `/web/ventas` (F05-T2).
