from collections import Counter
from unicodedata import combining, normalize


def normalizar_encabezado(texto: str) -> str:
    sin_tildes = "".join(letra for letra in normalize("NFKD", texto) if not combining(letra))
    palabras = "".join(letra if letra.isalnum() else " " for letra in sin_tildes.casefold())
    return " ".join(palabras.split())


ENCABEZADOS = {
    "fecha": ("fecha", "dia", "fecha de atencion"),
    "cliente": ("cliente", "clienta", "nombre del cliente", "nombre de la clienta"),
    "especialista": ("especialista", "profesional", "atendido por"),
    "servicio": ("servicio", "servicios", "tratamiento", "detalle del servicio"),
    "monto": ("monto", "precio", "importe", "precio bs", "importe bs", "monto bs"),
    "descuento": ("descuento", "desc", "descto"),
    "comision": ("comision", "comision bs"),
    "propina": ("propina", "propina bs"),
    "metodo_pago": ("metodo de pago", "forma de pago", "medio de pago"),
    "observaciones": ("observaciones", "observacion", "nota", "notas"),
}
CAMPO_POR_ENCABEZADO = {
    variante: campo for campo, variantes in ENCABEZADOS.items() for variante in variantes
}


def proponer_campos(encabezados: tuple[str, ...]) -> tuple[str | None, ...]:
    campos = tuple(CAMPO_POR_ENCABEZADO.get(normalizar_encabezado(texto)) for texto in encabezados)
    cantidades = Counter(campos)
    return tuple(campo if cantidades[campo] == 1 else None for campo in campos)
