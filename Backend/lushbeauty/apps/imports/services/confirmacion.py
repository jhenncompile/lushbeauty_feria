"""Revisión humana de filas y confirmación como ventas, en una transacción (F06-T5/T6)."""

from datetime import datetime, time
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.audit.contracts import registrar_evento
from apps.catalog import contracts as catalogo
from apps.imports.domain.combo import validar_division
from apps.imports.domain.conversion import leer_fecha, leer_metodo, leer_monto
from apps.imports.domain.mapeo import normalizar_encabezado
from apps.imports.persistence.models import FilaImportacion, Importacion
from apps.imports.services.revision import obtener_revision
from apps.sales import contracts as ventas


MOTIVO_DESCUENTO = "Descuento registrado en la planilla importada"
MOTIVO_COMBO = "Combo importado"


class RevisionRechazada(Exception):
    def __init__(self, codigo: str, mensaje: str, estado: int = 400):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.estado = codigo, mensaje, estado


class FilaNoConvertible(Exception):
    pass


def _importacion_bloqueada(importacion_id):
    importacion = Importacion.objects.select_for_update().filter(id=importacion_id).first()
    if importacion is None:
        raise RevisionRechazada("no_existe", "La importación no existe.", 404)
    return importacion


@transaction.atomic
def revisar_filas(importacion_id, fila_ids, *, estado, servicio_id=None, motivo=None):
    """Acepta (con servicio), rechaza (con motivo) o devuelve a pendiente las filas indicadas."""
    importacion = _importacion_bloqueada(importacion_id)
    filas = FilaImportacion.objects.filter(importacion=importacion, id__in=set(fila_ids))
    if filas.count() != len(set(fila_ids)):
        raise RevisionRechazada("fila_ajena", "Alguna fila no pertenece a esta importación.", 404)
    if filas.filter(venta_id__isnull=False).exists():
        raise RevisionRechazada("fila_importada", "Una fila ya importada como venta no se puede cambiar.", 409)
    cambios = {"estado": estado, "servicio_id": None, "observacion": None, "division": None}
    if estado == "ACEPTADA":
        servicio = catalogo.obtener_servicio(servicio_id) if servicio_id else None
        if servicio is None or not servicio.activo:
            raise RevisionRechazada("servicio", "Elija un servicio activo del catálogo para aceptar.")
        cambios["servicio_id"] = servicio.id
    elif estado == "RECHAZADA":
        if not (motivo or "").strip():
            raise RevisionRechazada("motivo", "Escriba el motivo del rechazo.")
        cambios["observacion"] = motivo.strip()[:250]
    filas.update(**cambios)
    return obtener_revision(importacion.id)


def _partes_validas(partes, total):
    """[(ServicioDTO, monto)] de una división que cumple la regla, o ValueError."""
    resueltas = []
    for parte in partes:
        servicio = catalogo.obtener_servicio(parte["servicio_id"])
        if servicio is None or not servicio.activo:
            raise ValueError("Cada parte necesita un servicio activo del catálogo.")
        resueltas.append((servicio, Decimal(parte["monto"])))
    validar_division([(monto, servicio.precio_lista) for servicio, monto in resueltas], total)
    return resueltas


@transaction.atomic
def dividir_fila(importacion_id, fila_id, partes):
    """Acepta una fila como combo: varios servicios cuya suma es lo cobrado en la fila."""
    importacion = _importacion_bloqueada(importacion_id)
    fila = importacion.filas.filter(id=fila_id).first()
    if fila is None:
        raise RevisionRechazada("fila_ajena", "La fila no pertenece a esta importación.", 404)
    if fila.venta_id:
        raise RevisionRechazada("fila_importada", "Una fila ya importada como venta no se puede cambiar.", 409)
    total = leer_monto(fila.datos_originales.get(importacion.mapeo.get(fila.hoja, {}).get("monto", ""), ""))
    if total is None:
        raise RevisionRechazada("monto", "La fila no tiene un monto que se entienda: no se puede dividir.")
    try:
        resueltas = _partes_validas(partes, total)
    except ValueError as error:
        raise RevisionRechazada("division", str(error)) from error
    fila.estado, fila.observacion, fila.servicio_id = "ACEPTADA", None, resueltas[0][0].id
    fila.division = [{"servicio_id": str(s.id), "monto": f"{monto:.2f}"} for s, monto in resueltas]
    fila.save(update_fields=["estado", "observacion", "servicio_id", "division"])
    return obtener_revision(importacion.id)


def _venta_de(fila, columnas, *, metodo_elegido, especialistas, sin_nombre, con_precio_de_planilla):
    """Traduce una fila a los datos de una venta, o explica por qué no se puede."""
    celda = lambda campo: fila.datos_originales.get(columnas.get(campo, ""), "").strip()
    servicio = catalogo.obtener_servicio(fila.servicio_id)
    nombre = celda("especialista")
    especialista = especialistas.get(normalizar_encabezado(nombre)) if nombre else sin_nombre
    if not nombre and especialista is None:
        raise FilaNoConvertible("La fila no indica especialista: elíjala al confirmar.")
    if especialista is None:
        raise FilaNoConvertible(f"No se reconoce la especialista «{nombre}»: asígnela al confirmar.")
    fecha = leer_fecha(celda("fecha"))
    if fecha is None or fecha > timezone.localdate():
        raise FilaNoConvertible("La fecha falta, es futura o no se entiende (día/mes/año).")
    monto = leer_monto(celda("monto"))
    descuento = leer_monto(celda("descuento")) if celda("descuento") else Decimal("0.00")
    propina = leer_monto(celda("propina")) if celda("propina") else Decimal("0.00")
    if monto is None or descuento is None or propina is None:
        raise FilaNoConvertible("Un importe falta o no se entiende.")
    escrito = celda("metodo_pago")
    metodo = leer_metodo(escrito) if escrito else metodo_elegido
    if metodo is None:
        raise FilaNoConvertible("Falta el método de pago o no se reconoce: elíjalo al confirmar.")
    historico = None
    if fila.division:  # en un combo la columna de descuento ya está contenida en lo cobrado
        try:
            partes = _partes_validas(fila.division, monto)
        except ValueError as error:
            raise FilaNoConvertible(str(error)) from error
        detalle = [(s.id, s.precio_lista - cobrado, MOTIVO_COMBO) for s, cobrado in partes]
    else:
        if monto != servicio.precio_lista - descuento:
            if not con_precio_de_planilla:
                raise FilaNoConvertible(
                    f"El monto no coincide con el precio del catálogo ({servicio.precio_lista}) menos el descuento."
                )
            historico = monto + descuento
        detalle = [(servicio.id, descuento, MOTIVO_DESCUENTO)]
    lineas = [
        ventas.LineaEntrada(
            servicio_id=servicio_id, especialista_id=especialista, descuento=rebaja,
            motivo_descuento=motivo if rebaja else None, precio_historico=historico,
            propina=propina if indice == 0 else Decimal("0.00"),  # la propina de la fila va una sola vez
            metodo_propina=metodo if propina and indice == 0 else None,
        )
        for indice, (servicio_id, rebaja, motivo) in enumerate(detalle)
    ]
    momento = timezone.make_aware(datetime.combine(fecha, time(12)))
    return lineas, ventas.PagoEntrada(metodo, monto), momento, None if escrito else metodo, not nombre, historico


@transaction.atomic
def confirmar(importacion_id, *, usuario, metodo_pago=None, especialistas=None, especialista_sin_nombre=None,
              precio_de_planilla=()):
    """Convierte en ventas las filas aceptadas. Las que no se pueden convertir vuelven a pendiente
    con su causa. Un error inesperado deshace todo."""
    importacion = _importacion_bloqueada(importacion_id)
    if importacion.estado != "EN_REVISION":
        raise RevisionRechazada("ya_confirmada", "Esta importación ya fue confirmada.", 409)
    conocidas = {normalizar_encabezado(e.nombre): e.id for e in catalogo.listar_especialistas() if e.activo}
    for texto, especialista_id in (especialistas or {}).items():
        if not catalogo.especialista_activa_existe(especialista_id):
            raise RevisionRechazada("especialista", "La especialista asignada no existe o está inactiva.")
        conocidas[normalizar_encabezado(texto)] = especialista_id

    nombre_elegida = None
    if especialista_sin_nombre:
        elegida = catalogo.obtener_especialista(especialista_sin_nombre)
        if elegida is None or not elegida.activo:
            raise RevisionRechazada("especialista", "La especialista elegida no existe o está inactiva.")
        nombre_elegida = elegida.nombre

    creadas, con_metodo_elegido, con_especialista_elegida, con_precio_anterior = 0, [], [], []
    marcadas = set(precio_de_planilla)
    pendientes = importacion.filas.filter(estado="ACEPTADA", venta_id__isnull=True).order_by("hoja", "numero_fila")
    for fila in pendientes:
        try:
            lineas, pago, momento, elegido, sin_nombre, historico = _venta_de(
                fila, importacion.mapeo.get(fila.hoja, {}), metodo_elegido=metodo_pago, especialistas=conocidas,
                sin_nombre=especialista_sin_nombre, con_precio_de_planilla=fila.id in marcadas,
            )
            venta, _ = ventas.registrar_venta(
                uuid_cliente=fila.id, cliente_id=None, fecha_servicio=momento, lineas=lineas, pagos=[pago],
                usuario=usuario, origen="IMPORTACION",
            )
        except (FilaNoConvertible, ventas.VentaRechazada) as error:
            # La división se conserva para no volver a escribirla.
            fila.estado, fila.servicio_id, fila.observacion = "PENDIENTE", None, str(error)[:250]
        else:
            fila.venta_id, creadas = venta.id, creadas + 1
            notas = []
            if historico is not None:
                notas.append(f"Importada con el precio de la planilla ({historico:.2f}).")
                con_precio_anterior.append({"fila": fila.numero_fila, "precio": str(historico)})
            if sin_nombre:
                notas.append(f"Especialista elegida al confirmar: {nombre_elegida}.")
                con_especialista_elegida.append(fila.numero_fila)
            if elegido:
                notas.append(f"Método de pago elegido al confirmar: {elegido}.")
                con_metodo_elegido.append(fila.numero_fila)
            if notas:
                fila.observacion = " ".join(notas)[:250]
        fila.save(update_fields=["estado", "servicio_id", "venta_id", "observacion"])

    if not importacion.filas.filter(estado="PENDIENTE").exists():
        importacion.estado = "CONFIRMADA"
        importacion.save(update_fields=["estado"])
    registrar_evento("APROBAR", "importacion", entidad_id=importacion.id, valor_nuevo={
        "ventas_creadas": creadas, "metodo_elegido": metodo_pago, "filas_con_metodo_elegido": con_metodo_elegido,
        "especialista_elegida": str(especialista_sin_nombre) if especialista_sin_nombre else None,
        "filas_con_especialista_elegida": con_especialista_elegida,
        "filas_con_precio_de_planilla": con_precio_anterior,
    })
    return {**obtener_revision(importacion.id), "ventas_creadas": creadas}
