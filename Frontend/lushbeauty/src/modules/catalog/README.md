# catalog

**Responsabilidad:** servicios con precio de lista y duración, combos y reglas de comisión y descuento vigentes.

**Contrato público (`index.ts`):** `listServices()`, `listCombos()`, `getPolicy()`, `WebCatalogoPage`, tipos `CatalogService` e `IllustrativePolicy`.

**Eventos:** no emite ni consume (fase de UI).

Con una sesión real, «Catálogo y reglas» muestra y publica las políticas de comisión con el módulo `commissions`. La muestra de servicios, combos y descuento usa datos sintéticos. También registra y muestra los costos de materiales con vigencia y fuente (`components/CostosMateriales.tsx`).
