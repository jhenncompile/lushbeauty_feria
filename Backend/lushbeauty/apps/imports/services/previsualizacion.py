from zipfile import BadZipFile, ZipFile
from zlib import error as ErrorCompresion

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from apps.imports.domain.mapeo import proponer_campos


MAX_ARCHIVO_BYTES = 5 * 1024 * 1024
MAX_DESCOMPRIMIDO_BYTES = 32 * 1024 * 1024
MAX_HOJAS = 30
MAX_FILAS_ENCABEZADO = 20
MAX_COLUMNAS = 128


class PlanillaInvalida(ValueError):
    pass


def _mapear_hoja(hoja):
    alternativa = None
    for numero, fila in enumerate(
        hoja.iter_rows(max_row=MAX_FILAS_ENCABEZADO, max_col=MAX_COLUMNAS, values_only=True),
        start=1,
    ):
        encabezados = tuple(str(valor) if valor is not None else "" for valor in fila)
        if not any(texto.strip() for texto in encabezados):
            continue
        campos = proponer_campos(encabezados)
        propuesta = {
            "nombre": hoja.title,
            "fila_encabezado": numero,
            "columnas": [
                {"columna": get_column_letter(indice), "encabezado": texto, "campo_sugerido": campo}
                for indice, (texto, campo) in enumerate(zip(encabezados, campos), start=1)
                if texto.strip()
            ],
        }
        if sum(campo is not None for campo in campos) >= 2:
            return propuesta
        if alternativa is None:
            alternativa = propuesta
    return alternativa or {"nombre": hoja.title, "fila_encabezado": None, "columnas": []}


def proponer_mapeo(archivo):
    """Inspecciona un archivo binario seekable y devuelve las columnas de cada hoja."""
    try:
        with ZipFile(archivo) as contenedor:
            if sum(entrada.file_size for entrada in contenedor.infolist()) > MAX_DESCOMPRIMIDO_BYTES:
                raise PlanillaInvalida("El contenido de la planilla supera el tamaño permitido.")
        libro = load_workbook(archivo, read_only=True, data_only=True, keep_links=False)
        try:
            if len(libro.worksheets) > MAX_HOJAS:
                raise PlanillaInvalida(f"La planilla admite hasta {MAX_HOJAS} hojas.")
            if any((hoja.max_column or 0) > MAX_COLUMNAS for hoja in libro.worksheets):
                raise PlanillaInvalida(f"Cada hoja admite hasta {MAX_COLUMNAS} columnas.")
            hojas = [_mapear_hoja(hoja) for hoja in libro.worksheets]
        finally:
            libro.close()
    except PlanillaInvalida:
        raise
    except (BadZipFile, ErrorCompresion, InvalidFileException, KeyError, OSError,
            RuntimeError, SyntaxError, TypeError, ValueError) as error:
        raise PlanillaInvalida("No se pudo leer el archivo XLSX.") from error

    if not any(hoja["columnas"] for hoja in hojas):
        raise PlanillaInvalida("No se encontraron encabezados en la planilla.")
    return {"hojas": hojas}
