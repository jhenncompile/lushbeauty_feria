from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.contracts import TienePermiso
from apps.notifications.services.outbox import listar_eventos, reintentar

PERMISO = "ADMIN_USUARIOS"  # administración del salón: hoy solo la administradora


class EventosView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = PERMISO

    def get(self, request):
        return Response(listar_eventos())


class ReintentarView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = PERMISO

    def post(self, request, evento_id):
        evento = reintentar(evento_id)
        if evento is None:
            return Response({"detail": "Solo se puede reintentar un aviso fallido."}, status=409)
        return Response({"id": str(evento.id), "estado": evento.estado, "intentos": evento.intentos})
