# offline (Flutter)

**Responsabilidad:** cola persistente por usuaria y pantalla «Sincronización».
**Contrato público (`offline.dart`):** `OfflineController`, `QueueItem`, `QueueStatus`, `SincronizacionPage`.
**Reglas:** se guarda antes de enviar; sin red, 401 o 5xx queda «pendiente»; un rechazo queda en «revisión» con su motivo.
