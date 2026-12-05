"""Costo de materiales vigente por fecha. Antes del primer registro vale el costo base del servicio."""

from datetime import date
from decimal import Decimal

from django.utils import timezone

from apps.catalog.persistence.models import CostoMaterial, Servicio
from shared import tenancy


def _vigente(servicio_id, dia: date) -> CostoMaterial | None:
    return (CostoMaterial.objects.filter(servicio_id=servicio_id, vigente_desde__lte=dia)
            .order_by("-vigente_desde", "-registrado_en").first())


def costo_en(servicio: Servicio, dia: date) -> Decimal | None:
    fila = _vigente(servicio.id, dia)
    return servicio.costo_materiales if fila is None else fila.costo


def registrar(servicio: Servicio, *, costo: Decimal, vigente_desde: date, fuente: str) -> CostoMaterial:
    return CostoMaterial.objects.create(
        salon_id=tenancy.salon_actual(), servicio=servicio, costo=costo, vigente_desde=vigente_desde,
        fuente=fuente, registrado_por=tenancy.usuario_actual())


def historial(servicio: Servicio) -> dict:
    def salida(f):
        return {"costo": str(f.costo), "vigente_desde": f.vigente_desde.isoformat(), "fuente": f.fuente}

    vigente = _vigente(servicio.id, timezone.localdate())
    return {
        "vigente": None if vigente is None else salida(vigente),
        "costo_base": None if servicio.costo_materiales is None else str(servicio.costo_materiales),
        "historial": [salida(f) for f in CostoMaterial.objects.filter(servicio=servicio)
                      .order_by("-vigente_desde", "-registrado_en")],
    }
