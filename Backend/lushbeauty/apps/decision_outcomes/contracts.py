"""Interfaz pública de `decision_outcomes`."""

from apps.decision_outcomes.services.seguimiento import bitacora, registrar_resultado

__all__ = ["registrar_resultado", "bitacora"]
