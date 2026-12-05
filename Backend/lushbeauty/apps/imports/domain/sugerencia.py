"""Sugiere un servicio del catálogo para un texto de planilla. Solo sugiere: acepta una persona."""

from rapidfuzz import fuzz

from apps.imports.domain.mapeo import normalizar_encabezado as normalizar


UMBRAL = 80


def sugerir(texto: str, catalogo: dict, alias: dict) -> tuple | None:
    """`catalogo`: {id: nombre}; `alias`: {texto normalizado: id}. Devuelve (id, origen) o None."""
    clave = normalizar(texto)
    if not clave:
        return None
    for servicio_id, nombre in catalogo.items():
        if normalizar(nombre) == clave:
            return servicio_id, "CATALOGO"
    if alias.get(clave) in catalogo:
        return alias[clave], "ALIAS"
    puntajes = sorted(
        ((fuzz.WRatio(clave, normalizar(nombre)), servicio_id) for servicio_id, nombre in catalogo.items()),
        key=lambda par: par[0], reverse=True,
    )
    if not puntajes or puntajes[0][0] < UMBRAL or (len(puntajes) > 1 and puntajes[1][0] == puntajes[0][0]):
        return None
    return puntajes[0][1], "APROXIMADA"
