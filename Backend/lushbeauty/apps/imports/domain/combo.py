"""Regla de la división de un combo (F06-T3): cada parte es un descuento sobre su precio de lista."""

from decimal import Decimal

MAXIMO_DE_PARTES = 6


def validar_division(partes: list[tuple[Decimal, Decimal]], total: Decimal) -> None:
    """`partes`: (monto cobrado, precio de lista). Levanta ValueError con el motivo."""
    if not 2 <= len(partes) <= MAXIMO_DE_PARTES:
        raise ValueError(f"Un combo se divide en 2 a {MAXIMO_DE_PARTES} servicios.")
    if any(monto <= 0 for monto, _ in partes):
        raise ValueError("Cada parte necesita un importe mayor que cero.")
    if any(monto > precio for monto, precio in partes):
        raise ValueError("Ninguna parte puede superar el precio de lista de su servicio.")
    suma = sum(monto for monto, _ in partes)
    if suma != total:
        raise ValueError(f"Las partes suman {suma:.2f} y la fila cobró {total:.2f}.")
