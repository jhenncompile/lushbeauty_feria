"""Entiende preguntas con reglas: sin modelo de IA y sin enviar nada fuera (decisión 16)."""

import re
from datetime import date, datetime, timedelta
from unicodedata import combining, normalize

VERSION = "reglas-1"

# El orden decide cuando una pregunta menciona varias cosas.
INTENCIONES = (
    ("anomalias", ("anomal", "alerta", "irregular")),
    ("liquidacion", ("liquidacion", "nomina", "sueldo", "salario")),
    ("comisiones", ("comision",)),
    ("metodos", ("metodo", "forma de pago", "formas de pago", " qr", "efectivo", "transferencia", "tarjeta")),
    ("caja", ("caja", "cobr", "cierre", "ingres")),
)
FUERA = ("utilidad", "ganancia", "proyec", "pronost")  # por prefijo
# Órdenes de escritura, como palabra completa: «anuladas» o «registrados» no lo son.
ORDENES = tuple(
    forma for verbo in ("borra", "elimina", "anula", "modifica", "cambia", "aprueba", "paga", "registra")
    for forma in (verbo, verbo + "r")
) + ("borre", "elimine", "anule", "modifique", "cambie", "apruebe", "pague", "registre")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


def _plano(texto: str) -> str:
    sin_tildes = "".join(c for c in normalize("NFKD", texto.casefold()) if not combining(c))
    return " " + " ".join(re.sub(r"[^a-z0-9/]+", " ", sin_tildes).split()) + " "


def clasificar(pregunta: str) -> str | None:
    """Una de las cinco intenciones, o None si pide otra cosa (incluida cualquier escritura)."""
    texto = _plano(pregunta)
    if any(f" {raiz}" in texto for raiz in FUERA) or any(f" {orden} " in texto for orden in ORDENES):
        return None
    for intencion, claves in INTENCIONES:
        if any(clave in texto for clave in claves):
            return intencion
    return None


def _fin_de_mes(anio: int, mes: int) -> date:
    return date(anio + (mes == 12), mes % 12 + 1, 1) - timedelta(days=1)


def periodo(pregunta: str, hoy: date) -> tuple[date, date] | None:
    """El período que nombra la pregunta, o None si no nombra uno válido."""
    texto = _plano(pregunta)
    fechas = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", texto)
    if fechas:
        try:
            dias = [datetime.strptime(f, "%d/%m/%Y").date() for f in fechas[:2]]
        except ValueError:
            return None
        desde, hasta = dias[0], dias[-1]
        return (desde, hasta) if desde <= hasta else None
    lunes = hoy - timedelta(days=hoy.weekday())
    if " semana pasada " in texto or " semana anterior " in texto:
        return lunes - timedelta(days=7), lunes - timedelta(days=1)
    if " semana " in texto:
        return lunes, hoy
    if " mes pasado " in texto or " mes anterior " in texto:
        fin = hoy.replace(day=1) - timedelta(days=1)
        return fin.replace(day=1), fin
    if " este mes " in texto or " del mes " in texto:
        return hoy.replace(day=1), hoy
    if " ayer " in texto:
        return (hoy - timedelta(days=1),) * 2
    if " hoy " in texto:
        return hoy, hoy
    for numero, nombre in enumerate(MESES, start=1):
        if f" {nombre} " in texto:
            anio = hoy.year if numero <= hoy.month else hoy.year - 1
            return date(anio, numero, 1), min(_fin_de_mes(anio, numero), hoy)
    return None
