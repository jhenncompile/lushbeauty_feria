from decimal import Decimal

from rest_framework import serializers


def _importe(**extra):
    return serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), **extra)


def _tasa():
    return serializers.DecimalField(max_digits=5, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("1"))


def _puntaje():
    return serializers.DecimalField(max_digits=3, decimal_places=2, min_value=Decimal("1"), max_value=Decimal("5"))


class Justificaciones(serializers.Serializer):
    """Texto opcional por criterio; lo vacío no se guarda y un criterio desconocido se rechaza."""

    contribucion = serializers.CharField(max_length=300, required=False, allow_blank=True)
    liquidez = serializers.CharField(max_length=300, required=False, allow_blank=True)
    riesgo = serializers.CharField(max_length=300, required=False, allow_blank=True)
    facilidad = serializers.CharField(max_length=300, required=False, allow_blank=True)

    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError("Criterio desconocido.")
        return {c: v for c, v in super().to_internal_value(data).items() if v}


class EscenarioEntrada(serializers.Serializer):
    nombre = serializers.CharField(max_length=80)
    precio_lista = _importe()
    tasa_descuento = _tasa()
    tasa_comision = _tasa()
    base_comision = serializers.ChoiceField(choices=["PRECIO_LISTA", "PRECIO_COBRADO"])
    costo_materiales = _importe(allow_null=True)  # obligatorio enviarlo; null = no se conoce
    cantidad_supuesta = serializers.IntegerField(min_value=0, max_value=1_000_000)
    puntaje_contribucion = _puntaje()
    puntaje_liquidez = _puntaje()
    puntaje_riesgo = _puntaje()
    puntaje_facilidad = _puntaje()
    justificaciones = Justificaciones(required=False)


class DecisionEntrada(serializers.Serializer):
    servicio_id = serializers.UUIDField()
    tipo = serializers.ChoiceField(choices=["DESCUENTO", "PRECIO", "COMISION"])
    titulo = serializers.CharField(max_length=150)
    supuestos = serializers.CharField(max_length=2000)
    escenarios = EscenarioEntrada(many=True)


class ComparacionEntrada(serializers.Serializer):
    referencia = serializers.UUIDField(required=False)
