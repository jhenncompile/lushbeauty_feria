# payroll

**Responsabilidad:** consultar y gestionar la liquidación semanal por especialista. El servidor calcula sueldo fijo, comisiones, propinas, movimientos, neto y excedente. La administradora genera, revisa y aprueba el borrador, descarga PDF/XLSX y registra un pago ya realizado. La especialista consulta sus propias liquidaciones aprobadas o pagadas y descarga su PDF.

**Contrato público (`index.ts`):** `PayrollProvider` y las pantallas `LiquidacionPage`, `DetalleLiquidacionPage`, `AprobadaPage`, `MiLiquidacionPage`, `WebNominaPage`.

**API:** `/api/v1/nomina/`. Las mutaciones requieren conexión. Las descargas solicitan autorización con el token de la sesión. La PWA de especialista usa las rutas de consulta propia.

**Piloto:** el cronómetro dura mientras se mantenga abierta la vista. C.1 exporta inicio, fin y duración. C.2 exporta el identificador de cada línea y la comisión guardada, con columnas para que la persona observadora registre su referencia y la diferencia.

**Eventos:** la aprobación crea `liquidacion.aprobada` en el outbox del servidor. La entrega queda en F13.

**Enlace del aviso:** `/comprobante/:enlace` (`ComprobantePage`) pide ingresar y descarga el PDF si el servidor lo autoriza.
