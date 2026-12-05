from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.guard.contracts import AlertaRechazada, analizar, listar, revisar
from apps.identity.contracts import TienePermiso


class RangoEntrada(serializers.Serializer):
    desde = serializers.DateField()
    hasta = serializers.DateField()


def _responder(accion):
    try:
        return Response(accion())
    except AlertaRechazada as error:
        return Response({"detail": error.mensaje, "codigo": error.codigo}, status=error.estado)


class _Vista(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "ALERTA_REVISAR"


class AlertasView(_Vista):
    def get(self, request):
        estado = request.query_params.get("estado")
        return Response(listar(estado if estado in ("PENDIENTE", "REVISADA") else None))


class AnalisisView(_Vista):
    def post(self, request):
        rango = RangoEntrada(data=request.data)
        rango.is_valid(raise_exception=True)
        return _responder(lambda: analizar(**rango.validated_data))


class RevisionView(_Vista):
    def post(self, request, alerta_id):
        return _responder(lambda: revisar(alerta_id, usuario_id=request.user.id))
