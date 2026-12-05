"""Reglas fijas de Lush Guard. Describen lo observado; nunca atribuyen intención a nadie."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Hallazgo:
    tipo: str
    entidad: str
    entidad_id: object
    detalle: dict


def _hallazgo(tipo, entidad, entidad_id, *, regla, valor, umbral, descripcion):
    return Hallazgo(tipo, entidad, entidad_id,
                    {"regla": regla, "valor": valor, "umbral": umbral, "descripcion": descripcion})


def descuento_excedido(linea_id, *, precio_lista: Decimal, cantidad: int, descuento: Decimal, umbral: Decimal):
    bruto = precio_lista * cantidad
    if bruto <= 0 or descuento / bruto <= umbral:
        return None
    fraccion = (descuento / bruto).quantize(Decimal("0.0001"))
    return _hallazgo("DESCUENTO_EXCEDIDO", "linea_venta", linea_id,
                     regla="Descuento sobre el umbral que requiere aprobación", valor=str(fraccion), umbral=str(umbral),
                     descripcion="La línea tiene un descuento mayor que el umbral. Conviene revisar su motivo.")


def pago_descuadrado(venta_id, *, cobrado: Decimal, pagado: Decimal):
    if cobrado == pagado:
        return None
    return _hallazgo("PAGO_DESCUADRADO", "venta", venta_id, regla="Los pagos deben sumar lo cobrado",
                     valor=str(pagado), umbral=str(cobrado),
                     descripcion="La suma de pagos no coincide con el total de la venta.")


def diferencia_caja(cierre_id, *, esperado: Decimal, declarado: Decimal, justificacion: str | None):
    if esperado == declarado:
        return None
    return _hallazgo("DIFERENCIA_CAJA", "cierre_caja", cierre_id, regla="Lo declarado debe igualar lo esperado",
                     valor=str(declarado - esperado), umbral="0",
                     descripcion=f"El cierre tiene diferencia. Justificación registrada: {justificacion or 'ninguna'}.")


def sin_catalogo(linea_id, servicio_id):
    return _hallazgo("SIN_CATALOGO", "linea_venta", linea_id, regla="Todo servicio vendido existe en el catálogo",
                     valor=str(servicio_id), umbral="en catálogo",
                     descripcion="La línea apunta a un servicio que no está en el catálogo.")


def edicion_tardia(linea_id, liquidacion_id):
    return _hallazgo("EDICION_TARDIA", "linea_venta", linea_id, regla="Una venta liquidada no cambia",
                     valor=str(liquidacion_id), umbral="sin cambios",
                     descripcion="La venta se anuló después de entrar en una liquidación. Revise el ajuste.")


def clave_repetida(venta_id):
    return _hallazgo("CLAVE_REPETIDA", "venta", venta_id, regla="Una clave identifica una sola venta",
                     valor="contenido distinto", umbral="mismo contenido",
                     descripcion="Llegó otro registro con la misma clave y distinto contenido. Se conservó el primero.")
