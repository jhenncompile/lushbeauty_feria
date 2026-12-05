import uuid

from django.db import models
from django.db.models import Q
from django.db.models.functions import Now

from shared.tenancy import SalonScopedManager

TIPOS = ["DESCUENTO_EXCEDIDO", "PAGO_DESCUADRADO", "DIFERENCIA_CAJA", "SIN_CATALOGO", "EDICION_TARDIA",
         "CLAVE_REPETIDA"]


class Alerta(models.Model):
    """Aviso para revisión humana. `entidad_id` y `revisada_por` referencian a otros módulos por ID."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    salon_id = models.UUIDField()
    tipo = models.CharField(max_length=20)
    entidad = models.CharField(max_length=60)
    entidad_id = models.UUIDField()
    detalle = models.TextField()
    estado = models.CharField(max_length=10, default="PENDIENTE")
    revisada_por = models.UUIDField(null=True, blank=True)
    creada_en = models.DateTimeField(db_default=Now(), editable=False)

    objects = SalonScopedManager()

    class Meta:
        db_table = "alerta"
        constraints = [
            models.UniqueConstraint(fields=["salon_id", "tipo", "entidad_id"], name="uq_alerta_hallazgo"),
            models.CheckConstraint(condition=Q(tipo__in=TIPOS), name="ck_alerta_tipo"),
            models.CheckConstraint(condition=Q(estado__in=["PENDIENTE", "REVISADA"]), name="ck_alerta_estado"),
        ]
