# guard

**Responsabilidad:** Lush Guard en la PWA (F12). La web (`/web/guard`) usa el API cuando hay sesión; la pantalla móvil y la maqueta sin sesión siguen con alertas de ejemplo: alertas por reglas con dato observado, umbral y estado de revisión.

**Contrato público (`index.ts`):** `GuardPage`, `WebGuardPage`.

**Dependencias:** `shared/layout` y `shared/ui`. No importa otros módulos.

**Reglas puras (`domain/alerts.ts`):** contar pendientes y marcar una alerta pendiente como revisada guardando quién lo hizo.

**Invariantes de UI:** una alerta pide revisión, no acusa; las reglas muestran su umbral; el detector estadístico se rotula «Experimental». Marcar revisada no borra la alerta.

**Web conectada:** `api/alertas.ts` y `pages/GuardConectado.tsx`: analizar un período, filtrar por estado y marcar como revisada.

**Eventos:** no emite ni consume.
