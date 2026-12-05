"""Reglas del conjunto de escenarios de una decisión. Puro."""

MIN_ESCENARIOS = 3
MAX_ESCENARIOS = 10


class DecisionRechazada(Exception):
    """Error de negocio. `estado` es el código HTTP sugerido."""

    def __init__(self, codigo: str, mensaje: str, estado: int = 422):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.estado = codigo, mensaje, estado


def validar_conjunto(nombres: list[str]) -> None:
    if not MIN_ESCENARIOS <= len(nombres) <= MAX_ESCENARIOS:
        raise DecisionRechazada(
            "cantidad_escenarios", f"Se comparan entre {MIN_ESCENARIOS} y {MAX_ESCENARIOS} escenarios."
        )
    if len({nombre.strip().casefold() for nombre in nombres}) != len(nombres):
        raise DecisionRechazada("nombre_repetido", "Cada escenario necesita un nombre distinto.")
