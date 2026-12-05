from openpyxl.utils import get_column_letter

from apps.imports.domain.mapeo import proponer_campos
from apps.imports.services.libro import MAX_COLUMNAS, PlanillaInvalida, abrir_libro


MAX_FILAS_ENCABEZADO = 20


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
    with abrir_libro(archivo) as libro:
        hojas = [_mapear_hoja(hoja) for hoja in libro.worksheets]

    if not any(hoja["columnas"] for hoja in hojas):
        raise PlanillaInvalida("No se encontraron encabezados en la planilla.")
    return {"hojas": hojas}
