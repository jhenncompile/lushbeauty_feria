from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.decision_scenarios.contracts import DecisionRechazada
from apps.identity.contracts import TienePermiso
from apps.recommendations import contracts as ciclo


class AprobacionEntrada(serializers.Serializer):
    escenario_id = serializers.UUIDField()
    motivo = serializers.CharField(max_length=2000)
    fecha_revision = serializers.DateField()


class RechazoEntrada(serializers.Serializer):
    motivo = serializers.CharField(max_length=2000)


def _validar(serializer, datos):
    entrada = serializer(data=datos)
    entrada.is_valid(raise_exception=True)
    return entrada.validated_data


class _Vista(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "DECISION_APROBAR"

    def handle_exception(self, exc):
        if isinstance(exc, DecisionRechazada):
            return Response({"detail": exc.mensaje, "codigo": exc.codigo}, status=exc.estado)
        return super().handle_exception(exc)


class RecomendacionView(_Vista):
    permiso_requerido = "DECISION_ANALIZAR"

    def get(self, request, decision_id):
        return Response(ciclo.obtener(decision_id))

    def post(self, request, decision_id):
        return Response(ciclo.emitir(decision_id), status=201)


class AprobarView(_Vista):
    def post(self, request, decision_id):
        return Response(ciclo.aprobar(decision_id, **_validar(AprobacionEntrada, request.data)))


class RechazarView(_Vista):
    def post(self, request, decision_id):
        return Response(ciclo.rechazar(decision_id, **_validar(RechazoEntrada, request.data)))
