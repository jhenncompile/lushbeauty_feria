# F09 · dss-matriz-sensibilidad

**Plataformas:** BE · WEB  **Semana:** 5  **Estado:** T1–T3 implementadas; T4 parcial (web conectada); decisión 4 abierta

## Resultado esperado
Comparar alternativas con criterios ponderados y ver si el ranking cambia al variar pesos y demanda.
**Métrica:** el caso de ejemplo reproduce A = 4,60, B = 3,60, C = 3,60, y la sensibilidad muestra el cambio de preferencia al subir el peso de contribución.

## Alcance
- Dentro: `criteria_evaluation`: criterios, escalas 1-5 normalizadas, pesos que suman 100 %, umbrales de exclusión previos al ranking, sensibilidad a pesos y a demanda (90-140 servicios).
- Fuera: MCDA exhaustivo (el documento lo declara como herramienta didáctica).

## Requisitos cubiertos
DSS-03, DSS-04 · DSS-CP03 · Ficha DEC-02

## Tareas
- [x] **F09-T1 [BE]** Matriz con puntuación ponderada normalizada. *RED:* pesos ≠ 100 %. *Acept.:* DSS-CP03, bloquea la evaluación o normaliza solo con confirmación visible. **Esquema DB:** los pesos viven en `decision` (por defecto 40/25/20/15 %, deben sumar exactamente 1); normalizar ocurre antes de guardar. Puntajes por escenario de 1 a 5. **Hecho:** módulo `criteria_evaluation` (ver su README); pesos que no suman 100 % se bloquean y solo se normalizan con `normalizar: true`.
- [x] **F09-T2 [BE]** Reglas de exclusión previas al ranking. *RED:* alternativa que supera el descuento máximo aprobado. *Acept.:* se descarta antes de puntuar (la vista ya expone `elegible = tasa_descuento ≤ salon.descuento_maximo`). **Hecho:** se excluye antes de puntuar lo que supera `salon.descuento_maximo`.
- [x] **F09-T3 [BE]** Sensibilidad automática a pesos y a demanda. *RED:* subir contribución de 40 % a 75 %. *Acept.:* el sistema detecta si cambia la preferida y lo explica. **Hecho:** barrido del peso de contribución (empate A/C en 70 %) y demanda de 90 a 140. La demanda no altera el ranking ponderado porque el documento no define cómo derivar el puntaje desde el volumen.
- [~] **F09-T4 [WEB]** Editor de criterios/pesos, ranking y gráfico de sensibilidad. *Acept.:* la sensibilidad es visible, no oculta; los valores cualitativos se justifican. **Hecho:** editor de pesos con normalización confirmada, matriz, exclusiones y sensibilidad (peso y demanda) visibles. **Falta:** la sensibilidad se muestra como tramos en texto, no como gráfico; los puntajes no tienen justificación escrita (no hay columna).

## Dependencias
F08. **Bloqueo a validar:** los pesos son de ejemplo y los valida la administradora.

## Evidencia
Web (`feat/f08-web-decisiones`, 2026-12-05): pruebas del cliente con respuestas simuladas, lint y build; cuerpos de escritura probados contra el API real en una transacción revertida; lectura vista en Chromium contra la demo a 1280 y 390 px. No verificado: escritura pulsando en el navegador, CI en GitHub, lector de pantalla. La revisión de interfaz la hizo quien la escribió. Las pantallas móviles siguen con datos sintéticos.

T1–T3 (`feat/f09-matriz-sensibilidad`): RED observado antes de implementar. Pruebas de dominio y API: DSS-CP03 (A 4,60, B 3,60, C 3,60), C preferida con contribución en 75 %, exclusión por descuento, normalización confirmada, demanda (C supera a A desde 127), aislamiento y permiso. No verificado: CI en GitHub ni uso desde la web. Pendiente: justificación escrita de los puntajes cualitativos (no hay columna propia).

Auditoría 2026-11-26: estado contrastado con el código; suite de backend 202 pruebas OK. La UI web solo consume `POST /api/auth/login`; Flutter no llama a la red.

## Siguiente paso
Terminar F09-T4: gráfico de sensibilidad y justificación de los puntajes (requiere acordar dónde guardarla). La decisión 4 sigue abierta.
