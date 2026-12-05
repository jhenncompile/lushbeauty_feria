"""Responde una pregunta con cifras de reportes, sin inventar y sin guardar la conversación."""

from django.utils import timezone

from apps.audit.contracts import registrar_evento
from apps.insight.domain.preguntas import VERSION, clasificar, periodo
from apps.insight.services.consultas import CONSULTAS

AYUDA = ("Puedo responder sobre: caja, cobrado por método de pago, composición de liquidaciones, "
         "comisiones y alertas pendientes.")


class SinPermiso(Exception):
    def __init__(self, permiso: str):
        super().__init__(permiso)
        self.permiso = permiso


def _respuesta(estado, texto, *, intencion=None, rango=None, cifras=(), fuente=None):
    return {
        "estado": estado, "intencion": intencion, "texto": texto, "cifras": list(cifras), "fuente": fuente,
        "periodo": None if rango is None else {"desde": rango[0].isoformat(), "hasta": rango[1].isoformat()},
        "version": VERSION,
    }


def responder(pregunta: str, *, permisos: frozenset[str], desde=None, hasta=None) -> dict:
    intencion = clasificar(pregunta)
    if intencion is None:
        return _respuesta("fuera_de_alcance", f"No puedo responder eso ni cambiar registros. {AYUDA}")
    consulta, permiso, fuente = CONSULTAS[intencion]
    if permiso and permiso not in permisos:
        raise SinPermiso(permiso)
    rango = periodo(pregunta, timezone.localdate()) or ((desde, hasta) if desde and hasta else None)
    if rango is None or rango[1] < rango[0] or (rango[1] - rango[0]).days > 366:
        return _respuesta("insuficiente", "Información insuficiente: indique un período válido, por ejemplo "
                          "«este mes» o «del 01/03/2026 al 15/03/2026».", intencion=intencion)
    # No se guarda el texto de la pregunta: podría traer nombres de personas.
    registrar_evento("CONSULTAR", "insight", valor_nuevo={
        "version": VERSION, "intencion": intencion, "desde": rango[0].isoformat(), "hasta": rango[1].isoformat(),
    })
    resultado = consulta(*rango)
    intervalo = f"entre el {rango[0]:%d/%m/%Y} y el {rango[1]:%d/%m/%Y}"
    if resultado is None:
        return _respuesta("insuficiente", f"Información insuficiente: no hay datos {intervalo}. Pruebe otro período.",
                          intencion=intencion, rango=rango, fuente=fuente)
    titulo, cifras = resultado
    return _respuesta("respondida", f"{titulo} {intervalo}.", intencion=intencion, rango=rango, cifras=cifras,
                      fuente=fuente)
