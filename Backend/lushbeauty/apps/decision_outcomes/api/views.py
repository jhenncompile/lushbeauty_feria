from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.decision_outcomes import contracts as seguimiento
from apps.decision_scenarios.contracts import DecisionRechazada
from apps.identity.contracts import TienePermiso


class ResultadoEntrada(serializers.Serializer):
    valor_observado = serializers.DecimalField(max_digits=12, decimal_places=2)
    comentario = serializers.CharField(max_length=2000)


class _Vista(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]

    def handle_exception(self, exc):
        if isinstance(exc, DecisionRechazada):
            return Response({"detail": exc.mensaje, "codigo": exc.codigo}, status=exc.estado)
        return super().handle_exception(exc)


class SeguimientoView(_Vista):
    permiso_requerido = "DECISION_APROBAR"

    def post(self, request, decision_id):
        entrada = ResultadoEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        return Response(seguimiento.registrar_resultado(decision_id, **entrada.validated_data))


class BitacoraView(_Vista):
    permiso_requerido = "DECISION_ANALIZAR"

    def get(self, request):
        return Response(seguimiento.bitacora())
