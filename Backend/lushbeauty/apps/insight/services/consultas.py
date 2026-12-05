"""Las cinco consultas. Solo leen otros módulos por contrato: aquí no hay ninguna escritura financiera."""

from datetime import timedelta
from decimal import Decimal

from apps.cashier import contracts as caja
from apps.catalog import contracts as catalogo
from apps.guard import contracts as alertas
from apps.payroll import contracts as nomina
from apps.sales import contracts as ventas

CERO = Decimal("0.00")
METODOS = {"EFECTIVO": "Efectivo", "QR": "QR", "TRANSFERENCIA": "Transferencia", "TARJETA": "Tarjeta"}
TIPOS = {"DESCUENTO_EXCEDIDO": "Descuento sobre el umbral", "PAGO_DESCUADRADO": "Pagos que no cuadran",
         "DIFERENCIA_CAJA": "Diferencias de caja", "SIN_CATALOGO": "Servicios fuera del catálogo",
         "EDICION_TARDIA": "Cambios tras liquidar", "CLAVE_REPETIDA": "Claves de venta repetidas"}


def _dinero(etiqueta, valor):
    return {"etiqueta": etiqueta, "valor": f"{valor:.2f}", "tipo": "dinero"}


def _numero(etiqueta, valor):
    return {"etiqueta": etiqueta, "valor": str(valor), "tipo": "numero"}


def _por_metodo(desde, hasta):
    totales = {}
    for _, metodo, monto in ventas.cobros_confirmados(desde, hasta):
        totales[metodo] = totales.get(metodo, CERO) + monto
    return totales


def resumen_de_caja(desde, hasta):
    cobros = _por_metodo(desde, hasta)
    cierres = caja.listar(desde, hasta)
    if not cobros and not cierres:
        return None
    cifras = [_dinero("Total cobrado", sum(cobros.values(), CERO)), _numero("Cierres registrados", len(cierres))]
    if cierres:
        cifras += [
            _dinero("Diferencia acumulada en cierres", sum((c.declarado - c.esperado for c in cierres), CERO)),
            _numero("Cierres sin aprobar", sum(1 for c in cierres if c.aprobado_en is None)),
        ]
    return "Resumen de caja", cifras


def distribucion_por_metodo(desde, hasta):
    cobros = _por_metodo(desde, hasta)
    if not cobros:
        return None
    cifras = [_dinero(METODOS[m], monto) for m, monto in sorted(cobros.items(), key=lambda par: -par[1])]
    return "Cobrado por método de pago", cifras + [_dinero("Total cobrado", sum(cobros.values(), CERO))]


def composicion_de_liquidacion(desde, hasta):
    filas = nomina.listar(desde=desde, hasta=hasta)
    if not filas:
        return None
    suma = lambda campo: sum((getattr(f, campo) for f in filas), CERO)
    return "Composición de las liquidaciones", [
        _numero("Liquidaciones", len(filas)),
        _numero("En borrador", sum(1 for f in filas if f.estado == "BORRADOR")),
        _dinero("Sueldo fijo", suma("sueldo_fijo")), _dinero("Comisiones", suma("total_comision")),
        _dinero("Propinas", suma("total_propina")), _dinero("Movimientos", suma("total_movimientos")),
        _dinero("Neto", suma("neto")),
    ]


def comparacion_de_comisiones(desde, hasta):
    """Comisión por especialista y su total frente al período anterior de igual duración."""
    def por_especialista(inicio, fin):
        totales = {}
        for _, especialista_id, *_resto, comision, _propina in ventas.resumen_de_lineas(inicio, fin)[0]:
            totales[especialista_id] = totales.get(especialista_id, CERO) + comision
        return totales

    actual = por_especialista(desde, hasta)
    if not actual:
        return None
    largo = hasta - desde + timedelta(days=1)
    anterior = por_especialista(desde - largo, hasta - largo)
    nombres = catalogo.nombres_de_especialistas(actual)
    cifras = [_dinero(nombres.get(e, "Especialista"), v) for e, v in sorted(actual.items(), key=lambda p: -p[1])]
    cifras.append(_dinero("Total del período", sum(actual.values(), CERO)))
    if anterior:
        cifras.append(_dinero("Total del período anterior", sum(anterior.values(), CERO)))
    return "Comisiones por especialista", cifras


def anomalias(desde, hasta):
    pendientes = [a for a in alertas.listar("PENDIENTE") if desde.isoformat() <= a["creada_en"][:10] <= hasta.isoformat()]
    if not pendientes:
        return None
    cuenta = {}
    for a in pendientes:
        cuenta[a["tipo"]] = cuenta.get(a["tipo"], 0) + 1
    return "Alertas pendientes generadas en el período", [_numero(TIPOS[t], n) for t, n in sorted(cuenta.items())]


# intención -> (consulta, permiso adicional, pantalla del reporte fuente)
CONSULTAS = {
    "caja": (resumen_de_caja, None, "caja"),
    "metodos": (distribucion_por_metodo, None, "caja"),
    "liquidacion": (composicion_de_liquidacion, "LIQUIDACION_APROBAR", "nomina"),
    "comisiones": (comparacion_de_comisiones, None, "panel"),
    "anomalias": (anomalias, "ALERTA_REVISAR", "guard"),
}
