"""Lee los valores de una celda. Ante la duda devuelve None: no se adivina un importe ni una fecha."""

import re
from datetime import date, datetime
from decimal import Decimal

from apps.imports.domain.mapeo import normalizar_encabezado


METODOS = {
    "efectivo": "EFECTIVO", "contado": "EFECTIVO", "qr": "QR",
    "transferencia": "TRANSFERENCIA", "tarjeta": "TARJETA",
}


def leer_monto(texto: str) -> Decimal | None:
    limpio = re.sub(r"(?i)bs\.?|\s", "", texto or "")
    if "," in limpio:  # «1.200,50»: el punto separa miles
        if not re.fullmatch(r"(\d{1,3}(\.\d{3})+|\d+),\d{1,2}", limpio):
            return None
        limpio = limpio.replace(".", "").replace(",", ".")
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", limpio):
        return None
    return Decimal(limpio).quantize(Decimal("0.01"))


def leer_fecha(texto: str) -> date | None:
    """ISO o día/mes/año."""
    texto = (texto or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto[:10], formato).date()
        except ValueError:
            continue
    return None


def leer_metodo(texto: str) -> str | None:
    return METODOS.get(normalizar_encabezado(texto or ""))
