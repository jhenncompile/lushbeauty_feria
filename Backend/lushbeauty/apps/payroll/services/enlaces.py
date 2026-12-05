"""Enlace temporal al comprobante: firmado y con vencimiento. No autoriza por sí solo: además se exige sesión y
que la liquidación sea de quien pide (F13-T3)."""

from django.conf import settings
from django.core import signing

SAL = "payroll.comprobante"


def crear(liquidacion_id) -> str:
    return signing.dumps(str(liquidacion_id), salt=SAL)


def leer(token: str) -> str | None:
    """El id de la liquidación, o None si el enlace venció o fue alterado."""
    horas = settings.ENLACE_COMPROBANTE_HORAS
    if horas <= 0:
        return None
    try:
        return signing.loads(token, salt=SAL, max_age=horas * 3600)
    except signing.BadSignature:  # incluye SignatureExpired
        return None
