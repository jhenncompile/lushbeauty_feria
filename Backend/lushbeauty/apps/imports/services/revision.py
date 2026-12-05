"""Registra una planilla para revisión humana. No escribe ventas ni acepta filas."""

from datetime import date, time
from hashlib import sha256

from django.db import IntegrityError, transaction
from openpyxl.utils import column_index_from_string, get_column_letter

from apps.imports.domain.filas import clasificar_filas
from apps.imports.domain.mapeo import ENCABEZADOS
from apps.imports.persistence.models import FilaImportacion, Importacion
from apps.imports.services.libro import MAX_COLUMNAS, PlanillaInvalida, abrir_libro
from shared.tenancy import salon_actual


MAX_FILAS = 2000


class ArchivoRepetido(Exception):
    pass


def _validar_mapeo(mapeo, libro):
    nombres = [hoja["hoja"] for hoja in mapeo]
    if not nombres or len(set(nombres)) != len(nombres):
        raise PlanillaInvalida("El mapeo debe indicar cada hoja una sola vez.")
    for hoja in mapeo:
        if hoja["hoja"] not in libro.sheetnames:
            raise PlanillaInvalida(f"La planilla no tiene la hoja «{hoja['hoja']}».")
        columnas = hoja["columnas"]
        if "servicio" not in columnas or not set(columnas) <= set(ENCABEZADOS):
            raise PlanillaInvalida("Cada hoja necesita la columna del servicio y solo campos conocidos.")
        if len(set(columnas.values())) != len(columnas):
            raise PlanillaInvalida("Una columna no puede asignarse a dos campos.")
        for letra in columnas.values():
            try:
                valida = letra.isupper() and column_index_from_string(letra) <= MAX_COLUMNAS
            except ValueError:
                valida = False
            if not valida:
                raise PlanillaInvalida(f"La columna «{letra}» no es válida.")


def _texto(valor) -> str:
    return valor.isoformat() if isinstance(valor, (date, time)) else str(valor)


def _leer_hoja(hoja, fila_encabezado, disponibles):
    filas = []
    for numero, valores in enumerate(
        hoja.iter_rows(min_row=fila_encabezado + 1, max_col=MAX_COLUMNAS, values_only=True),
        start=fila_encabezado + 1,
    ):
        datos = {
            get_column_letter(indice): _texto(valor)
            for indice, valor in enumerate(valores, start=1)
            if valor is not None and str(valor).strip()
        }
        if not datos:
            continue
        if len(filas) >= disponibles:
            raise PlanillaInvalida(f"La planilla admite hasta {MAX_FILAS} filas por carga.")
        filas.append((numero, datos))
    return filas


def _leer(archivo, mapeo):
    with abrir_libro(archivo) as libro:
        _validar_mapeo(mapeo, libro)
        leidas = []
        for hoja in mapeo:
            filas = _leer_hoja(libro[hoja["hoja"]], hoja["fila_encabezado"], MAX_FILAS - len(leidas))
            if not filas:
                raise PlanillaInvalida(f"La hoja «{hoja['hoja']}» no tiene filas después del encabezado.")
            leidas += [(hoja["hoja"], f) for f in clasificar_filas(filas, hoja["columnas"]["servicio"])]
        omitidas = [nombre for nombre in libro.sheetnames if nombre not in {h["hoja"] for h in mapeo}]
    return leidas, omitidas


def registrar_revision(archivo, nombre_archivo, mapeo, *, usuario_id):
    """Guarda la planilla y todas sus filas en una transacción."""
    archivo.seek(0)
    huella = sha256(archivo.read()).hexdigest()
    archivo.seek(0)
    filas, omitidas = _leer(archivo, mapeo)
    try:
        with transaction.atomic():
            importacion = Importacion.objects.create(
                salon_id=salon_actual(), usuario_id=usuario_id,
                nombre_archivo=nombre_archivo[:200], hash_archivo=huella,
            )
            FilaImportacion.objects.bulk_create([
                FilaImportacion(
                    salon_id=importacion.salon_id, importacion=importacion, hoja=hoja,
                    numero_fila=f.numero_fila, datos_originales=f.datos, texto_servicio=f.texto_servicio,
                    estado=f.estado, observacion=f.observacion,
                )
                for hoja, f in filas
            ])
    except IntegrityError as error:
        if "uq_importacion_01" not in str(error):
            raise
        raise ArchivoRepetido("Esta planilla ya fue cargada.") from error
    return {**obtener_revision(importacion.id), "hojas_omitidas": omitidas}


def obtener_revision(importacion_id):
    """Reporte fila por fila de una carga del salón activo, o None."""
    importacion = Importacion.objects.filter(id=importacion_id).first()
    if importacion is None:
        return None
    filas = list(
        FilaImportacion.objects.filter(importacion=importacion)
        .order_by("hoja", "numero_fila")
        .values("id", "hoja", "numero_fila", "datos_originales", "texto_servicio", "estado", "observacion")
    )
    resumen = {"total": len(filas), "ACEPTADA": 0, "PENDIENTE": 0, "RECHAZADA": 0}
    for fila in filas:
        resumen[fila["estado"]] += 1
        fila["id"] = str(fila["id"])
    return {
        "id": str(importacion.id), "estado": importacion.estado,
        "nombre_archivo": importacion.nombre_archivo, "resumen": resumen, "filas": filas,
    }
