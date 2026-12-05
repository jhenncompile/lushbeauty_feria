# Modelos financieros

Calcula la contribución por servicio (`U = R − c·B − M`, `CT = U·Q`) y el volumen mínimo para que una alternativa iguale a otra. La contribución no equivale a utilidad neta.

## Contrato

- `calcular_contribucion(ParametrosServicio)` devuelve cobrado, comisión, materiales y contribución unitaria y total.
- `volumen_minimo_para_igualar(referencia, alternativa)` devuelve el menor entero, redondeado hacia arriba, y la advertencia de capacidad. `cantidad_minima` es `None` si no se puede alcanzar o faltan datos (`datos_completos`).
- Parámetros fuera de rango lanzan `ParametrosInvalidos`; un `float` lanza `TypeError`.

Sin costo de materiales, la contribución es `None`: quien la muestre debe decir «evidencia insuficiente».

## Redondeo

Una sola vez, al final, mitad hacia arriba, como la vista `v_ranking_escenario`. Las ventas redondean la comisión de cada línea, así que una simulación puede diferir en un centavo. La regla definitiva depende de la decisión abierta 1.

No tiene tablas, endpoints ni eventos. No modifica ventas ni políticas.
