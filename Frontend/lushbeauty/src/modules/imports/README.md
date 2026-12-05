# imports

**Responsabilidad:** importador de planillas Excel en la PWA (F06). La web (`/web/importar`) usa el API cuando hay sesión; las pantallas móviles y la maqueta sin sesión siguen con datos sintéticos: mapear columnas, revisar correcciones propuestas fila por fila y confirmar.

**Contrato público (`index.ts`):** `ImportarCargarPage`, `ImportarRevisarPage`, `WebImportarPage`.

**Dependencias:** `shared/layout` y `shared/ui`. No importa otros módulos.

**Reglas puras (`domain/review.ts`):** el conteo (aceptadas, por revisar, rechazadas) sale de las decisiones; confirmar solo con cero pendientes.

**Invariantes de UI:** nada se guarda hasta confirmar; un descuento sin motivo exige elegir motivo para aceptarse; el resultado de cada decisión se dice con palabras. La comisión de la planilla no se importa: se recalcula.

**Web conectada:** `api/importar.ts` y `pages/ImportarConectada.tsx`: cargar y mapear, retomar cargas, aceptar o rechazar filas y confirmar con aviso. La corrección manual es elegir servicio, método y especialista (también una para las filas que no la indican); los importes de la planilla no se editan.

**Eventos:** no emite ni consume.

**Precios anteriores:** las filas aceptadas con otro precio se pueden marcar para usar el de la planilla.

**Combos:** «Dividir fila» (`components/DividirFila.tsx`) reparte lo cobrado entre varios servicios; una división conocida llega propuesta.
