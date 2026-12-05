"""Compara lo cobrado en una fila con el precio actual del catálogo."""

from decimal import Decimal

from apps.imports.domain.conversion import leer_monto


def precio_distinto(datos, columnas, servicio) -> dict | None:
    """{planilla, catalogo} cuando lo cobrado en la fila no es el precio actual menos el descuento."""
    celda = lambda campo: datos.get(columnas.get(campo, ""), "").strip()
    monto = leer_monto(celda("monto"))
    descuento = leer_monto(celda("descuento")) if celda("descuento") else Decimal("0.00")
    if monto is None or descuento is None or monto == servicio.precio_lista - descuento:
        return None
    return {"planilla": f"{monto:.2f}", "catalogo": f"{servicio.precio_lista - descuento:.2f}"}
