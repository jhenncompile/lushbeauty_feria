"""Casos de uso de escenarios What-If. Solo escribe `decision` y `escenario`."""

from django.db import transaction
from django.db.models import Count

from apps.audit.contracts import Registro, registros_de
from apps.catalog.contracts import obtener_servicio
from apps.decision_scenarios.domain.reglas import DecisionRechazada, validar_conjunto
from apps.decision_scenarios.persistence.models import PESOS, PUNTAJES, Decision, Escenario
from apps.financial_models.contracts import ParametrosServicio, calcular_contribucion, volumen_minimo_para_igualar
from shared import tenancy

PARAMETROS = [
    "precio_lista", "tasa_descuento", "tasa_comision", "base_comision", "costo_materiales", "cantidad_supuesta",
]
CAMPOS = ["nombre", *PARAMETROS, *PUNTAJES]


def _nuevo(decision, datos) -> Escenario:
    return Escenario(salon_id=decision.salon_id, decision=decision, **{c: datos[c] for c in CAMPOS},
                     justificaciones=datos.get("justificaciones", {}))


def crear_decision(*, servicio_id, tipo: str, titulo: str, supuestos: str, escenarios: list[dict]):
    if obtener_servicio(servicio_id) is None:
        raise DecisionRechazada("servicio_inexistente", "El servicio no existe.")
    validar_conjunto([e["nombre"] for e in escenarios])
    with transaction.atomic():
        decision = Decision.objects.create(
            salon_id=tenancy.salon_actual(), creada_por=tenancy.usuario_actual(),
            servicio_id=servicio_id, tipo=tipo, titulo=titulo, supuestos=supuestos,
        )
        for datos in escenarios:  # una por una: cada alta queda en la bitácora
            _nuevo(decision, datos).save(force_insert=True)
    return comparar(decision.id)  # vuelve a leer: cifras con la escala de la base


def _en_analisis(decision_id) -> Decision:
    """Bloquea la decisión hasta el fin de la transacción."""
    decision = Decision.objects.select_for_update().filter(id=decision_id).first()
    if decision is None:
        raise DecisionRechazada("no_existe", "La decisión no existe.", 404)
    if decision.estado != "EN_ANALISIS":
        raise DecisionRechazada(
            "decision_tomada", "La decisión ya fue tomada; sus escenarios no se modifican.", 409
        )
    return decision


def _anular_recomendacion(decision: Decision) -> None:
    """Si cambian escenarios o pesos, la recomendación emitida deja de valer (queda en la bitácora)."""
    if decision.recomendacion is not None:
        decision.recomendacion = None
        decision.save(update_fields=["recomendacion"])


def agregar_escenario(decision_id, datos: dict):
    with transaction.atomic():
        decision = _en_analisis(decision_id)
        nombres = list(decision.escenarios.values_list("nombre", flat=True))
        validar_conjunto([*nombres, datos["nombre"]])
        _nuevo(decision, datos).save(force_insert=True)
        _anular_recomendacion(decision)
    return comparar(decision_id)


def editar_escenario(decision_id, escenario_id, datos: dict):
    with transaction.atomic():
        decision = _en_analisis(decision_id)
        escenario = decision.escenarios.filter(id=escenario_id).first()
        if escenario is None:
            raise DecisionRechazada("no_existe", "El escenario no existe.", 404)
        otros = list(decision.escenarios.exclude(id=escenario.id).values_list("nombre", flat=True))
        validar_conjunto([*otros, datos["nombre"]])
        for campo in CAMPOS:
            setattr(escenario, campo, datos[campo])
        escenario.justificaciones = datos.get("justificaciones", {})
        escenario.save(update_fields=[*CAMPOS, "justificaciones"])
        _anular_recomendacion(decision)
    return comparar(decision_id)


def fijar_pesos(decision_id, pesos: dict):
    """`pesos` por criterio, ya validados por quien llama; la base exige que sumen 1."""
    with transaction.atomic():
        decision = _en_analisis(decision_id)
        for campo in PESOS:
            setattr(decision, campo, pesos[campo.removeprefix("peso_")])
        decision.save(update_fields=PESOS)
        _anular_recomendacion(decision)
    return comparar(decision_id)


def _parametros(e: Escenario) -> ParametrosServicio:
    return ParametrosServicio(
        e.precio_lista, e.tasa_descuento, e.tasa_comision, e.base_comision, e.costo_materiales, e.cantidad_supuesta
    )


def _texto(valor):
    return None if valor is None else str(valor)


def _resultados(e: Escenario) -> dict:
    r = calcular_contribucion(_parametros(e))
    return {
        "precio_cobrado": str(r.precio_cobrado), "comision": str(r.comision),
        "materiales": _texto(r.materiales),
        "contribucion_unitaria": _texto(r.contribucion_unitaria),
        "contribucion_total": _texto(r.contribucion_total),
        "evidencia": "COMPLETA" if r.datos_completos else "INSUFICIENTE",
        "faltantes": [] if r.datos_completos else ["costo_materiales"],
    }


def _volumen(referencia: Escenario, e: Escenario) -> dict:
    v = volumen_minimo_para_igualar(_parametros(referencia), _parametros(e))
    return {
        "contribucion_objetivo": _texto(v.contribucion_objetivo), "cantidad_minima": v.cantidad_minima,
        "datos_completos": v.datos_completos, "advertencia": v.advertencia,
    }


def _registro(r: Registro) -> dict:
    return {
        "creado_en": r.creado_en and r.creado_en.isoformat(), "creado_por": _texto(r.creado_por),
        "modificado_en": r.modificado_en and r.modificado_en.isoformat(),
        "modificado_por": _texto(r.modificado_por),
    }


def _cabecera(d: Decision) -> dict:
    return {
        "id": str(d.id), "servicio_id": str(d.servicio_id), "tipo": d.tipo, "titulo": d.titulo,
        "estado": d.estado, "supuestos": d.supuestos, "creada_por": str(d.creada_por),
        "pesos": {peso.removeprefix("peso_"): str(getattr(d, peso)) for peso in PESOS},
    }


def listar() -> list[dict]:
    consulta = Decision.objects.annotate(cantidad=Count("escenarios")).order_by("titulo", "id")
    return [{**_cabecera(d), "cantidad_escenarios": d.cantidad} for d in consulta]


def comparar(decision_id, *, referencia_id=None) -> dict:
    """Escenarios con resultados; con `referencia_id`, el volumen mínimo para igualarla."""
    decision = Decision.objects.filter(id=decision_id).first()
    if decision is None:
        raise DecisionRechazada("no_existe", "La decisión no existe.", 404)
    escenarios = list(Escenario.objects.filter(decision=decision).order_by("nombre"))
    referencia = None
    if referencia_id is not None:
        referencia = next((e for e in escenarios if e.id == referencia_id), None)
        if referencia is None:
            raise DecisionRechazada("referencia_inexistente", "La referencia no es de esta decisión.")
    trazas = registros_de("escenario", [e.id for e in escenarios])
    salida = []
    for e in escenarios:
        fila = {
            "id": str(e.id), "nombre": e.nombre,
            **{c: _texto(getattr(e, c)) for c in [*PARAMETROS, *PUNTAJES]},
            "cantidad_supuesta": e.cantidad_supuesta,
            "justificaciones": e.justificaciones,
            "resultados": _resultados(e),
            "registro": _registro(trazas.get(e.id, Registro())),
        }
        if referencia is not None:
            fila["volumen_minimo"] = _volumen(referencia, e)
        salida.append(fila)
    # Todo escenario es una hipótesis: sus cifras no son datos observados.
    return {**_cabecera(decision), "naturaleza": "SIMULACION", "escenarios": salida}
