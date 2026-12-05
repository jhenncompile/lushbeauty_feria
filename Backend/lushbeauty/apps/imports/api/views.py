from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.contracts import TienePermiso
from apps.sales.contracts import METODOS_PAGO
from apps.imports.contracts import (
    MAX_ARCHIVO_BYTES,
    ArchivoRepetido,
    PlanillaInvalida,
    RevisionRechazada,
    confirmar,
    dividir_fila,
    listar_importaciones,
    obtener_revision,
    revisar_filas,
    proponer_mapeo,
    registrar_revision,
)


class ArchivoEntrada(serializers.Serializer):
    archivo = serializers.FileField()

    def validate_archivo(self, archivo):
        if not archivo.name.lower().endswith(".xlsx"):
            raise serializers.ValidationError("Selecciona un archivo .xlsx.")
        if archivo.size > MAX_ARCHIVO_BYTES:
            raise serializers.ValidationError("El archivo supera el límite de 5 MiB.")
        return archivo


class HojaMapeada(serializers.Serializer):
    hoja = serializers.CharField(max_length=80, trim_whitespace=False)
    fila_encabezado = serializers.IntegerField(min_value=1, max_value=1000)
    columnas = serializers.DictField(child=serializers.CharField(max_length=3))


class RevisionEntrada(ArchivoEntrada):
    mapeo = serializers.JSONField(binary=True)

    def validate_mapeo(self, mapeo):
        hojas = HojaMapeada(data=mapeo, many=True)
        hojas.is_valid(raise_exception=True)
        return hojas.validated_data


class ImportacionesView(APIView):
    parser_classes = [MultiPartParser]
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def get(self, request):
        return Response(listar_importaciones())

    def post(self, request):
        entrada = ArchivoEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            resultado = proponer_mapeo(entrada.validated_data["archivo"])
        except PlanillaInvalida as error:
            raise serializers.ValidationError({"archivo": [str(error)]}) from error
        return Response(resultado)


class RevisionesView(APIView):
    parser_classes = [MultiPartParser]
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def post(self, request):
        entrada = RevisionEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        archivo = entrada.validated_data["archivo"]
        try:
            resultado = registrar_revision(
                archivo, archivo.name, entrada.validated_data["mapeo"], usuario_id=request.user.id
            )
        except PlanillaInvalida as error:
            raise serializers.ValidationError({"archivo": [str(error)]}) from error
        except ArchivoRepetido as error:
            return Response({"detail": str(error), "codigo": "ARCHIVO_REPETIDO"}, status=409)
        return Response(resultado, status=201)


class RevisionView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def get(self, request, importacion_id):
        revision = obtener_revision(importacion_id)
        if revision is None:
            raise NotFound("La importación no existe.")
        return Response(revision)


class FilasEntrada(serializers.Serializer):
    filas = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=2000)
    estado = serializers.ChoiceField(choices=["ACEPTADA", "RECHAZADA", "PENDIENTE"])
    servicio_id = serializers.UUIDField(required=False, allow_null=True)
    motivo = serializers.CharField(required=False, allow_blank=True, max_length=250)


class ParteEntrada(serializers.Serializer):
    servicio_id = serializers.UUIDField()
    monto = serializers.DecimalField(max_digits=11, decimal_places=2)


class DivisionEntrada(serializers.Serializer):
    partes = ParteEntrada(many=True)


class ConfirmacionEntrada(serializers.Serializer):
    metodo_pago = serializers.ChoiceField(choices=sorted(METODOS_PAGO), required=False, allow_null=True)
    especialistas = serializers.DictField(child=serializers.UUIDField(), required=False)
    especialista_sin_nombre = serializers.UUIDField(required=False, allow_null=True)
    precio_de_planilla = serializers.ListField(child=serializers.UUIDField(), required=False, max_length=2000)


def _responder(accion):
    try:
        return Response(accion())
    except RevisionRechazada as error:
        return Response({"detail": error.mensaje, "codigo": error.codigo}, status=error.estado)


class FilasView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def post(self, request, importacion_id):
        entrada = FilasEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        return _responder(lambda: revisar_filas(importacion_id, datos.pop("filas"), **datos))


class DivisionView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def post(self, request, importacion_id, fila_id):
        entrada = DivisionEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        return _responder(lambda: dividir_fila(importacion_id, fila_id, entrada.validated_data["partes"]))


class ConfirmacionView(APIView):
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def post(self, request, importacion_id):
        entrada = ConfirmacionEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        return _responder(lambda: confirmar(importacion_id, usuario=request.user, **entrada.validated_data))
