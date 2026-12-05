"""Lecturas de `sales` para el control de anomalías, y registro de claves reutilizadas con otro contenido."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

from django.conf import settings
from django.utils import timezone

from apps.audit.contracts import registrar_evento
from apps.sales.persistence.models import Venta


@dataclass(frozen=True)
class LineaControl:
    id: UUID
    servicio_id: UUID
    precio_lista: Decimal
    cantidad: int
    descuento: Decimal
    importe_cobrado: Decimal


@dataclass(frozen=True)
class VentaControl:
    id: UUID
    confirmada: bool
    lineas: list[LineaControl]
    pagado: Decimal


def umbral_descuento() -> Decimal:
    return Decimal(str(settings.VENTAS_UMBRAL_DESCUENTO_SIN_APROBACION))


def ventas_para_control(desde, hasta) -> list[VentaControl]:
    """Ventas cuyo servicio cae en [desde, hasta] (zona del salón), con sus líneas y lo pagado."""
    zona = timezone.get_current_timezone()
    qs = Venta.objects.prefetch_related("lineas", "pagos").filter(
        fecha_servicio__gte=datetime.combine(desde, time.min, tzinfo=zona),
        fecha_servicio__lt=datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=zona),
    ).order_by("fecha_servicio", "id")
    return [
        VentaControl(
            v.id, v.estado == Venta.Estado.CONFIRMADA,
            [LineaControl(l.id, l.servicio_id, l.precio_lista, l.cantidad, l.descuento, l.importe_cobrado)
             for l in v.lineas.all()],
            sum((p.monto for p in v.pagos.all()), Decimal("0")),
        )
        for v in qs
    ]


def anotar_si_cambio(venta, lineas, pagos) -> None:
    """Un reintento idéntico es normal (offline). Si la misma clave trae otro contenido, queda anotado."""
    guardado = (
        sorted((l.servicio_id, l.especialista_id, l.cantidad, l.descuento) for l in venta.lineas.all()),
        sorted((p.metodo, p.monto) for p in venta.pagos.all()),
    )
    recibido = (
        sorted((l.servicio_id, l.especialista_id, l.cantidad, l.descuento) for l in lineas),
        sorted((p.metodo, p.monto) for p in pagos),
    )
    if guardado != recibido:
        registrar_evento("CREAR", "clave_repetida", entidad_id=venta.id)
