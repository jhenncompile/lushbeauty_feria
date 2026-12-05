"""Arma la recomendación a partir de resultados ya calculados. Puro y con texto fijo: no usa IA."""

ELEMENTOS = (
    "problema", "alternativas_y_criterios", "procedencia", "operaciones", "supuestos_y_limites",
    "alternativa_sugerida",
)

OPERACIONES = [
    "Contribución por servicio: U = R − c·B − M; contribución total: CT = U·Q.",
    "Se excluyen los escenarios cuyo descuento supera el máximo del salón.",
    "Puntaje = suma de peso × puntuación (1 a 5).",
    "Sensibilidad: se varía el peso de contribución y se reparte el resto en proporción.",
]

LIMITES = [
    "La contribución no es utilidad neta del negocio.",
    "Las cantidades son hipótesis, no un pronóstico de demanda.",
    "Los puntajes son un juicio de la administradora, no mediciones.",
    "No se considera la capacidad de atención.",
    "La matriz es exploratoria, no un análisis multicriterio exhaustivo.",
]


class RecomendacionIncompleta(ValueError):
    pass


def validar(recomendacion: dict) -> None:
    faltan = [elemento for elemento in ELEMENTOS if not recomendacion.get(elemento)]
    if faltan:
        raise RecomendacionIncompleta(f"Faltan elementos obligatorios: {', '.join(faltan)}.")


def armar(decision: dict, matriz: dict, servicio: dict) -> dict:
    """`decision` y `matriz` son las salidas de sus módulos; `servicio`, nombre y precio vigentes."""
    excluidas = {e["nombre"] for e in matriz["excluidas"]}
    faltantes = [
        {"escenario": e["nombre"], "dato": dato}
        for e in decision["escenarios"] if e["nombre"] not in excluidas
        for dato in e["resultados"]["faltantes"]
    ]
    elegibles = [e["nombre"] for e in decision["escenarios"] if e["nombre"] not in excluidas]
    suficiente = bool(elegibles) and not faltantes
    sugeridas = matriz["preferidas"] if suficiente else []

    if not elegibles:
        texto = "Evidencia insuficiente: ningún escenario cumple el descuento máximo."
    elif faltantes:
        texto = "Evidencia insuficiente: registra el costo de materiales de " + ", ".join(
            f["escenario"] for f in faltantes) + " antes de comparar."
    elif len(sugeridas) > 1:
        texto = f"Empate entre {' y '.join(sugeridas)}: la matriz no distingue una alternativa."
    else:
        texto = f"Con los pesos y supuestos indicados, se sugiere considerar {sugeridas[0]}."

    limites = list(LIMITES)
    if all(e["precio_lista"] != servicio["precio_lista"] for e in decision["escenarios"]):
        limites.append("Ningún escenario usa el precio de lista vigente del catálogo.")

    sensibilidad = matriz["sensibilidad_pesos"]
    recomendacion = {
        "estado_evidencia": "COMPLETA" if suficiente else "INSUFICIENTE",
        "faltantes": faltantes,
        "problema": {"titulo": decision["titulo"], "tipo": decision["tipo"], "servicio": servicio["nombre"]},
        "alternativas_y_criterios": {
            "escenarios": [
                {k: v for k, v in e.items() if k not in ("registro", "volumen_minimo")}
                for e in decision["escenarios"]
            ],
            "pesos": matriz["pesos"],
            "ranking": matriz["ranking"] if suficiente else [],
            "excluidas": matriz["excluidas"],
        },
        "procedencia": {
            "catalogo": {"naturaleza": "OBSERVADO", "servicio": servicio["nombre"],
                         "precio_lista_vigente": servicio["precio_lista"]},
            "escenarios": {"naturaleza": "SUPUESTO",
                           "detalle": "Parámetros, cantidades y puntajes ingresados para la simulación."},
        },
        "operaciones": OPERACIONES,
        "supuestos_y_limites": {
            "supuestos": decision["supuestos"], "limites": limites,
            "sensibilidad": sensibilidad if suficiente else {"no_disponible": "Evidencia insuficiente."},
        },
        "alternativa_sugerida": {
            "nombres": sugeridas, "texto": texto, "requiere_aprobacion": True,
            "aviso": "La decisión final es de la administradora. Aprobar no cambia precios ni comisiones.",
        },
    }
    validar(recomendacion)
    return recomendacion
