"""Resultado observado y bitácora de decisiones. No atribuye causas."""

from decimal import Decimal

from apps.decision_scenarios import contracts as escenarios

NOTA = (
    "La diferencia entre lo esperado y lo observado es una coincidencia temporal: "
    "no demuestra que la decisión la haya causado."
)


def registrar_resultado(decision_id, *, valor_observado: Decimal, comentario: str) -> dict:
    return escenarios.registrar_seguimiento(decision_id, valor_observado=valor_observado, comentario=comentario)


def _diferencia(fila: dict) -> str | None:
    if fila["valor_esperado"] is None or fila["valor_observado"] is None:
        return None
    return str(Decimal(fila["valor_observado"]) - Decimal(fila["valor_esperado"]))


def bitacora() -> dict:
    return {
        "nota": NOTA,
        "decisiones": [{**fila, "diferencia": _diferencia(fila)} for fila in escenarios.expedientes()],
    }
