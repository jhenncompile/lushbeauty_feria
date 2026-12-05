"""Contribución por servicio y volumen mínimo (DSS-01, DSS-02). Puro: `Decimal`, sin Django ni I/O.

`U = R − c·B − M` y `CT = U·Q`. La contribución no es utilidad neta. Se redondea una sola vez,
al final, igual que la vista `v_ranking_escenario`; por eso las partes que se muestran, redondeadas
por separado, pueden diferir en un centavo de la resta.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

from shared.money import CERO, a_decimal, redondear, tiene_a_lo_sumo_centavos

# Mismos valores que el tipo `base_comision` y que `commissions.contracts.BASES`.
PRECIO_LISTA = "PRECIO_LISTA"
PRECIO_COBRADO = "PRECIO_COBRADO"
BASES = (PRECIO_LISTA, PRECIO_COBRADO)

ADVERTENCIA_CAPACIDAD = (
    "El volumen mínimo no considera la capacidad de atención, efectos no lineales ni si habrá demanda."
)


class ParametrosInvalidos(ValueError):
    pass


@dataclass(frozen=True)
class ParametrosServicio:
    precio_lista: Decimal
    tasa_descuento: Decimal  # fracción 0..1
    tasa_comision: Decimal  # fracción 0..1
    base_comision: str
    costo_materiales: Decimal | None  # None = no registrado
    cantidad: int  # observada o supuesta; quien llama la rotula


@dataclass(frozen=True)
class Contribucion:
    precio_cobrado: Decimal
    comision: Decimal
    materiales: Decimal | None
    contribucion_unitaria: Decimal | None
    contribucion_total: Decimal | None

    @property
    def datos_completos(self) -> bool:
        return self.contribucion_unitaria is not None


@dataclass(frozen=True)
class VolumenMinimo:
    contribucion_objetivo: Decimal | None
    cantidad_minima: int | None  # None = inalcanzable o sin datos
    datos_completos: bool
    advertencia: str = ADVERTENCIA_CAPACIDAD


def _importe(valor, campo: str) -> Decimal:
    monto = a_decimal(valor)
    if not (monto.is_finite() and monto >= 0 and tiene_a_lo_sumo_centavos(monto)):
        raise ParametrosInvalidos(f"{campo} debe ser un importe no negativo con 2 decimales como máximo.")
    return monto


def _tasa(valor, campo: str) -> Decimal:
    # El esquema guarda las tasas como numeric(5,4).
    tasa = a_decimal(valor)
    if not (tasa.is_finite() and 0 <= tasa <= 1 and tasa == tasa.quantize(Decimal("0.0001"))):
        raise ParametrosInvalidos(f"{campo} debe estar entre 0 y 1 con 4 decimales como máximo.")
    return tasa


def _a_centavos(valor: Decimal) -> Decimal:
    return redondear(valor) + CERO  # evita «-0.00»


def calcular_contribucion(p: ParametrosServicio) -> Contribucion:
    lista = _importe(p.precio_lista, "El precio de lista")
    descuento = _tasa(p.tasa_descuento, "El descuento")
    comision = _tasa(p.tasa_comision, "La comisión")
    if p.base_comision not in BASES:
        raise ParametrosInvalidos("La base de comisión debe ser PRECIO_LISTA o PRECIO_COBRADO.")
    costo = None if p.costo_materiales is None else _importe(p.costo_materiales, "El costo de materiales")
    if type(p.cantidad) is not int or p.cantidad < 0:
        raise ParametrosInvalidos("La cantidad debe ser un entero no negativo.")

    cobrado = lista * (1 - descuento)
    reconocida = comision * (lista if p.base_comision == PRECIO_LISTA else cobrado)
    unitaria = None if costo is None else _a_centavos(cobrado - reconocida - costo)
    return Contribucion(
        precio_cobrado=_a_centavos(cobrado),
        comision=_a_centavos(reconocida),
        materiales=costo,
        contribucion_unitaria=unitaria,
        contribucion_total=None if unitaria is None else unitaria * p.cantidad,
    )


def volumen_minimo_para_igualar(referencia: ParametrosServicio, alternativa: ParametrosServicio) -> VolumenMinimo:
    """Menor cantidad entera de la alternativa con contribución total ≥ la de la referencia.

    No usa `alternativa.cantidad`.
    """
    base = calcular_contribucion(referencia)
    otra = calcular_contribucion(alternativa)
    objetivo = base.contribucion_total
    if objetivo is None or not otra.datos_completos:
        return VolumenMinimo(objetivo, None, datos_completos=False)
    if objetivo <= 0:
        minima = 0
    elif otra.contribucion_unitaria <= 0:
        minima = None
    else:
        minima = int((objetivo / otra.contribucion_unitaria).to_integral_value(rounding=ROUND_CEILING))
    return VolumenMinimo(objetivo, minima, datos_completos=True)
