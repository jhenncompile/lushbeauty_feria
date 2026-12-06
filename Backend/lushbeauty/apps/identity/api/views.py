import uuid

from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.contracts import historial
from apps.identity.api.permissions import TienePermiso
from apps.identity.api.serializers import LoginSerializer, usuario_publico
from apps.identity.api.throttling import LimiteDeInicioDeSesion
from apps.identity.services import consultas, sesion
from shared.red import ip_del_cliente


def _perfil(usuario) -> dict:
    roles = sesion.roles_de(usuario)
    return usuario_publico(usuario, roles, sesion.permisos_de(usuario))


class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [LimiteDeInicioDeSesion]

    def post(self, request):
        datos = LoginSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        resultado = sesion.iniciar_sesion(
            datos.validated_data["email"], datos.validated_data["password"],
            direccion_ip=ip_del_cliente(request),
        )
        if resultado is None:
            return Response({"detail": "Credenciales incorrectas."}, status=401)
        return Response({
            "token": resultado.token,
            "usuario": {
                "id": resultado.usuario_id, "salon_id": resultado.salon_id,
                "nombre": resultado.nombre, "email": resultado.email,
                "roles": list(resultado.roles), "permisos": list(resultado.permisos),
            },
        })


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_perfil(request.user))


class UsuariosView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "ADMIN_USUARIOS"

    def get(self, request):
        return Response([_perfil(u) for u in consultas.listar_usuarios()])


class UsuarioDetalleView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "ADMIN_USUARIOS"

    def get(self, request, usuario_id):
        usuario = consultas.obtener_usuario(usuario_id)
        if usuario is None:
            return Response({"detail": "No encontrado."}, status=404)
        return Response(_perfil(usuario))


class HistorialView(APIView):
    """Historial de acciones del salón, con el nombre del actor ('Sistema' si no hubo usuario)."""

    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "AUDITORIA_VER"

    def get(self, request):
        try:
            usuario_id = uuid.UUID(request.query_params["usuario_id"]) if "usuario_id" in request.query_params else None
            limite = int(request.query_params.get("limite", 100))
        except ValueError:
            return Response({"detail": "usuario_id o limite inválido."}, status=400)
        entradas = historial(usuario_id=usuario_id, accion=request.query_params.get("accion"), limite=limite)
        nombres = consultas.nombres_de_usuarios(e.usuario_id for e in entradas if e.usuario_id)
        return Response([{
            "id": str(e.id), "ocurrido_en": e.ocurrido_en.isoformat(),
            "usuario_id": str(e.usuario_id) if e.usuario_id else None,
            "usuario": nombres.get(e.usuario_id, "Sistema"),
            "accion": e.accion, "entidad": e.entidad,
            "entidad_id": str(e.entidad_id) if e.entidad_id else None,
            "valor_anterior": e.valor_anterior, "valor_nuevo": e.valor_nuevo, "direccion_ip": e.direccion_ip,
        } for e in entradas])
