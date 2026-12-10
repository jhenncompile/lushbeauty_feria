# Informe de pruebas de punta a punta y análisis del sistema

Fecha: 09/12/2026. Commit probado: `3dae553`. Datos: ficticios (`seed_demo`, `seed_muestra`), en una base aparte que se destruyó al terminar. La base de trabajo se respaldó antes y no se modificó. No se corrigió código.

Equipo: laptop (API y web en Docker), Samsung SM-S906E con Android 16 por USB (PWA en Chrome y app Flutter).

## 1. Resumen

El núcleo funciona: registrar ventas, comisiones por snapshot, permisos por rol, aislamiento entre salones, sin duplicados al sincronizar (PWA y app en teléfono real), nómina, importación, ciclo de decisiones y avisos por n8n.

Antes de la feria conviene resolver tres cosas:

1. El cierre de caja puede aprobarse con un «esperado» desactualizado (H1).
2. No se pueden crear clientas, especialistas, usuarias ni servicios desde ninguna pantalla (H2).
3. Lush Insight dice que no hay datos cuando sí hay alertas, a partir de las 20:00 (H3).

### Pruebas automáticas

| Área | Resultado |
|---|---|
| Backend | 441 de 441 |
| Web (Vitest) y ESLint | 190 de 190, sin errores |
| App Flutter y `flutter analyze` | 23 de 23, sin errores |
| Build de producción web | Correcto |

## 2. Estado por funcionalidad

«Bien» significa probado a mano o con script en esta sesión. «Parcial» indica qué faltó.

| Funcionalidad | API | Web | PWA (teléfono) | App (teléfono) |
|---|---|---|---|---|
| Ingreso y roles | Bien | Bien (3 roles) | Bien | Bien (admin y especialista) |
| Registrar venta | Bien | Bien | Bien | Bien, ver M4 |
| Descuentos 10 % y 50 % | Bien | Parcial: solo formulario | No probado | Bien: bloquea 33 % a especialista |
| Anular venta | Bien | Bien | No aplica | No aplica |
| Sin conexión y sincronización | Bien (idempotente) | No aplica | Bien, ver M3 | Bien |
| Rechazos de sincronización | Bien | Bien: se listan | No probado | No probado |
| Cierre de caja | Bien, ver H1 | Bien: guardar conteo | No probado | Bien: aprobar |
| Nómina | Bien | Bien: aprobar, pagar, PDF | Bien: «Mi liquidación» | Bien: «Mi liquidación» |
| Comisiones versionadas | Bien | Bien: publicar versión | No aplica | No aplica |
| Catálogo y costos | Bien | Parcial: solo lectura de servicios, ver H2 | No aplica | Solo lectura |
| Importar planilla | No probado aparte | Bien: revisar y crear 3 ventas, ver M5 | No aplica | No aplica |
| Panel financiero | Bien | Bien | No probado | «Hoy»: bien |
| Decisiones | Bien (permisos) | Bien: matriz, demanda, recomendación, aprobación | No aplica | No aplica |
| Lush Insight | Ver H3 y M6 | Ver H3 | No aplica | No aplica |
| Lush Guard | Bien | Bien: analizar y revisar | No aplica | No aplica |
| Avisos n8n | Bien: 305 eventos, 305 correos en buzón de prueba | No probado: lista de eventos | No aplica | No aplica |
| Auditoría | Bien | Bien | No aplica | No aplica |
| Instalar la PWA | No aplica | No aplica | Bien: se instala y abre sin servidor | No aplica |

Las 27 rutas web se recorrieron por rol en 1366 px y 390 px: sin errores de consola, respuestas fallidas ni desbordes de página. La única respuesta 404 vista fue la consulta de una recomendación aún no generada.

## 3. Hallazgos

### Altos

**H1. El cierre de caja se aprueba con un esperado viejo.**
Pasos: guardar el conteo, registrar más ventas el mismo día, abrir Caja. La pantalla muestra el esperado actual (Bs 420) junto al botón «Aprobar», pero el cierre guardado conserva Bs 240 y la aprobación no lo recalcula. La diferencia aprobada no es la que se ve. Además, se aceptan ventas en un día ya aprobado sin aviso.
Origen: `cashier/services/caja.py`, `aprobar_cierre`.
![Caja en la app](capturas-e2e/app-caja.png)

**H2. No hay pantallas para dar de alta datos básicos.**
La web no crea ni edita servicios, especialistas ni clientas, y «Ajustes» solo muestra usuarias. La app dice «Las clientas nuevas se cargan desde la web», pero la web no lo permite. Un salón real no puede empezar sin comandos o llamadas a la API.

**H3. Insight no ve las alertas creadas desde las 20:00.**
`insight/services/consultas.py` (`anomalias`) compara la fecha UTC (`creada_en[:10]`) con fechas locales de La Paz. Con 40 alertas pendientes respondió «no hay datos entre el 01/12 y el 09/12».
![Insight](capturas-e2e/web-insight.png)

### Medios

| # | Hallazgo |
|---|---|
| M1 | La API acepta ventas con fecha futura (probado con 2030). La venta aparece arriba en la lista como «1 ene», sin año. |
| M2 | Se puede aprobar y pagar la liquidación de una semana que no terminó. Las ventas posteriores no se pierden: pasan a la semana siguiente (verificado), pero la especialista cobra incompleta esa semana. |
| M3 | PWA: al recargar sin servidor, la cola queda en «Iniciar sesión para sincronizar» y no se envía sola al volver. Con el servidor caído pero con red, la barra sigue diciendo «En línea · todo sincronizado». |
| M4 | App: los métodos de pago quedan fuera de la pantalla y los servicios tienen un desplazamiento interno sin indicador (se ven 8 de 16). El botón «Guardar» pide un método que no se ve. |
| M5 | Importar: para «Corte de cabello» (inexistente en ese salón) sugiere «Diseño de cejas con henna», y «Aceptar sugeridas» lo acepta en bloque. Solo se frenó porque el precio no coincidía. |
| M6 | Insight entiende pocas frases: «¿Cuánto vendimos hoy?» y «¿Cuáles fueron los descuentos?» quedan fuera de alcance. |
| M7 | El ingreso web dice que las especialistas pueden usar un PIN de 6 dígitos. No existe un PIN: la API pide correo y contraseña. |
| M8 | La página pública `/feria` muestra «[Sitio web]», «[Contacto]» y «Pendiente de definir». |

![Métodos de pago ocultos al abrir la pantalla](capturas-e2e/app-metodos-pago.png)

### Bajos

| # | Hallazgo |
|---|---|
| B1 | Repetir el UUID de una venta con otro contenido devuelve 200 con la venta original, sin avisar que difiere. |
| B2 | Las ventas de la app se guardan con origen `PWA_OFFLINE` aunque haya conexión. |
| B3 | El PDF escribe «Bs 1 000.30» y las pantallas «Bs 1.000,30». |
| B4 | En 390 px, las tablas de ventas y comisiones quedan cortadas y la navegación recorta «Decisiones». |
| B5 | El filtro «Requiere revisión» sale vacío mientras los rechazos de sincronización están en otra sección, al final de la página. |
| B6 | En el servidor de desarrollo (:5180), el botón «Simular sin conexión» tapa contenido. No aparece en el build de producción: use ese build en la feria. |

## 4. Casos oficiales

| Caso | Evidencia en esta sesión |
|---|---|
| CP-01, CP-02, CP-09 | Pruebas automáticas; en vivo se vio la comisión por regla y la publicación de una versión nueva |
| CP-03 | En vivo: 8 envíos simultáneos del mismo UUID, una venta |
| CP-04 | En vivo, teléfono real: PWA y app, una venta por registro |
| CP-05 | En vivo: sugerencias del importador (ver M5) |
| CP-06 | En vivo: 403 al pedir una liquidación ajena y su PDF |
| CP-07 | En vivo: no inventa (ver H3) |
| CP-08 | En vivo: n8n local y buzón de prueba |
| CP-10 | Pruebas automáticas; en vivo hubo reintentos mientras n8n arrancaba y luego se entregaron |
| DSS-CP01 a 05 | Pruebas automáticas |
| DSS-CP06 | En vivo: 403 en decisiones para especialista y lector |
| DSS-CP07 | Pruebas automáticas; en vivo se aprobó una decisión, no se registró el resultado |

## 5. Análisis del sistema

**Arquitectura.** Cumple las reglas del repo: no encontré importaciones entre módulos fuera de `contracts` (sin contar `demo` ni las pruebas) y las claves foráneas quedan dentro de cada módulo. El dominio está separado y probado. Son unas 12.500 líneas de backend y 17.500 de clientes.

**Seguridad.** Los permisos se aplican en el servidor (matriz por rol correcta), otro salón recibe 404, y la especialista no ve sueldos ni costos ni vende a nombre de otra. El límite de intentos de ingreso está apagado en modo depuración: verificar que quede activo en producción (no se probó).

**Integridad de datos.** Es la parte más sólida: idempotencia y anulación resisten concurrencia, y la nómina aprobada no se recalcula. El punto débil es el cierre de caja (H1).

**Sin conexión.** No hubo ventas duplicadas ni perdidas. La app Flutter lo maneja mejor que la PWA, porque conserva la sesión y reenvía sola.

**Experiencia de uso.** Visual coherente y mensajes claros. Faltan las altas (H2) y la pantalla de registro de la app necesita mostrar el pago sin desplazarse.

**Dos clientes para la especialista.** La PWA y la app repiten las mismas funciones con diferencias de comportamiento. Mantener ambas duplica cada cambio; para la feria conviene elegir cuál se muestra.

**Pruebas y despliegue.** Buena cobertura automática, sin pruebas de navegador ni de teléfono automatizadas, y la CI no cubre la app. El informe `informe-casos.md` es de un commit anterior.

## 6. No probado

Comprobante por enlace en el teléfono, exportación XLSX, propinas y pago dividido en pantalla, cierre completo de Chrome sin red (al cerrar solo la PWA se conservó la sesión), vencimiento de sesión (8 h), rol lector en la app, lector de pantalla, HTTPS en servidor real, SMTP real, restauración del respaldo.

## 7. Orden recomendado

1. H1: recalcular el esperado al aprobar y avisar si cambió.
2. H3: usar la fecha local (cambio pequeño).
3. H2: al menos alta de clientas, especialistas y usuarias.
4. M4 y M1.
5. M7 y M8, antes de mostrar la web al público.

## 8. Dudas para decidir

1. ¿La comisión se calcula sobre precio de lista o neto? Los datos de muestra usan «importe cobrado».
2. ¿Cuáles son los costos reales de materiales?
3. ¿Cuándo es la feria?
4. ¿Se puede aprobar una semana en curso, o se bloquea hasta que termine?
5. ¿Se permite vender en un día con caja ya aprobada?
6. ¿El sueldo fijo es semanal? ¿El efectivo esperado incluye propinas y quién cuenta la caja?
7. ¿En la feria se muestra la PWA, la app o las dos?

Pendientes que requieren personas: piloto, ensayo y firmas (F14-T5 y T6).
