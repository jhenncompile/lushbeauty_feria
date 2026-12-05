# insight

**Responsabilidad:** Lush Insight en la PWA (F11). La web (`/web/insight`) usa el API cuando hay sesión; la pantalla móvil y la maqueta sin sesión siguen con respuestas de ejemplo: asistente de consultas financieras de **solo lectura**.

**Contrato público (`index.ts`):** `InsightPage`, `WebInsightPage`.

**Dependencias:** `shared/layout` y `shared/ui`. No importa otros módulos.

**Reglas puras (`domain/answer.ts`):** responde solo con cifras de reportes predefinidos (descuentos por servicio, QR de la semana); ante cualquier otra cosa responde «Información insuficiente» y no inventa. Se prueba sin React.

**Invariantes de UI:** no escribe datos, no autoriza pagos, no muestra la nómina de otras especialistas; cada respuesta enlaza al reporte de origen.

**Web conectada:** `api/insight.ts` y `pages/InsightConectado.tsx`. La conversación vive solo en la pantalla.

**Eventos:** no emite ni consume.
