# F08 · dss-contribucion-whatif

**Plataformas:** BE · WEB  **Semana:** 4  **Estado:** T1–T6 implementadas; faltan los costos reales (decisión 3)

## Resultado esperado
Calcular la contribución por servicio y comparar tres escenarios What-If sin tocar datos reales.
**Métrica:** los resultados coinciden con el caso de referencia (DSS-CP01/02) y un escenario guardado nunca modifica ventas ni políticas.

## Alcance
- Dentro: costos variables con vigencia y fuente, `U = R − c·B − M`, `CT = U·Q`, escenario base + alternativas, parámetros y carácter supuesto/observado, punto de equilibrio de volumen, paquetes `financial_models` y `decision_scenarios`.
- Fuera: matriz multicriterio (F09), proyección de caja (DSS-08, fase posterior).

## Requisitos cubiertos
DSS-01, DSS-02 · DSS-CP01, DSS-CP02, DSS-CP04, DSS-CP05

## Tareas
- [x] **F08-T1 [BE]** *(reducida)* Costos directos: `servicio.costo_materiales` (nullable, valor actual) y el snapshot `linea_venta.costo_materiales`. **El esquema no tiene vigencia ni fuente**; si se quieren, requieren una tabla nueva (decisión 13). Hasta entonces, costo nulo = «evidencia insuficiente». *RED:* costo faltante. *Acept.:* DSS-CP05, muestra «evidencia insuficiente» y no informa utilidad neta. **Hecho (2026-12-05, decisión 13 cerrada: con historial):** `costo_material` con vigencia y fuente, solo inserción; la venta copia el costo de su fecha; se registra en `/web/catalogo`. La decisión 3 (valores reales) sigue abierta.
- [x] **F08-T2 [BE]** `financial_models`: contribución unitaria y total con `Decimal`. *RED:* DSS-CP01 (Bs 120, 10 %, 35 % sobre lista, Bs 20 → cobrado 108, comisión 42, contribución 46). *Acept.:* resultado exacto. **Esquema DB:** la vista `v_ranking_escenario` calcula la misma contribución en SQL; test de paridad con el dominio (dos fuentes de verdad deben coincidir). **Hecho:** `financial_models.calcular_contribucion`; sin costo de materiales la contribución queda vacía. Paridad probada contra una copia de la expresión de la vista; la vista no se crea porque lee la tabla `salon`, de otro módulo.
- [x] **F08-T3 [BE]** Punto de equilibrio entre alternativas. *RED:* DSS-CP02 (100 servicios sin descuento = Bs 5.800; con 10 % el mínimo es 127). *Acept.:* redondeo hacia arriba, con advertencia de que omite capacidad. **Hecho:** `financial_models.volumen_minimo_para_igualar`, con advertencia de capacidad.
- [x] **F08-T4 [BE]** `decision_scenarios`: crear/editar/comparar ≥ 3 escenarios, cada uno con parámetros, fecha y responsable. *RED:* DSS-CP04, guardar un escenario. *Acept.:* no se altera ninguna venta, remuneración ni política. **Esquema DB:** un `escenario` siempre cuelga de una `decision` (con servicio, tipo y supuestos obligatorios), así que esta tarea crea la decisión EN_ANALISIS como contenedor. La tabla es compartida con F09/F10 (ver decisión 7). No hay fecha por escenario: fecha y responsable salen de `decision.creada_por` y `auditoria`; «≥ 3 escenarios» lo valida el servicio. **Hecho:** módulo `decision_scenarios` (ver su README). La tabla `decision` se creó sin las columnas de recomendación, aprobación y seguimiento, que quedan para F10; así la decisión 14 no bloqueó esta tarea.
- [x] **F08-T5 [WEB]** Pantalla de escenarios: tabla comparativa, rótulo visible «simulación», diferenciación de supuesto y observado. *Acept.:* DSS-02, tres escenarios comparables. **Hecho:** `/web/decisiones` con sesión crea, compara y edita escenarios contra el API, con rótulo de simulación y supuestos marcados.
- [x] **F08-T6 [WEB]** Gráfico de contribución por alternativa. *Acept.:* los volúmenes se rotulan como supuestos, no como pronósticos. **Hecho:** barras de contribución total por escenario, rotuladas «con las cantidades supuestas».

## Dependencias
F01, F02. **Bloqueo a validar:** costos variables de materiales por servicio.

## Evidencia
Web (`feat/f08-web-decisiones`, 2026-12-05): pruebas del cliente con respuestas simuladas, lint y build; cuerpos de escritura probados contra el API real en una transacción revertida; lectura vista en Chromium contra la demo a 1280 y 390 px. No verificado: escritura pulsando en el navegador, CI en GitHub, lector de pantalla. La revisión de interfaz la hizo quien la escribió. Las pantallas móviles siguen con datos sintéticos.

T2 y T3 (`feat/f08-contribucion-equilibrio`): RED observado (el contrato no existía). Pruebas de dominio con DSS-CP01 (108 / 42 / 46) y DSS-CP02 (5.800 y 127), costo faltante, contribución negativa o inalcanzable, validaciones y paridad SQL sobre combinaciones de precio, descuento, comisión, base y costo. DSS-CP05 queda cubierto solo en el cálculo; falta el mensaje en API y pantalla.

T4 (`feat/f08-t4-escenarios`): RED observado antes de implementar. Pruebas de API: tres escenarios con DSS-CP01/02, DSS-CP04 (la bitácora solo registra altas de `decision` y `escenario`), evidencia insuficiente, alta y edición, entradas inválidas sin guardado, aislamiento por salón, permiso y congelado por trigger. No verificado: CI en GitHub, uso desde la web y concurrencia. La respuesta no incluye todavía ingresos ni comisiones totales por escenario.

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

`feat/f08-costos-vigencia` (2026-12-05): RED y GREEN en API y web; la sección se vio en Chromium sin registrar costos. Las simulaciones siguen usando el costo que escribe la administradora en cada escenario.

## Siguiente paso
Falta mostrar la contribución por servicio del catálogo en la web (no hay endpoint). Las decisiones 3 y 13 (costos) siguen abiertas.
