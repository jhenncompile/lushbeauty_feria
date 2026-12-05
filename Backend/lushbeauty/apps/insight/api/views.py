from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.contracts import registrar_acceso_denegado
from apps.identity.contracts import permisos_de
from apps.insight.contracts import SinPermiso, responder


class PreguntaEntrada(serializers.Serializer):
    pregunta = serializers.CharField(max_length=300)
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)


class PreguntasView(APIView):
    """Solo quien ve reportes del salón (`REPORTES_VER`); algunas preguntas piden además otro permiso."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        entrada = PreguntaEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        permisos = permisos_de(request.user)
        try:
            if "REPORTES_VER" not in permisos:
                raise SinPermiso("REPORTES_VER")
            return Response(responder(permisos=permisos, **entrada.validated_data))
        except SinPermiso as error:
            registrar_acceso_denegado(permiso=error.permiso, ruta=request.path, metodo=request.method,
                                      direccion_ip=request.META.get("REMOTE_ADDR"))
            return Response({"detail": "No tiene permiso para consultar eso."}, status=403)
