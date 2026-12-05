# F12 · lush-guard

**Plataformas:** BE · WEB  **Semana:** 7  **Estado:** T1–T4 implementadas; T5 (opcional) sin hacer  **Recorte:** reglas sí; ML solo como prueba de concepto

## Resultado esperado
Alertas explicables basadas en reglas que ayudan a revisar anomalías sin acusar a nadie.
**Métrica:** cada alerta indica regla, dato observado, umbral y estado; falsos positivos documentados.

## Alcance
- Dentro: reglas configurables (descuento sobre lo autorizado, pago sin método, total ≠ pagos, servicio sin catálogo, edición tardía de liquidación cerrada, reintento con clave repetida), estados de revisión.
- Fuera: Isolation Forest desplegado (solo experimento etiquetado si hay historial suficiente).

## Requisitos cubiertos
RF-17 · HU-07 · RN-07 · `GET /api/v1/alertas/`

## Tareas
- [x] **F12-T1 [BE]** *(reducida)* Reglas fijas en código, una por `tipo_alerta` (6 tipos: DESCUENTO_EXCEDIDO, PAGO_DESCUADRADO, DIFERENCIA_CAJA, SIN_CATALOGO, EDICION_TARDIA, CLAVE_REPETIDA); el esquema no tiene tabla de reglas, solo `salon.descuento_maximo`. Regla, valor y umbral van en `alerta.detalle`. *RED:* descuento superior al umbral. *Acept.:* genera alerta con regla, valor y umbral. **Hecho:** módulo `guard` con seis reglas; el análisis es a pedido.
- [x] **F12-T2 [BE]** Alertas sin efecto contable. *RED:* una alerta intenta modificar una venta. *Acept.:* RN-07, solo se marca revisión. **Hecho:** solo lee por contratos; probado que ventas y pagos no cambian.
- [x] **F12-T3 [BE]** Estados (pendiente, en revisión, resuelta) y permisos. *Acept.:* HU-07, se puede marcar como revisada. **Esquema DB (reducida):** solo hay PENDIENTE y REVISADA; «en revisión» y «resuelta» requerirían un cambio al esquema (decisión 15). Las alertas se escriben en una transacción aparte: si la operación que las causó hace rollback (p. ej. un trigger rechaza), la alerta se perdería. **Hecho** (decisión 15: PENDIENTE y REVISADA); permiso `ALERTA_REVISAR`.
- [x] **F12-T4 [WEB]** Bandeja de alertas. *Acept.:* la copia no usa lenguaje de culpa («conducta indebida»). **Hecho:** `/web/guard` conectada.
- [ ] **F12-T5 [BE]** *(opcional)* Notebook experimental de Isolation Forest con casos etiquetados. *Acept.:* queda marcado «prueba de concepto». **Auditoría 2026-11-26:** Existe: Nada. Falta: Notebook experimental (opcional). Bloquea: Datos etiquetados.

## Dependencias
F01, F03.

## Evidencia
`feat/f12-lush-guard` (2026-12-05): pruebas de reglas y API (sin duplicados, contabilidad intacta, clave reutilizada, permisos, aislamiento); web con RED y GREEN, lint y build; análisis de la API real revertido (0 hallazgos en la demo) y pantalla vista en Chromium. Las pruebas del backend se escribieron antes del código pero no se ejecutaron en rojo. No verificado: CI, volumen grande ni las reglas de pago descuadrado, servicio sin catálogo y edición tardía de extremo a extremo (las dos primeras la base casi no permite provocarlas).

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

## Siguiente paso
T5 solo si hay datos etiquetados. Añadir a la demo un caso que genere alertas (F14-T5).
