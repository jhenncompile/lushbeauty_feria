import uuid
from decimal import Decimal

from django.db import models
from django.db.models import F, Q

from shared.tenancy import SalonScopedManager

TIPOS = ["DESCUENTO", "PRECIO", "COMISION"]
ESTADOS = ["EN_ANALISIS", "APROBADA", "RECHAZADA", "REVISADA"]
PUNTAJES = ["puntaje_contribucion", "puntaje_liquidez", "puntaje_riesgo", "puntaje_facilidad"]
PESOS = ["peso_contribucion", "peso_liquidez", "peso_riesgo", "peso_facilidad"]


def _peso(valor: str):
    # Valores de ejemplo del documento; pendientes de la decisión abierta 4.
    return models.DecimalField(max_digits=5, decimal_places=4, default=Decimal(valor))


class Decision(models.Model):
    """Contenedor de escenarios, recomendación, aprobación y seguimiento. Decidida, es inmutable (trigger).

    `servicio_id` y `creada_por` referencian a otros módulos por ID.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    salon_id = models.UUIDField()
    servicio_id = models.UUIDField()
    creada_por = models.UUIDField()
    tipo = models.CharField(max_length=10)
    titulo = models.CharField(max_length=150)
    estado = models.CharField(max_length=11, default="EN_ANALISIS")
    peso_contribucion = _peso("0.40")
    peso_liquidez = _peso("0.25")
    peso_riesgo = _peso("0.20")
    peso_facilidad = _peso("0.15")
    supuestos = models.TextField()
    recomendacion = models.JSONField(null=True, blank=True)  # decisión 14: estructurada, no texto
    escenario_elegido = models.ForeignKey(
        "Escenario", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    aprobada_por = models.UUIDField(null=True, blank=True)
    aprobada_en = models.DateTimeField(null=True, blank=True)
    motivo = models.TextField(null=True, blank=True)
    valor_esperado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fecha_revision = models.DateField(null=True, blank=True)
    valor_observado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    comentario_revision = models.TextField(null=True, blank=True)

    objects = SalonScopedManager()

    class Meta:
        db_table = "decision"
        constraints = [
            models.CheckConstraint(condition=Q(tipo__in=TIPOS), name="ck_decision_tipo"),
            models.CheckConstraint(condition=Q(estado__in=ESTADOS), name="ck_decision_estado"),
            models.CheckConstraint(
                condition=Q(peso_contribucion=1 - F("peso_liquidez") - F("peso_riesgo") - F("peso_facilidad")),
                name="ck_decision_01",
            ),
            models.CheckConstraint(
                condition=Q(**{f"{campo}__gte": 0 for campo in PESOS}), name="ck_decision_02"
            ),
            models.CheckConstraint(
                condition=~Q(estado__in=["APROBADA", "REVISADA"]) | Q(
                    escenario_elegido__isnull=False, aprobada_por__isnull=False, fecha_revision__isnull=False
                ),
                name="ck_decision_03",
            ),
        ]


class Escenario(models.Model):
    """Alternativa What-If. Nunca modifica ventas ni políticas."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    salon_id = models.UUIDField()
    decision = models.ForeignKey(Decision, on_delete=models.PROTECT, related_name="escenarios")
    nombre = models.CharField(max_length=80)
    precio_lista = models.DecimalField(max_digits=12, decimal_places=2)
    tasa_descuento = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    tasa_comision = models.DecimalField(max_digits=5, decimal_places=4)
    base_comision = models.CharField(max_length=14)
    costo_materiales = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    cantidad_supuesta = models.IntegerField()
    puntaje_contribucion = models.DecimalField(max_digits=3, decimal_places=2)
    puntaje_liquidez = models.DecimalField(max_digits=3, decimal_places=2)
    puntaje_riesgo = models.DecimalField(max_digits=3, decimal_places=2)
    puntaje_facilidad = models.DecimalField(max_digits=3, decimal_places=2)
    justificaciones = models.JSONField(default=dict, blank=True)  # {criterio: texto}, opcional

    objects = SalonScopedManager()

    class Meta:
        db_table = "escenario"
        constraints = [
            models.UniqueConstraint(fields=["decision", "nombre"], name="uq_escenario_01"),
            models.CheckConstraint(condition=Q(precio_lista__gte=0), name="ck_escenario_01"),
            models.CheckConstraint(condition=Q(tasa_descuento__range=(0, 1)), name="ck_escenario_02"),
            models.CheckConstraint(condition=Q(tasa_comision__range=(0, 1)), name="ck_escenario_03"),
            models.CheckConstraint(condition=Q(cantidad_supuesta__gte=0), name="ck_escenario_04"),
            models.CheckConstraint(
                condition=Q(**{f"{campo}__gte": 1 for campo in PUNTAJES}), name="ck_escenario_05"
            ),
            models.CheckConstraint(
                condition=Q(**{f"{campo}__lte": 5 for campo in PUNTAJES}), name="ck_escenario_06"
            ),
            models.CheckConstraint(
                condition=Q(base_comision__in=["PRECIO_LISTA", "PRECIO_COBRADO"]), name="ck_escenario_base"
            ),
            models.CheckConstraint(
                condition=Q(costo_materiales__isnull=True) | Q(costo_materiales__gte=0), name="ck_escenario_costo"
            ),
        ]
