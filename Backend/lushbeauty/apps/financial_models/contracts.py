"""Interfaz pública de `financial_models`: cálculos puros, sin tablas ni escritura."""

from apps.financial_models.domain.contribucion import (
    PRECIO_COBRADO,
    PRECIO_LISTA,
    Contribucion,
    ParametrosInvalidos,
    ParametrosServicio,
    VolumenMinimo,
    calcular_contribucion,
    volumen_minimo_para_igualar,
)

__all__ = [
    "PRECIO_LISTA", "PRECIO_COBRADO", "ParametrosServicio", "Contribucion", "VolumenMinimo",
    "ParametrosInvalidos", "calcular_contribucion", "volumen_minimo_para_igualar",
]
