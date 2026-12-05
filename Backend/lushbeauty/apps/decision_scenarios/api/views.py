from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.decision_scenarios import contracts as escenarios
from apps.decision_scenarios.api import serializers as ser
from apps.identity.contracts import TienePermiso


class _Vista(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "DECISION_ANALIZAR"

    def handle_exception(self, exc):
        if isinstance(exc, escenarios.DecisionRechazada):
            return Response({"detail": exc.mensaje, "codigo": exc.codigo}, status=exc.estado)
        return super().handle_exception(exc)


def _validar(serializer, datos):
    entrada = serializer(data=datos)
    entrada.is_valid(raise_exception=True)
    return entrada.validated_data


class DecisionesView(_Vista):
    def get(self, request):
        return Response(escenarios.listar())

    def post(self, request):
        return Response(escenarios.crear_decision(**_validar(ser.DecisionEntrada, request.data)), status=201)


class DecisionView(_Vista):
    def get(self, request, decision_id):
        filtro = _validar(ser.ComparacionEntrada, request.query_params)
        return Response(escenarios.comparar(decision_id, referencia_id=filtro.get("referencia")))


class EscenariosView(_Vista):
    def post(self, request, decision_id):
        datos = _validar(ser.EscenarioEntrada, request.data)
        return Response(escenarios.agregar_escenario(decision_id, datos), status=201)


class EscenarioView(_Vista):
    def put(self, request, decision_id, escenario_id):
        datos = _validar(ser.EscenarioEntrada, request.data)
        return Response(escenarios.editar_escenario(decision_id, escenario_id, datos))
