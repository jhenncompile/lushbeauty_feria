import uuid

from django.db import models
from django.db.models import Q
from django.db.models.functions import Now

from shared.tenancy import SalonScopedManager


class Importacion(models.Model):
    """Planilla cargada. `usuario_id` referencia a `identity` por ID."""

    ESTADOS = ["EN_REVISION", "CONFIRMADA", "RECHAZADA"]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    salon_id = models.UUIDField()
    usuario_id = models.UUIDField()
    nombre_archivo = models.CharField(max_length=200)
    hash_archivo = models.CharField(max_length=64)
    estado = models.CharField(max_length=12, default="EN_REVISION")
    # {hoja: {campo: letra}} que confirmó la administradora; hace falta para leer las filas al confirmar.
    mapeo = models.JSONField(default=dict)
    cargada_en = models.DateTimeField(db_default=Now(), editable=False)

    objects = SalonScopedManager()

    class Meta:
        db_table = "importacion"
        constraints = [
            models.UniqueConstraint(fields=["salon_id", "hash_archivo"], name="uq_importacion_01"),
            models.CheckConstraint(
                condition=Q(estado__in=["EN_REVISION", "CONFIRMADA", "RECHAZADA"]), name="ck_importacion_estado"
            ),
        ]


class FilaImportacion(models.Model):
    """Trazabilidad de una fila. `servicio_id` y `venta_id` referencian a otros módulos por ID."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    salon_id = models.UUIDField()
    importacion = models.ForeignKey(Importacion, on_delete=models.PROTECT, related_name="filas")
    servicio_id = models.UUIDField(null=True, blank=True)
    venta_id = models.UUIDField(null=True, blank=True)
    hoja = models.CharField(max_length=80)
    numero_fila = models.IntegerField()
    datos_originales = models.JSONField()
    texto_servicio = models.CharField(max_length=160, blank=True)
    estado = models.CharField(max_length=10, default="PENDIENTE")
    observacion = models.CharField(max_length=250, null=True, blank=True)
    # Combo dividido a mano: [{servicio_id, monto}]. `servicio_id` guarda el primero.
    division = models.JSONField(null=True, blank=True)

    objects = SalonScopedManager()

    class Meta:
        db_table = "fila_importacion"
        constraints = [
            models.UniqueConstraint(fields=["importacion", "hoja", "numero_fila"], name="uq_fila_importacion_01"),
            models.CheckConstraint(
                condition=~Q(estado="ACEPTADA") | Q(servicio_id__isnull=False), name="ck_fila_importacion_01"
            ),
            models.CheckConstraint(
                condition=~Q(estado="RECHAZADA") | Q(observacion__isnull=False), name="ck_fila_importacion_02"
            ),
            models.CheckConstraint(
                condition=Q(estado__in=["PENDIENTE", "ACEPTADA", "RECHAZADA"]), name="ck_fila_importacion_estado"
            ),
        ]
