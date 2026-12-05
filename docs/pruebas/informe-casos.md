# Informe de casos de prueba (Anexos J y P)

Generado por `scripts/informe_casos.py` el 05/12/2026 17:20 sobre el commit `ccc40ae`, con datos ficticios.

Suites completas: backend 405 pruebas (sin fallos), web 164/164 (salida 0).

«Aprobado» significa que pasaron las pruebas automáticas asociadas; no es una prueba con usuarias.

| Caso | Resultado esperado | Resultado | Pruebas | Límite de la evidencia |
|---|---|---|---|---|
| CP-01 | Se conserva la lista y el cobro neto es Bs 112 | Aprobado | 3 | — |
| CP-02 | Comisión de Bs 42,00 con regla histórica | Aprobado | 2 | 35 % es ilustrativo; redondeo sin confirmar (decisión 1). |
| CP-03 | Solo una venta confirmada | Aprobado | 1 | Sin prueba concurrente. |
| CP-04 | Registro local pendiente y confirmación posterior | Aprobado | 12 | Probado en entorno simulado; falta cortar la red en un teléfono real (F05-T6). |
| CP-05 | Se sugiere el mismo servicio antes de aprobar | Aprobado | 1 | — |
| CP-06 | Acceso rechazado y registro de incidencia | Aprobado | 1 | — |
| CP-07 | Indica falta de información y no inventa | Aprobado | 1 | El asistente funciona con reglas, sin IA externa. |
| CP-08 | Un solo aviso lógico | Aprobado | 1 | Sin envío a un n8n real. |
| CP-09 | No se recalculan ventas históricas | Aprobado | 3 | — |
| CP-10 | La nómina persiste y el aviso se reintenta | Aprobado | 1 | El fallo de correo se simula en el envío; sin n8n ni SMTP reales. |
| DSS-CP01 | Cobrado 108, comisión 42, contribución 46 | Aprobado | 1 | — |
| DSS-CP02 | Total 5.800 y volumen mínimo 127 | Aprobado | 1 | — |
| DSS-CP03 | Pesos que no suman 100 % se bloquean o se normalizan con confirmación | Aprobado | 7 | Pesos definitivos sin acordar (decisión 4). |
| DSS-CP04 | Guardar un escenario no toca ventas, pagos ni políticas | Aprobado | 1 | — |
| DSS-CP05 | Indica datos insuficientes y no informa utilidad neta | Aprobado | 2 | — |
| DSS-CP06 | Sin rol de administración no se aprueba ni se ve nómina ajena | Aprobado | 2 | — |
| DSS-CP07 | Se conserva lo esperado, el responsable y la revisión sin reescribir | Aprobado | 3 | — |
