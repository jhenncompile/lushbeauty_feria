"""Analiza un período y deja alertas. Solo lee de otros módulos por contrato (RN-07)."""

import json
from datetime import timedelta
from decimal import Decimal

from django.db import transaction

from apps.audit.contracts import registros_de
from apps.cashier import contracts as caja
from apps.catalog import contracts as catalogo
from apps.guard.domain import reglas
from apps.guard.persistence.models import Alerta
from apps.notifications.contracts import publicar_evento
from apps.sales import contracts as ventas
from shared.tenancy import salon_actual

MAX_DIAS = 366


class AlertaRechazada(Exception):
    def __init__(self, codigo: str, mensaje: str, estado: int = 400):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.estado = codigo, mensaje, estado


def _hallazgos(desde, hasta):
    umbral = ventas.umbral_descuento()
    filas = ventas.ventas_para_control(desde, hasta)
    conocidos = set(catalogo.nombres_de_servicios(l.servicio_id for v in filas for l in v.lineas))
    for venta in filas:
        if venta.confirmada:
            cobrado = sum((l.importe_cobrado for l in venta.lineas), Decimal("0"))
            yield reglas.pago_descuadrado(venta.id, cobrado=cobrado, pagado=venta.pagado)
            for l in venta.lineas:
                yield reglas.descuento_excedido(l.id, precio_lista=l.precio_lista, cantidad=l.cantidad,
                                                descuento=l.descuento, umbral=umbral)
                if l.servicio_id not in conocidos:
                    yield reglas.sin_catalogo(l.id, l.servicio_id)
    for venta_id in registros_de("clave_repetida", [v.id for v in filas]):
        yield reglas.clave_repetida(venta_id)
    for especialista in catalogo.listar_especialistas():
        for l in ventas.lineas_anuladas_liquidadas(especialista.id):
            yield reglas.edicion_tardia(l.linea_id, l.liquidacion_id)
    for cierre in caja.listar(desde, hasta):
        yield reglas.diferencia_caja(cierre.id, esperado=cierre.esperado, declarado=cierre.declarado,
                                     justificacion=cierre.justificacion)


def analizar(desde, hasta) -> dict:
    """Una alerta por (tipo, entidad): repetir el análisis no duplica ni reabre las revisadas."""
    if hasta < desde:
        raise AlertaRechazada("rango", "La fecha final no puede ser anterior a la inicial.")
    if hasta - desde > timedelta(days=MAX_DIAS):
        raise AlertaRechazada("rango_largo", f"El rango no puede pasar de {MAX_DIAS} días.")
    nuevas = 0
    with transaction.atomic():
        for h in filter(None, _hallazgos(desde, hasta)):
            alerta, creada = Alerta.objects.get_or_create(
                salon_id=salon_actual(), tipo=h.tipo, entidad_id=h.entidad_id,
                defaults={"entidad": h.entidad, "detalle": json.dumps(h.detalle, ensure_ascii=False)},
            )
            if creada:
                nuevas += 1
                publicar_evento("alerta.creada", alerta.id, {"tipo": alerta.tipo})
    return {"nuevas": nuevas}


def _salida(a: Alerta) -> dict:
    return {
        "id": str(a.id), "tipo": a.tipo, "entidad": a.entidad, "entidad_id": str(a.entidad_id),
        "detalle": json.loads(a.detalle), "estado": a.estado,
        "revisada_por": None if a.revisada_por is None else str(a.revisada_por),
        "creada_en": a.creada_en.isoformat(),
    }


def listar(estado: str | None = None) -> list[dict]:
    qs = Alerta.objects.order_by("estado", "-creada_en", "tipo")
    return [_salida(a) for a in (qs.filter(estado=estado) if estado else qs)[:200]]


def revisar(alerta_id, *, usuario_id) -> dict:
    with transaction.atomic():
        alerta = Alerta.objects.select_for_update().filter(id=alerta_id).first()
        if alerta is None:
            raise AlertaRechazada("no_existe", "La alerta no existe.", 404)
        if alerta.estado == "PENDIENTE":
            alerta.estado, alerta.revisada_por = "REVISADA", usuario_id
            alerta.save(update_fields=["estado", "revisada_por"])
    return _salida(alerta)
