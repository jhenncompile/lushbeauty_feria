# offline

**Responsabilidad:** guardar ventas de especialista en IndexedDB, enviar pendientes y mostrar el estado de la cola en la PWA.

**Contrato público (`index.ts`):** `OfflineProvider`, `useOfflineQueue`, `readCatalog`, `writeCatalog`, `SincronizacionPage` y el contrato `SendSale`. La composición de la aplicación conecta el envío al API de ventas.

**Persistencia y envío:** cada venta se guarda antes del primer envío con su UUID, fecha de servicio e importe esperado. La cola y el catálogo de registro se aíslan por salón y cuenta. Los reintentos conservan el cuerpo y el UUID. Una confirmación elimina el cuerpo de la copia local y conserva el estado. Los conflictos se muestran en revisión local a la espera de la decisión 10 del ODD.

**Sesión local:** la pestaña puede recuperar la cola y registrar con el catálogo ya cargado. El token vive en memoria. Si el navegador se cierra por completo, la sincronización se reanuda al ingresar con la misma cuenta. Las rutas financieras requieren una sesión de servidor.

**Service Worker:** precarga la aplicación compilada. Las respuestas del API quedan fuera de su caché. Los cierres, las aprobaciones y los cambios de políticas se hacen en línea.
