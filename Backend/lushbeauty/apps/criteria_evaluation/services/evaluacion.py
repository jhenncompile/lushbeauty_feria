"""Evalúa los escenarios de una decisión. Lee y escribe solo por el contrato de `decision_scenarios`."""

from decimal import Decimal

from apps.criteria_evaluation.domain import matriz
from apps.decision_scenarios import contracts as escenarios
from apps.identity.contracts import descuento_maximo_del_salon

NOTA_DEMANDA = (
    "El volumen cambia la contribución total, no el puntaje de la matriz: el puntaje de contribución "
    "es un juicio de la administradora y no se recalcula con la demanda."
)
MAX_CANTIDADES = 1000


class EvaluacionRechazada(Exception):
    def __init__(self, codigo: str, mensaje: str, **detalle):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.detalle = codigo, mensaje, detalle


def _cargar(decision_id):
    decision = escenarios.comparar(decision_id)
    alternativas = [
        matriz.Alternativa(
            e["id"], e["nombre"],
            {c: Decimal(e[f"puntaje_{c}"]) for c in matriz.CRITERIOS},
            Decimal(e["tasa_descuento"]),
        )
        for e in decision["escenarios"]
    ]
    pesos = {c: Decimal(decision["pesos"][c]) for c in matriz.CRITERIOS}
    return decision, alternativas, pesos


def _porcentaje(fraccion: Decimal) -> str:
    return f"{(fraccion * 100).normalize():f} %"


def obtener_matriz(decision_id, *, peso_contribucion: Decimal | None = None) -> dict:
    decision, alternativas, pesos = _cargar(decision_id)
    maximo = descuento_maximo_del_salon()
    actual = matriz.evaluar(alternativas, pesos, maximo)
    por_nombre = {e["nombre"]: e for e in decision["escenarios"]}
    try:
        tramos = matriz.barrido(alternativas, pesos, "contribucion", maximo)
        punto = None
        if peso_contribucion is not None:
            movidos = matriz.redistribuir(pesos, "contribucion", peso_contribucion)
            otra = matriz.evaluar(alternativas, movidos, maximo)
            punto = {
                "peso_contribucion": str(peso_contribucion),
                "ranking": _ranking(otra),
                "preferidas": otra.preferidas,
                "explicacion": matriz.explicar_cambio(alternativas, actual.preferidas, otra.preferidas),
            }
        sensibilidad = {
            "criterio": "contribucion",
            "cambia_la_preferida": any(t.preferidas != actual.preferidas for t in tramos),
            "tramos": [
                {"desde": str(t.desde), "hasta": str(t.hasta), "preferidas": t.preferidas,
                 "explicacion": matriz.explicar_cambio(alternativas, actual.preferidas, t.preferidas)}
                for t in tramos
            ],
            "punto": punto,
        }
    except matriz.PesosInvalidos as error:
        sensibilidad = {"criterio": "contribucion", "no_disponible": str(error)}
    return {
        "decision_id": decision["id"],
        "naturaleza": decision["naturaleza"],
        "pesos": decision["pesos"],
        "ranking": _ranking(actual),
        "preferidas": actual.preferidas,
        "excluidas": [
            {"id": por_nombre[n]["id"], "nombre": n,
             "causa": f"El descuento supera el máximo del salón ({_porcentaje(maximo)})."}
            for n in actual.excluidas
        ],
        "datos_incompletos": [
            e["nombre"] for e in decision["escenarios"] if e["resultados"]["evidencia"] == "INSUFICIENTE"
        ],
        "sensibilidad_pesos": sensibilidad,
    }


def _ranking(evaluacion: matriz.Evaluacion) -> list[dict]:
    return [
        {"id": f.id, "nombre": f.nombre, "puntaje": str(f.puntaje), "posicion": f.posicion}
        for f in evaluacion.ranking
    ]


def cambiar_pesos(decision_id, pesos: dict[str, Decimal], *, normalizar: bool = False) -> dict:
    """DSS-CP03: si no suman 100 %, se bloquea salvo confirmación explícita de normalizar."""
    try:
        if normalizar:
            pesos = matriz.normalizar(pesos)
        matriz.validar_pesos(pesos)
    except matriz.PesosInvalidos as error:
        try:
            propuesta = {c: str(v) for c, v in matriz.normalizar(pesos).items()}
        except matriz.PesosInvalidos:
            raise EvaluacionRechazada("pesos_invalidos", str(error)) from error
        raise EvaluacionRechazada("pesos_no_suman", str(error), pesos_normalizados=propuesta) from error
    escenarios.fijar_pesos(decision_id, pesos)
    return obtener_matriz(decision_id)


def sensibilidad_demanda(decision_id, escenario_id, *, desde: int, hasta: int) -> dict:
    """Varía la cantidad de un escenario (los demás conservan la suya) y mira cuál aporta más."""
    if not 0 <= desde <= hasta or hasta - desde >= MAX_CANTIDADES:
        raise EvaluacionRechazada("rango_invalido", f"El rango admite hasta {MAX_CANTIDADES} cantidades.")
    decision, alternativas, _ = _cargar(decision_id)
    admitidas = {a.id for a in matriz.elegibles(alternativas, descuento_maximo_del_salon())}
    comparables = [
        e for e in decision["escenarios"] if e["id"] in admitidas and e["resultados"]["contribucion_unitaria"]
    ]
    variado = next((e for e in comparables if e["id"] == str(escenario_id)), None)
    if variado is None:
        raise EvaluacionRechazada(
            "escenario_no_comparable", "El escenario no existe, está excluido o no tiene costos completos."
        )
    tramos: list[dict] = []
    for cantidad in range(desde, hasta + 1):
        totales = {
            e["nombre"]: Decimal(e["resultados"]["contribucion_unitaria"])
            * (cantidad if e is variado else e["cantidad_supuesta"])
            for e in comparables
        }
        mayores = sorted(n for n, total in totales.items() if total == max(totales.values()))
        if tramos and tramos[-1]["mayor_contribucion"] == mayores:
            tramos[-1]["hasta"] = cantidad
        else:
            tramos.append({"desde": cantidad, "hasta": cantidad, "mayor_contribucion": mayores})
    return {
        "decision_id": decision["id"], "escenario": variado["nombre"], "desde": desde, "hasta": hasta,
        "tramos": tramos, "cambia": len(tramos) > 1,
        "sin_comparar": sorted(e["nombre"] for e in decision["escenarios"] if e not in comparables),
        "nota": NOTA_DEMANDA,
    }
