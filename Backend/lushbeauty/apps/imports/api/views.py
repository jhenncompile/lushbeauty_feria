from rest_framework import serializers
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.contracts import TienePermiso
from apps.imports.contracts import MAX_ARCHIVO_BYTES, PlanillaInvalida, proponer_mapeo


class ArchivoEntrada(serializers.Serializer):
    archivo = serializers.FileField()

    def validate_archivo(self, archivo):
        if not archivo.name.lower().endswith(".xlsx"):
            raise serializers.ValidationError("Selecciona un archivo .xlsx.")
        if archivo.size > MAX_ARCHIVO_BYTES:
            raise serializers.ValidationError("El archivo supera el límite de 5 MiB.")
        return archivo


class ImportacionesView(APIView):
    parser_classes = [MultiPartParser]
    permission_classes = [IsAuthenticated, TienePermiso]
    permiso_requerido = "IMPORTACION_GESTIONAR"

    def post(self, request):
        entrada = ArchivoEntrada(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            resultado = proponer_mapeo(entrada.validated_data["archivo"])
        except PlanillaInvalida as error:
            raise serializers.ValidationError({"archivo": [str(error)]}) from error
        return Response(resultado)
