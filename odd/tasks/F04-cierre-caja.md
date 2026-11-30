# F04 · cierre-caja

**Plataformas:** BE · WEB  **Semana:** 2  **Estado:** T1–T4 implementadas; conteo, historial y aprobación conectados y verificados con datos sintéticos

## Resultado esperado
Cerrar y conciliar la caja diaria: importe esperado vs declarado, diferencia y justificación.
**Métrica:** el 100 % de los cierres de prueba reporta la diferencia correcta.

## Alcance
- Dentro: `CierreCaja` (fecha, esperado por medio de pago, declarado, diferencia, justificación, aprobador), resumen de caja por período.
- Fuera: aviso por n8n (F13).

## Requisitos cubiertos
RF-08 · HU (aviso de cierre, HU-08, en F13) · cap. 10 (K: endpoints de caja)

## Tareas
- [x] **F04-T1 [BE]** `GET /caja/resumen/?desde=&hasta=` consolida cobros por método y descuentos. *RED:* el resumen no coincide con la suma de pagos. *Acept.:* solo cuenta importes confirmados. **Hecho** (`feat/f04-cierre-caja`): módulo `cashier`; `GET /api/v1/caja/resumen/` suma pagos por método y descuentos por día solo de ventas CONFIRMADAS; las anuladas no cuentan. Los lee de `sales` por contrato. **Auditoría 2026-11-26:** Existe: `GET /api/v1/caja/resumen/`: solo ventas CONFIRMADAS, por método y descuentos por día. Falta: Nada. Bloquea: Nada.
- [x] **F04-T2 [BE]** `POST /caja/cierres/` registra declarado, diferencia y justificación **por método de pago** (una fila por salón, fecha y método; hasta 4 por día). *RED:* diferencia ≠ 0 sin justificación. *Acept.:* se rechaza. **Esquema DB:** se guarda `esperado` (snapshot) y `declarado`; la diferencia se calcula. La BD solo exige justificación al **aprobar**; el servicio la exige ya al registrar. Aprobar requiere `CAJA_CERRAR`. **Hecho:** `POST /api/v1/caja/cierres/` guarda una fila por método con `esperado` (foto) y `declarado`; la diferencia se calcula y una diferencia sin justificar se rechaza al registrar. Aprobar (`POST …/<id>/aprobar/`) exige `CAJA_CERRAR`, audita y congela el cierre. **Auditoría 2026-11-26:** Existe: Registro por método con esperado (foto) y declarado; diferencia calculada; justificación obligatoria; aprobación que congela. Falta: Si una especialista puede registrar el conteo (hoy solo `CAJA_CERRAR`); si el esperado incluye propinas. Bloquea: Nada.
- [x] **F04-T3 [BE]** Aprobar el cierre emite `cierre_caja.aprobado` al outbox (el publicador queda en F13). *Acept.:* el evento se persiste en la misma transacción. **Resuelto (decisión 9):** nombre único `cierre_caja.aprobado`. Con un cierre por método, la clave única del outbox `(salon, tipo, entidad_id)` emitiría hasta 4 eventos al día: **Decisión 9 cerrada: se emite un evento por fila (método) aprobada**; la entidad del evento es el id del cierre. **Hecho** (`feat/f04-t3-evento-cierre`): `aprobar_cierre` publica `cierre_caja.aprobado` (uno por método, entidad = id del cierre) en la misma transacción; payload `fecha`, `metodo`, `estado`. Si el evento falla la aprobación se deshace; aprobar dos veces no duplica; el publicador lo entrega (probado con un transporte falso). **Falta:** probarlo contra n8n real (F13-T4).
- [x] **F04-T4 [WEB]** La administración ve el esperado del día y declara el importe por método, con justificación cuando hay diferencia. El historial muestra el snapshot, los pendientes de aprobación y la fecha de aprobación. La administradora confirma cada operación y los métodos aprobados quedan en solo lectura. El flujo también funciona en la PWA de administración.

## Dependencias
F01. El outbox lo cierra F13.

### Integración de T4
- [x] **[WEB]** Registrar conteos y justificaciones por método. *RED:* la pantalla copia el esperado de QR como importe declarado. *Acept.:* el operador declara los importes y el historial muestra la respuesta del API.
- [x] **[WEB]** Aprobar cada método previa confirmación. *RED:* el historial no ofrece la operación de aprobación. *Acept.:* el estado se confirma desde el servidor, permanece tras volver a ingresar y permite reintentar después de un error de red.

## Evidencia
UI (parcial, `feat/f04-ui-cierre-caja`): `pnpm test` 65 pruebas en verde. Dominio: contado Bs 402 contra esperado Bs 412 → falta Bs 10,00, total declarado Bs 682 sobre Bs 692; cuadra y sobra también cubiertos. Pantalla: sin contar no se cierra; con diferencia exige justificación; cerrada queda de solo lectura; sin conexión el botón se deshabilita con explicación. `pnpm lint` y `pnpm build` sin errores. No se inspeccionó visualmente. Desviación del diseño: el efectivo contado empieza vacío (el diseño lo trae precargado en 402) para no simular un conteo que nadie hizo. QR y transferencia se toman iguales a lo esperado.

Backend (`feat/f04-cierre-caja`): `manage.py test` 155 pruebas OK en el contenedor `api` (7 de dominio sin base de datos; 17 de API y base: resumen = suma de pagos, anuladas excluidas, rango, diferencia por método, rechazo sin justificación sin dejar filas, reintento sin duplicar, fecha futura, aprobación y congelación por trigger, 403 con bitácora, 404 entre salones, RLS con SQL crudo). `migrate` aplicado sobre la base de desarrollo. **Decisiones tomadas por defecto, a validar:** el esperado no incluye propinas; el día es el de `fecha_servicio`; hoy solo la administradora registra el cierre. No verificado: la CI en GitHub, la pantalla ni el piloto con cierres reales. Los tests se escribieron junto con el código; no se observó el RED por separado.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.


Evento de cierre (`feat/f04-t3-evento-cierre`): 6 pruebas nuevas (un evento por método, sin duplicado al reaprobar, sin evento si se rechaza la aprobación, la aprobación se deshace si falla el outbox, entrega por el publicador); suite del backend 208 pruebas OK. No verificado: envío a una instancia real de n8n.

**Cierre de T4 (2026-11-30).** Las pruebas de registro, aprobación con respuesta perdida y alcance de los roles fallaron antes de la integración. Pasaron 134 pruebas web, lint y compilación. Pasaron 112 pruebas de caja, notificaciones y ventas sobre PostgreSQL 17.

**Flujo integrado.** Chromium con la compilación de producción registró cuatro métodos en un salón sintético. El servidor calculó diferencias de Bs 5,00 en efectivo y Bs 2,00 en QR con su justificación. Se confirmó cada método y se recuperó la primera aprobación con GET tras perderse la respuesta del POST. Se comprobaron cuatro eventos del outbox para cuatro cierres distintos, las aprobaciones al volver a iniciar sesión y el historial en la PWA a 390 px.

## Siguiente paso
Continuar con F05 para la persistencia y sincronización offline de ventas. Antes del piloto, confirmar si el esperado de caja incluye propinas y quién registra el conteo. El cliente Flutter conserva datos sintéticos. La entrega del evento a n8n queda en F13-T4.
