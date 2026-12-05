"""Clasificación de las filas leídas. Ninguna fila con datos se descarta en silencio."""

from dataclasses import dataclass

from apps.imports.domain.mapeo import normalizar_encabezado


MAX_TEXTO_SERVICIO = 160


@dataclass(frozen=True)
class FilaClasificada:
    numero_fila: int
    datos: dict[str, str]
    texto_servicio: str
    estado: str
    observacion: str | None


def clasificar_filas(filas, columna_servicio: str) -> list[FilaClasificada]:
    """`filas` es una secuencia de (número, {columna: texto}) de una misma hoja."""
    vistas: dict[tuple, int] = {}
    clasificadas = []
    for numero, datos in filas:
        texto = datos.get(columna_servicio, "").strip()
        clave = tuple(sorted((columna, normalizar_encabezado(valor) or valor) for columna, valor in datos.items()))
        original = vistas.setdefault(clave, numero)
        estado, observacion = "PENDIENTE", None
        if not texto:
            estado, observacion = "RECHAZADA", "Falta el servicio."
        elif len(texto) > MAX_TEXTO_SERVICIO:
            estado, observacion = "RECHAZADA", f"El servicio supera los {MAX_TEXTO_SERVICIO} caracteres."
        elif original != numero:
            observacion = f"Posible duplicado de la fila {original}."
        clasificadas.append(FilaClasificada(numero, datos, texto[:MAX_TEXTO_SERVICIO], estado, observacion))
    return clasificadas
