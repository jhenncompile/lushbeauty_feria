"""Rechazos de sincronización: se anotan cuando el intento ya falló y se consultan para revisarlos."""

from django.utils import timezone

from apps.identity import contracts as identidad
from apps.sales.persistence.models import IncidenciaSync, Venta
from shared import tenancy


def anotar(*, uuid_cliente, usuario, error, fecha_servicio) -> None:
    """Una fila por venta: un reintento actualiza la causa en lugar de repetirla."""
    IncidenciaSync.objects.update_or_create(
        salon_id=tenancy.salon_actual(), uuid_cliente=uuid_cliente,
        defaults={"registrado_por": usuario.id, "codigo": error.codigo, "causa": error.mensaje[:250],
                  "fecha_servicio": fecha_servicio, "ocurrida_en": timezone.now()},
    )


def listar(limite: int = 100) -> list[dict]:
    filas = list(IncidenciaSync.objects.order_by("-ocurrida_en", "id")[:limite])
    confirmadas = set(Venta.objects.filter(uuid_cliente__in=[f.uuid_cliente for f in filas])
                      .values_list("uuid_cliente", flat=True))
    nombres = {}
    for fila in filas:
        if fila.registrado_por not in nombres:
            usuario = identidad.obtener_usuario(fila.registrado_por)
            nombres[fila.registrado_por] = usuario.nombre if usuario else "—"
    return [{
        "uuid_cliente": str(f.uuid_cliente), "codigo": f.codigo, "causa": f.causa,
        "registrado_por": nombres[f.registrado_por],
        "fecha_servicio": f.fecha_servicio.isoformat() if f.fecha_servicio else None,
        "ocurrida_en": f.ocurrida_en.isoformat(), "resuelta": f.uuid_cliente in confirmadas,
    } for f in filas]
