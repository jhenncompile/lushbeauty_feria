"""Emitir la recomendación y registrar la decisión humana."""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.catalog.contracts import obtener_servicio
from apps.criteria_evaluation.contracts import obtener_matriz
from apps.decision_scenarios import contracts as escenarios
from apps.recommendations.domain import recomendacion as dominio


def _rechazo(codigo, mensaje, estado=422):
    return escenarios.DecisionRechazada(codigo, mensaje, estado)


def emitir(decision_id) -> dict:
    with transaction.atomic():
        escenarios.bloquear_en_analisis(decision_id)
        decision = escenarios.comparar(decision_id)
        servicio = obtener_servicio(decision["servicio_id"])
        if servicio is None:
            raise _rechazo("servicio_inexistente", "El servicio ya no existe en el catálogo.")
        try:
            resultado = dominio.armar(
                decision, obtener_matriz(decision_id),
                {"nombre": servicio.nombre, "precio_lista": str(servicio.precio_lista)},
            )
        except dominio.RecomendacionIncompleta as error:
            raise _rechazo("recomendacion_incompleta", str(error)) from error
        escenarios.guardar_recomendacion(decision_id, resultado)
    return resultado


def obtener(decision_id) -> dict:
    guardada = escenarios.expediente(decision_id)["recomendacion"]
    if guardada is None:
        raise _rechazo("sin_recomendacion", "No hay una recomendación vigente.", 404)
    return guardada


def aprobar(decision_id, *, escenario_id, motivo: str, fecha_revision) -> dict:
    """La administradora puede elegir otra alternativa que la sugerida, pero no una excluida."""
    with transaction.atomic():
        escenarios.bloquear_en_analisis(decision_id)
        if escenarios.expediente(decision_id)["recomendacion"] is None:
            raise _rechazo("sin_recomendacion", "Emite una recomendación vigente antes de aprobar.")
        if fecha_revision < timezone.localdate():
            raise _rechazo("fecha_revision", "La fecha de revisión no puede estar en el pasado.")
        decision = escenarios.comparar(decision_id)
        elegido = next((e for e in decision["escenarios"] if e["id"] == str(escenario_id)), None)
        if elegido is None:
            raise _rechazo("escenario_inexistente", "El escenario no es de esta decisión.")
        if elegido["id"] in {e["id"] for e in obtener_matriz(decision_id)["excluidas"]}:
            raise _rechazo("escenario_excluido", "El escenario supera el descuento máximo del salón.")
        total = elegido["resultados"]["contribucion_total"]
        return escenarios.registrar_aprobacion(
            decision_id, escenario_id=escenario_id, motivo=motivo, fecha_revision=fecha_revision,
            valor_esperado=None if total is None else Decimal(total),
        )


def rechazar(decision_id, *, motivo: str) -> dict:
    return escenarios.registrar_rechazo(decision_id, motivo=motivo)
