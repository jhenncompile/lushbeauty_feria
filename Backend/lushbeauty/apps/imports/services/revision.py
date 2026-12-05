"""Registra una planilla para revisión humana. No escribe ventas ni acepta filas."""

from datetime import date, time
from hashlib import sha256

from django.db import IntegrityError, transaction
from openpyxl.utils import column_index_from_string, get_column_letter

from apps.catalog import contracts as catalogo
from apps.imports.domain.conversion import leer_monto
from apps.imports.domain.filas import clasificar_filas
from apps.imports.domain.mapeo import ENCABEZADOS, normalizar_encabezado
from apps.imports.domain.precio import precio_distinto
from apps.imports.domain.sugerencia import sugerir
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
                mapeo={hoja["hoja"]: hoja["columnas"] for hoja in mapeo},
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


def _sugerencias(filas):
    """{fila_id: sugerencia} para las filas pendientes. Los alias salen de las filas ya aceptadas."""
    nombres = {s.id: s.nombre for s in catalogo.listar_servicios() if s.activo}
    alias = {
        normalizar_encabezado(texto): servicio_id
        for texto, servicio_id in FilaImportacion.objects.filter(estado="ACEPTADA", division__isnull=True)
        .order_by("importacion__cargada_en").values_list("texto_servicio", "servicio_id")
    }
    sugeridas = {}
    for fila in filas:
        hallada = sugerir(fila["texto_servicio"], nombres, alias) if fila["estado"] == "PENDIENTE" else None
        if hallada:
            servicio_id, origen = hallada
            sugeridas[fila["id"]] = {"servicio_id": str(servicio_id), "nombre": nombres[servicio_id], "origen": origen}
    return sugeridas


def _divisiones_aprendidas():
    """{texto normalizado: partes} según la última fila dividida y aceptada con ese texto."""
    return {
        normalizar_encabezado(texto): partes
        for texto, partes in FilaImportacion.objects.filter(estado="ACEPTADA", division__isnull=False)
        .order_by("importacion__cargada_en").values_list("texto_servicio", "division")
    }


def _con_nombres(partes, servicios):
    """Las partes con el nombre del servicio, o None si alguna apunta a un servicio que ya no está activo."""
    if not partes:
        return None
    salida = []
    for parte in partes:
        servicio = servicios.get(parte["servicio_id"])
        if servicio is None or not servicio.activo:
            return None
        salida.append({**parte, "nombre": servicio.nombre})
    return salida


def listar_importaciones():
    return [
        {"id": str(i.id), "nombre_archivo": i.nombre_archivo, "estado": i.estado,
         "cargada_en": i.cargada_en.isoformat()}
        for i in Importacion.objects.order_by("-cargada_en")[:50]
    ]


def obtener_revision(importacion_id):
    """Reporte fila por fila de una carga del salón activo, o None."""
    importacion = Importacion.objects.filter(id=importacion_id).first()
    if importacion is None:
        return None
    filas = list(
        FilaImportacion.objects.filter(importacion=importacion)
        .order_by("hoja", "numero_fila")
        .values("id", "hoja", "numero_fila", "datos_originales", "texto_servicio", "estado", "observacion",
                "servicio_id", "venta_id", "division")
    )
    sugerencias = _sugerencias(filas)
    servicios = {s.id: s for s in catalogo.listar_servicios()}
    for fila in filas:
        servicio = servicios.get(fila["servicio_id"]) if fila["venta_id"] is None and not fila["division"] else None
        fila["precio_distinto"] = None if servicio is None else precio_distinto(
            fila["datos_originales"], importacion.mapeo.get(fila["hoja"], {}), servicio)
    por_id = {str(s.id): s for s in servicios.values()}
    aprendidas = _divisiones_aprendidas()
    for fila in filas:
        columna = importacion.mapeo.get(fila["hoja"], {}).get("monto", "")
        monto = leer_monto(fila["datos_originales"].get(columna, ""))
        fila["monto"] = None if monto is None else f"{monto:.2f}"
        fila["division"] = _con_nombres(fila["division"], por_id)
        fila["division_sugerida"] = None
        if fila["estado"] == "PENDIENTE" and monto is not None:
            clave = normalizar_encabezado(fila["texto_servicio"])
            fila["division_sugerida"] = _con_nombres(aprendidas.get(clave), por_id)
    resumen = {"total": len(filas), "ACEPTADA": 0, "PENDIENTE": 0, "RECHAZADA": 0}
    for fila in filas:
        resumen[fila["estado"]] += 1
        # Un texto que ya se dividió como combo no se sugiere como un solo servicio.
        fila["sugerencia"] = None if fila["division_sugerida"] else sugerencias.get(fila["id"])
        for campo in ("id", "servicio_id", "venta_id"):
            fila[campo] = None if fila[campo] is None else str(fila[campo])
    return {
        "id": str(importacion.id), "estado": importacion.estado,
        "nombre_archivo": importacion.nombre_archivo, "mapeo": importacion.mapeo, "resumen": resumen, "filas": filas,
    }
