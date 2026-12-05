from decimal import Decimal

from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.criteria_evaluation import contracts as evaluacion
from apps.decision_scenarios.contracts import DecisionRechazada
from apps.identity.contracts import TienePermiso


def _fraccion(**extra):
    return serializers.DecimalField(
        max_digits=5, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("1"), **extra
    )


class PesosEntrada(serializers.Serializer):
    contribucion = _fraccion()
    liquidez = _fraccion()
    riesgo = _fraccion()
    facilidad = _fraccion()
    normalizar = serializers.BooleanField(default=False)


class MatrizEntrada(serializers.Serializer):
    peso_contribucion = _fraccion(required=False)


class DemandaEntrada(serializers.Serializer):
    escenario = serializers.UUIDField()
    desde = serializers.IntegerField(min_value=0, max_value=1_000_000, default=90)
    hasta = serializers.IntegerField(min_value=0, max_value=1_000_000, default=140)


def _validar(serializer, datos):
    entrada = serializer(data=datos)
    entrada.is_valid(raise_exception=True)
    return entrada.validated_data


class _Vista(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "DECISION_ANALIZAR"

    def handle_exception(self, exc):
        if isinstance(exc, evaluacion.EvaluacionRechazada):
            return Response({"detail": exc.mensaje, "codigo": exc.codigo, **exc.detalle}, status=422)
        if isinstance(exc, DecisionRechazada):
            return Response({"detail": exc.mensaje, "codigo": exc.codigo}, status=exc.estado)
        return super().handle_exception(exc)


class MatrizView(_Vista):
    def get(self, request, decision_id):
        filtro = _validar(MatrizEntrada, request.query_params)
        return Response(evaluacion.obtener_matriz(decision_id, **filtro))


class PesosView(_Vista):
    def put(self, request, decision_id):
        datos = dict(_validar(PesosEntrada, request.data))
        normalizar = datos.pop("normalizar")
        return Response(evaluacion.cambiar_pesos(decision_id, datos, normalizar=normalizar))


class DemandaView(_Vista):
    def get(self, request, decision_id):
        filtro = _validar(DemandaEntrada, request.query_params)
        return Response(evaluacion.sensibilidad_demanda(
            decision_id, filtro["escenario"], desde=filtro["desde"], hasta=filtro["hasta"]
        ))
