"""Consulta de la bitácora del salón activo."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.audit.persistence.models import Auditoria

LIMITE_MAXIMO = 500


@dataclass(frozen=True)
class EntradaHistorial:
    id: UUID
    ocurrido_en: datetime
    usuario_id: UUID | None
    accion: str
    entidad: str
    entidad_id: UUID | None
    valor_anterior: dict | None
    valor_nuevo: dict | None
    direccion_ip: str | None


def historial(*, usuario_id=None, accion: str | None = None, limite: int = 100) -> list[EntradaHistorial]:
    """Entradas más recientes primero. El salón lo acota el manager y la RLS."""
    qs = Auditoria.objects.all()
    if usuario_id is not None:
        qs = qs.filter(usuario_id=usuario_id)
    if accion:
        qs = qs.filter(accion=accion)
    limite = max(1, min(limite, LIMITE_MAXIMO))
    return [
        EntradaHistorial(a.id, a.ocurrido_en, a.usuario_id, a.accion, a.entidad, a.entidad_id,
                         a.valor_anterior, a.valor_nuevo, a.direccion_ip)
        for a in qs.order_by("-ocurrido_en")[:limite]
    ]


@dataclass(frozen=True)
class Registro:
    """Quién creó y quién modificó por última vez una fila auditada."""

    creado_en: datetime | None = None
    creado_por: UUID | None = None
    modificado_en: datetime | None = None
    modificado_por: UUID | None = None


def registros_de(entidad: str, ids) -> dict[UUID, Registro]:
    """{entidad_id: Registro} del salón activo, a partir de la bitácora de `entidad` (nombre de tabla)."""
    filas = Auditoria.objects.filter(
        entidad=entidad, entidad_id__in=set(ids), accion__in=["CREAR", "MODIFICAR", "APROBAR"]
    ).order_by("ocurrido_en").values_list("entidad_id", "accion", "ocurrido_en", "usuario_id")
    datos: dict = {}
    for entidad_id, accion, cuando, quien in filas:
        propio = datos.setdefault(entidad_id, {})
        if accion == "CREAR":
            propio.update(creado_en=cuando, creado_por=quien)
        else:
            propio.update(modificado_en=cuando, modificado_por=quien)
    return {entidad_id: Registro(**propio) for entidad_id, propio in datos.items()}
