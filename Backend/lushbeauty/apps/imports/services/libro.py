from contextlib import contextmanager
from zipfile import BadZipFile, ZipFile
from zlib import error as ErrorCompresion

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


MAX_ARCHIVO_BYTES = 5 * 1024 * 1024
MAX_DESCOMPRIMIDO_BYTES = 32 * 1024 * 1024
MAX_HOJAS = 30
MAX_COLUMNAS = 128


class PlanillaInvalida(ValueError):
    pass


@contextmanager
def abrir_libro(archivo):
    """Abre un XLSX en solo lectura con límites de tamaño; los errores de lectura son `PlanillaInvalida`."""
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
            yield libro
        finally:
            libro.close()
    except PlanillaInvalida:
        raise
    except (BadZipFile, ErrorCompresion, InvalidFileException, KeyError, OSError,
            RuntimeError, SyntaxError, TypeError, ValueError) as error:
        raise PlanillaInvalida("No se pudo leer el archivo XLSX.") from error
