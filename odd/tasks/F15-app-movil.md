# F15 · App móvil Flutter conectada

**Objetivo:** que las pantallas de `Mobile/lushbeauty` usen el API real y permitan registrar ventas sin internet. Pedido por el usuario el 2026-12-09; Android por cable USB.

## Tareas
- [x] T1 Cliente HTTP, almacenamiento local y permisos de Android
- [x] T2 Ingreso real; el rol lo da el servidor
- [x] T3 Registrar, descuento y guardado
- [x] T4 Cola persistente por usuaria, con revisión de rechazos
- [x] T5 Hoy según `caja/resumen`
- [x] T6 Mi liquidación
- [x] T7 Cierre de caja con los 4 métodos y aprobación
- [x] T9 Clienta opcional al registrar (decidido el 2026-12-09)
- [ ] T8 Prueba en un teléfono real (modo avión, cerrar la app, reconectar: una sola venta)

## Fuera de alcance
iOS, nómina de administradora, decisiones, PDF del comprobante, alta de clientas y aprobación remota de descuentos.

## Decisiones (2026-12-09)
Clienta opcional; descuentos sobre 10 % los registra la administradora; en la feria, cable USB.

## Evidencia
`flutter analyze` sin avisos y `flutter test` 23/23 con un servidor falso. Contra el API real con el salón de muestra: ingreso, venta con tarjeta confirmada (comisión devuelta por el servidor), liquidaciones y resumen de caja. Las pruebas se escribieron después del código, no antes.

## Siguiente paso
`./scripts/instalar_app.sh` con el teléfono conectado y hacer T8.
