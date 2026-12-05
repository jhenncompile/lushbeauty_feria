"""Matriz ponderada y sensibilidad a los pesos (DSS-03, DSS-04). Puro: sin Django ni I/O.

El puntaje es la suma de `peso × puntuación` en la escala 1–5, redondeada a 2 decimales como la
vista `v_ranking_escenario`. Es una herramienta didáctica, no un MCDA exhaustivo.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from fractions import Fraction

CRITERIOS = ("contribucion", "liquidez", "riesgo", "facilidad")
_CENTESIMA = Decimal("0.01")
_DIEZMILESIMA = Decimal("0.0001")


class PesosInvalidos(ValueError):
    pass


@dataclass(frozen=True)
class Alternativa:
    id: str
    nombre: str
    puntajes: dict[str, Decimal]
    tasa_descuento: Decimal


@dataclass(frozen=True)
class Fila:
    id: str
    nombre: str
    puntaje: Decimal
    posicion: int


@dataclass(frozen=True)
class Evaluacion:
    ranking: list[Fila]
    excluidas: list[str]  # nombres
    preferidas: list[str]  # nombres; más de uno si hay empate


@dataclass(frozen=True)
class Tramo:
    desde: Decimal
    hasta: Decimal
    preferidas: list[str]


def _no_negativos(pesos) -> None:
    if set(pesos) != set(CRITERIOS) or any(peso < 0 for peso in pesos.values()):
        raise PesosInvalidos("Se necesita un peso no negativo por cada criterio.")


def validar_pesos(pesos: dict[str, Decimal]) -> None:
    _no_negativos(pesos)
    if sum(pesos.values()) != 1:
        raise PesosInvalidos("Los pesos deben sumar 100 %.")


def normalizar(pesos: dict[str, Decimal]) -> dict[str, Decimal]:
    """Reescala a 4 decimales que suman exactamente 1 (el residuo va a los restos mayores)."""
    _no_negativos(pesos)
    total = sum(pesos.values())
    if total == 0:
        raise PesosInvalidos("Al menos un peso debe ser mayor que cero.")
    exactos = {c: pesos[c] / total for c in CRITERIOS}
    salida = {c: valor.quantize(_DIEZMILESIMA, rounding=ROUND_DOWN) for c, valor in exactos.items()}
    sobrantes = int((1 - sum(salida.values())) / _DIEZMILESIMA)
    for c in sorted(CRITERIOS, key=lambda c: exactos[c] - salida[c], reverse=True)[:sobrantes]:
        salida[c] += _DIEZMILESIMA
    return salida


def redistribuir(pesos, criterio: str, nuevo: Decimal) -> dict[str, Fraction]:
    """Fija el peso de `criterio` y reparte el resto en proporción a los demás."""
    if not 0 <= nuevo <= 1:
        raise PesosInvalidos("El peso debe estar entre 0 y 1.")
    otros = {c: Fraction(pesos[c]) for c in CRITERIOS if c != criterio}
    base = sum(otros.values())
    if base == 0 and nuevo != 1:
        raise PesosInvalidos("Los demás criterios pesan cero: no hay proporción para repartir.")
    resto = 1 - Fraction(nuevo)
    return {criterio: Fraction(nuevo), **{c: (resto * p / base if base else Fraction(0)) for c, p in otros.items()}}


def _puntaje(alternativa: Alternativa, pesos) -> Decimal:
    exacto = sum(Fraction(pesos[c]) * Fraction(alternativa.puntajes[c]) for c in CRITERIOS)
    return (Decimal(exacto.numerator) / Decimal(exacto.denominator)).quantize(_CENTESIMA, rounding=ROUND_HALF_UP)


def elegibles(alternativas, descuento_maximo: Decimal) -> list[Alternativa]:
    return [a for a in alternativas if a.tasa_descuento <= descuento_maximo]


def evaluar(alternativas, pesos, descuento_maximo: Decimal) -> Evaluacion:
    """Excluye primero y puntúa después. Los empates comparten posición."""
    admitidas = elegibles(alternativas, descuento_maximo)
    puntuadas = sorted(((_puntaje(a, pesos), a) for a in admitidas), key=lambda p: (-p[0], p[1].nombre))
    ranking = [
        Fila(a.id, a.nombre, puntaje, 1 + sum(otro > puntaje for otro, _ in puntuadas)) for puntaje, a in puntuadas
    ]
    return Evaluacion(
        ranking,
        sorted(a.nombre for a in alternativas if a not in admitidas),
        [fila.nombre for fila in ranking if fila.posicion == 1],
    )


def barrido(alternativas, pesos, criterio: str, descuento_maximo: Decimal) -> list[Tramo]:
    """Preferidas para cada peso de `criterio` entre 0 y 100 %, de 1 en 1 punto, agrupadas."""
    tramos: list[Tramo] = []
    for punto in range(101):
        peso = Decimal(punto) * _CENTESIMA
        preferidas = evaluar(alternativas, redistribuir(pesos, criterio, peso), descuento_maximo).preferidas
        peso = peso.quantize(_CENTESIMA)
        if tramos and tramos[-1].preferidas == preferidas:
            tramos[-1] = Tramo(tramos[-1].desde, peso, preferidas)
        else:
            tramos.append(Tramo(peso, peso, preferidas))
    return tramos


_NOMBRES = {"contribucion": "contribución", "liquidez": "liquidez", "riesgo": "riesgo", "facilidad": "facilidad"}


def explicar_cambio(alternativas, antes: list[str], despues: list[str]) -> str:
    """Texto fijo a partir de las puntuaciones; no interviene ningún modelo de lenguaje."""
    if antes == despues:
        return f"La preferida no cambia: {' y '.join(antes) or 'no hay alternativas elegibles'}."
    por_nombre = {a.nombre: a for a in alternativas}
    entra = next((n for n in despues if n not in antes), None)
    sale = antes[0]
    if entra is None:  # se deshace un empate
        entra, sale = despues[0], next(n for n in antes if n not in despues)
    nueva, previa = por_nombre[entra], por_nombre[sale]

    def lista(signo):
        return ", ".join(
            f"{_NOMBRES[c]} ({nueva.puntajes[c].normalize():f} frente a {previa.puntajes[c].normalize():f})"
            for c in CRITERIOS if signo * (nueva.puntajes[c] - previa.puntajes[c]) > 0
        )

    partes = [f"La preferida pasa de {' y '.join(antes)} a {' y '.join(despues)}."]
    if lista(1):
        partes.append(f"{entra} puntúa más que {sale} en {lista(1)}.")
    if lista(-1):
        partes.append(f"{entra} puntúa menos en {lista(-1)}.")
    return " ".join(partes)
