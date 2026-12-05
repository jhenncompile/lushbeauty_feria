"""Escritura de recomendación, decisión final y seguimiento sobre la tabla propia.

Las reglas de negocio las aplican `recommendations` y `decision_outcomes`; aquí se garantizan el
estado de partida y el bloqueo de la fila.
"""

from django.db import transaction
from django.utils import timezone

from apps.decision_scenarios.domain.reglas import DecisionRechazada
from apps.decision_scenarios.persistence.models import Decision, Escenario
from shared import tenancy


def _texto(valor):
    return None if valor is None else str(valor)


def _salida(d: Decision) -> dict:
    return {
        "id": str(d.id), "titulo": d.titulo, "tipo": d.tipo, "estado": d.estado,
        "recomendacion": d.recomendacion,
        "escenario_elegido_id": _texto(d.escenario_elegido_id),
        "escenario_elegido": d.escenario_elegido.nombre if d.escenario_elegido_id else None,
        "aprobada_por": _texto(d.aprobada_por),
        "aprobada_en": d.aprobada_en and d.aprobada_en.isoformat(),
        "motivo": d.motivo,
        "valor_esperado": _texto(d.valor_esperado),
        "fecha_revision": _texto(d.fecha_revision),
        "valor_observado": _texto(d.valor_observado),
        "comentario_revision": d.comentario_revision,
    }


def _buscar(consulta, decision_id) -> Decision:
    decision = consulta.filter(id=decision_id).first()
    if decision is None:
        raise DecisionRechazada("no_existe", "La decisión no existe.", 404)
    return decision


def expediente(decision_id) -> dict:
    return _salida(_buscar(Decision.objects.all(), decision_id))


def expedientes() -> list[dict]:
    """Decisiones ya tomadas del salón activo, la más reciente primero."""
    consulta = Decision.objects.exclude(estado="EN_ANALISIS").select_related("escenario_elegido")
    return [_salida(d) for d in consulta.order_by("-aprobada_en", "titulo", "id")]


def bloquear_en_analisis(decision_id) -> Decision:
    """Dentro de `transaction.atomic()`: impide cambios concurrentes hasta confirmar."""
    decision = _buscar(Decision.objects.select_for_update(), decision_id)
    if decision.estado != "EN_ANALISIS":
        raise DecisionRechazada("decision_tomada", "La decisión ya fue tomada.", 409)
    return decision


def guardar_recomendacion(decision_id, recomendacion: dict) -> None:
    with transaction.atomic():
        decision = bloquear_en_analisis(decision_id)
        decision.recomendacion = recomendacion
        decision.save(update_fields=["recomendacion"])


def registrar_aprobacion(decision_id, *, escenario_id, motivo: str, fecha_revision, valor_esperado) -> dict:
    with transaction.atomic():
        decision = bloquear_en_analisis(decision_id)
        escenario = Escenario.objects.filter(id=escenario_id, decision=decision).first()
        if escenario is None:
            raise DecisionRechazada("escenario_inexistente", "El escenario no es de esta decisión.")
        decision.estado = "APROBADA"
        decision.escenario_elegido = escenario
        decision.aprobada_por, decision.aprobada_en = tenancy.usuario_actual(), timezone.now()
        decision.motivo, decision.fecha_revision = motivo, fecha_revision
        decision.valor_esperado = valor_esperado
        decision.save()
    return expediente(decision_id)


def registrar_rechazo(decision_id, *, motivo: str) -> dict:
    with transaction.atomic():
        decision = bloquear_en_analisis(decision_id)
        decision.estado, decision.motivo = "RECHAZADA", motivo
        decision.save(update_fields=["estado", "motivo"])
    return expediente(decision_id)


def registrar_seguimiento(decision_id, *, valor_observado, comentario: str) -> dict:
    with transaction.atomic():
        decision = _buscar(Decision.objects.select_for_update(), decision_id)
        if decision.estado != "APROBADA":
            raise DecisionRechazada(
                "no_aprobada", "El resultado se registra una sola vez y sobre una decisión aprobada.", 409
            )
        decision.estado = "REVISADA"
        decision.valor_observado, decision.comentario_revision = valor_observado, comentario
        decision.save(update_fields=["estado", "valor_observado", "comentario_revision"])
    return expediente(decision_id)
