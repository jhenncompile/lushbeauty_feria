"""Historial de muestra para ver el sistema «con vida»: semanas de ventas, caja, nómina, decisiones y alertas.

Todo es inventado (regla del repo: sin datos reales). Vive en un salón aparte, así no altera `seed_demo`.
Cada día se genera con una semilla propia: volver a correrlo no duplica y solo agrega los días nuevos.
Compone los contratos públicos de los módulos; no toca sus tablas.
"""

from __future__ import annotations

import random
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.utils import timezone

from apps.cashier import contracts as caja
from apps.catalog import contracts as catalogo
from apps.commissions import contracts as comisiones
from apps.decision_outcomes import contracts as seguimiento
from apps.decision_scenarios import contracts as escenarios
from apps.guard import contracts as guard
from apps.identity import contracts as identidad
from apps.payroll import contracts as nomina
from apps.recommendations import contracts as recomendaciones
from apps.sales import contracts as ventas
from shared import tenancy

SALON = "Lush Beauty (datos de muestra)"
SALON_ID = uuid.uuid5(uuid.NAMESPACE_URL, "lushbeauty:muestra")
CLAVE = "muestra-lush-2026"
ADMIN = "carla@muestra.test"
CUENTAS = (  # nombre, email, rol
    ("Carla Rojas", ADMIN, identidad.ADMINISTRADORA),
    ("Daniela Suárez", "daniela@muestra.test", identidad.ESPECIALISTA),
    ("Mariela Vargas", "mariela@muestra.test", identidad.ESPECIALISTA),
)
ESPECIALISTAS = (("Daniela Suárez", "600.00", "daniela@muestra.test"),
                 ("Mariela Vargas", "500.00", "mariela@muestra.test"))
SERVICIOS = (  # categoría, nombre, precio, costo de materiales, frecuencia relativa
    ("Cabello", "Corte de dama", "70", "4", 16),
    ("Cabello", "Corte y cepillado", "100", "8", 10),
    ("Cabello", "Brushing", "60", "6", 9),
    ("Cabello", "Tinte completo", "280", "95", 5),
    ("Cabello", "Retoque de raíz", "180", "55", 6),
    ("Cabello", "Mechas balayage", "450", "140", 2),
    ("Cabello", "Tratamiento de keratina", "350", "120", 2),
    ("Cabello", "Peinado de fiesta", "150", "12", 3),
    ("Uñas", "Manicura tradicional", "50", "7", 12),
    ("Uñas", "Manicura semipermanente", "90", "22", 15),
    ("Uñas", "Uñas acrílicas", "200", "60", 4),
    ("Uñas", "Pedicura spa", "100", "16", 9),
    ("Rostro", "Limpieza facial", "180", "42", 4),
    ("Rostro", "Diseño de cejas con henna", "60", "9", 8),
    ("Rostro", "Lifting de pestañas", "150", "30", 4),
    ("Rostro", "Maquillaje social", "200", "35", 3),
)
NOMBRES = ("Andrea", "Valeria", "Camila", "Fabiola", "Roxana", "Paola", "Lorena", "Gabriela", "Natalia", "Silvia",
           "Jimena", "Carolina", "Mónica", "Vanessa", "Claudia", "Ximena", "Noelia", "Tatiana", "Yesenia", "Mirian")
APELLIDOS = ("Justiniano", "Mendoza", "Cuéllar", "Ribera", "Paz", "Soliz", "Montaño", "Aguilera", "Roca", "Salvatierra")
METODOS = ("EFECTIVO", "QR", "TRANSFERENCIA", "TARJETA")
PESOS_METODO = (45, 40, 7, 8)
CERO = Decimal("0")


def sembrar_muestra(dias: int = 98, ahora: datetime | None = None) -> dict[str, int]:
    """Carga `dias` de historial hasta `ahora`. Devuelve cuántos registros nuevos creó."""
    ahora = timezone.localtime(ahora)
    desde = ahora.date() - timedelta(days=dias - 1)
    nuevos = dict.fromkeys(("ventas", "anuladas", "cierres", "liquidaciones", "decisiones", "alertas"), 0)
    admin_id = _cuentas()
    with tenancy.en_salon(SALON_ID, admin_id):
        admin = identidad.obtener_usuario(admin_id)
        _catalogo(desde)
        _ventas(desde, ahora, admin, nuevos)
        _cierres(desde, ahora.date(), admin, nuevos)
        _liquidaciones(desde, ahora.date(), admin, nuevos)
        _decisiones(nuevos)
        nuevos["alertas"] = guard.analizar(desde, ahora.date())["nuevas"]
    return nuevos


def _cuentas() -> uuid.UUID:
    with tenancy.en_salon(SALON_ID):
        existe = identidad.salon_existe(SALON_ID)
    if not existe:
        identidad.crear_salon(SALON, salon_id=SALON_ID)
    ids = {}
    for nombre, email, rol in CUENTAS:
        with tenancy.en_salon(SALON_ID):
            uid = identidad.usuario_id_por_email(email)
        ids[email] = uid or identidad.crear_usuario(SALON_ID, nombre=nombre, email=email, password=CLAVE, roles=[rol])
    return ids[ADMIN]


def _catalogo(desde: date) -> None:
    ya = {s.nombre for s in catalogo.listar_servicios()}
    for categoria, nombre, precio, costo, _ in SERVICIOS:
        if nombre not in ya:
            catalogo.crear_servicio(categoria=categoria, nombre=nombre, precio_lista=Decimal(precio),
                                    costo_materiales=Decimal(costo))
    ya = {e.nombre for e in catalogo.listar_especialistas()}
    for nombre, sueldo, email in ESPECIALISTAS:
        if nombre not in ya:
            catalogo.crear_especialista(nombre=nombre, sueldo_fijo=Decimal(sueldo),
                                        usuario_id=identidad.usuario_id_por_email(email))
    ya = {c.nombre for c in catalogo.listar_clientes()}
    for i, nombre in enumerate(f"{n} {APELLIDOS[(i * 3) % len(APELLIDOS)]}" for i, n in enumerate(NOMBRES * 2)):
        if i >= len(NOMBRES):  # segunda vuelta: otro apellido
            nombre = f"{NOMBRES[i % len(NOMBRES)]} {APELLIDOS[(i * 3 + 1) % len(APELLIDOS)]}"
        if nombre not in ya:
            catalogo.crear_cliente(nombre=nombre, telefono=f"600{i:05d}")  # prefijo que no es de celular
    if not comisiones.listar():
        comisiones.crear_version(porcentaje="0.35", base=comisiones.PRECIO_COBRADO, desde=desde,
                                 motivo="Política general (valor de muestra)")


def _ventas(desde: date, ahora: datetime, admin, nuevos: dict) -> None:
    servicios = {s.nombre: s for s in catalogo.listar_servicios()}
    menu = [servicios[n] for _, n, _, _, _ in SERVICIOS]
    frecuencia = [f for *_, f in SERVICIOS]
    especialistas = catalogo.listar_especialistas()
    clientes = catalogo.listar_clientes()
    zona = timezone.get_current_timezone()
    dia = desde
    while dia <= ahora.date():
        if dia.weekday() == 6:  # domingo cerrado
            dia += timedelta(days=1)
            continue
        azar = random.Random(dia.toordinal())
        # Viernes y sábado hay más movimiento.
        cantidad = azar.randint(9, 15) if dia.weekday() >= 4 else azar.randint(4, 9)
        for i in range(cantidad):
            momento = datetime.combine(dia, time(azar.randint(9, 19), azar.choice((0, 15, 30, 45))), zona)
            elegidos = azar.choices(menu, frecuencia, k=azar.choices((1, 2, 3), (70, 24, 6))[0])
            especialista = azar.choices(especialistas, (55, 45))[0]
            lineas, total = [], CERO
            for servicio in elegidos:
                descuento, motivo = CERO, None
                if azar.random() < 0.08:
                    descuento = (servicio.precio_lista * Decimal(azar.choice(("0.05", "0.10", "0.15")))).quantize(
                        Decimal("1"))
                    motivo = azar.choice(("Clienta frecuente", "Promoción de la semana", "Cumpleaños"))
                propina = Decimal(azar.choice(("5", "10", "20"))) if azar.random() < 0.18 else CERO
                lineas.append(ventas.LineaEntrada(
                    servicio_id=servicio.id, especialista_id=especialista.id, descuento=descuento,
                    motivo_descuento=motivo, propina=propina,
                    metodo_propina=azar.choice(("EFECTIVO", "QR")) if propina else None))
                total += servicio.precio_lista - descuento
            metodo = azar.choices(METODOS, PESOS_METODO)[0]
            if total >= 200 and azar.random() < 0.25:  # pago mixto
                mitad = (total / 2).quantize(Decimal("1"))
                pagos = [ventas.PagoEntrada("QR", mitad), ventas.PagoEntrada("EFECTIVO", total - mitad)]
            else:
                pagos = [ventas.PagoEntrada(metodo, total)]
            cliente = azar.choice(clientes).id if azar.random() < 0.7 else None
            origen = "PWA_OFFLINE" if azar.random() < 0.06 else "WEB"
            anular = azar.random() < 0.012
            # Todo el azar del día se consume antes de saltar: así una corrida posterior genera lo mismo.
            if momento > ahora:
                continue
            venta, creada = ventas.registrar_venta(
                uuid_cliente=uuid.uuid5(SALON_ID, f"{dia.isoformat()}:{i}"), cliente_id=cliente,
                fecha_servicio=momento, lineas=lineas, pagos=pagos, usuario=admin, origen=origen)
            nuevos["ventas"] += creada
            if creada and anular:
                ventas.anular_venta(venta.id, "Se registró dos veces por error")
                nuevos["anuladas"] += 1
        dia += timedelta(days=1)


def _cierres(desde: date, hoy: date, admin, nuevos: dict) -> None:
    """Cierra y aprueba todos los días anteriores. Hoy queda abierto para cerrarlo en vivo."""
    cerrados = {c.fecha for c in caja.listar(desde, hoy)}
    cobrado: dict[date, dict[str, Decimal]] = {}
    for dia, metodo, monto in ventas.cobros_confirmados(desde, hoy - timedelta(days=1)):
        totales = cobrado.setdefault(dia, {})
        totales[metodo] = totales.get(metodo, CERO) + monto
    for dia, totales in sorted(cobrado.items()):
        if dia in cerrados:
            continue
        azar = random.Random(-dia.toordinal())
        declaraciones = []
        for metodo, esperado in totales.items():
            diferencia, motivo = CERO, None
            if metodo == "EFECTIVO" and azar.random() < 0.08 and esperado > 20:
                diferencia, motivo = Decimal(azar.choice(("-10", "-5", "5"))), "Error al dar el cambio"
            declaraciones.append(caja.Declaracion(metodo, esperado + diferencia, motivo))
        for fila in caja.registrar_cierre(dia, declaraciones, usuario_id=admin.id):
            caja.aprobar_cierre(fila.id, usuario=admin)
            nuevos["cierres"] += 1


def _liquidaciones(desde: date, hoy: date, admin, nuevos: dict) -> None:
    """Semanas viejas pagadas, la última completa aprobada sin pagar y la actual en borrador."""
    actual, _ = nomina.periodo_de(hoy, identidad.dia_corte_del_salon())
    primera, _ = nomina.periodo_de(desde, identidad.dia_corte_del_salon())
    existentes = {(l.especialista_id, l.periodo_inicio): l.estado for l in nomina.listar()}
    inicio = primera
    while inicio <= actual:
        for especialista in catalogo.listar_especialistas():
            estado = existentes.get((especialista.id, inicio))
            if estado not in (None, "BORRADOR"):
                continue
            azar = random.Random(f"{especialista.nombre}:{inicio}")
            if estado is None and azar.random() < 0.2 and inicio + timedelta(days=2) <= hoy:
                nomina.registrar_deduccion(
                    especialista_id=especialista.id, tipo="ADELANTO", monto=-Decimal(azar.choice((50, 100, 150))),
                    motivo="Adelanto de sueldo", fecha=inicio + timedelta(days=2), usuario_id=admin.id)
            detalle = nomina.generar_borrador(especialista_id=especialista.id, fecha=inicio)
            nuevos["liquidaciones"] += estado is None
            if inicio < actual:
                nomina.aprobar(detalle.liquidacion.id, usuario=admin)
                if inicio < actual - timedelta(days=7):
                    nomina.marcar_pagada(detalle.liquidacion.id)
        inicio += timedelta(days=7)


def _decisiones(nuevos: dict) -> None:
    casos = (  # título, servicio, cantidad base, revisada
        ("¿Conviene una promoción en manicura semipermanente?", "Manicura semipermanente", 100, False),
        ("Descuento de temporada en pedicura spa", "Pedicura spa", 60, True),
        ("Promoción de keratina para fin de año", "Tratamiento de keratina", 12, False),
    )
    ya = {d["titulo"] for d in escenarios.listar()}
    servicios = {s.nombre: s for s in catalogo.listar_servicios()}
    for titulo, nombre, base, revisada in casos:
        if titulo in ya:
            continue
        servicio = servicios[nombre]
        decision = escenarios.crear_decision(
            servicio_id=servicio.id, tipo="DESCUENTO", titulo=titulo,
            supuestos="Datos de muestra: cantidades y puntajes son supuestos.",
            escenarios=[
                {"nombre": etiqueta, "precio_lista": servicio.precio_lista, "tasa_descuento": Decimal(tasa),
                 "tasa_comision": Decimal("0.35"), "base_comision": comisiones.PRECIO_COBRADO,
                 "costo_materiales": servicio.costo_materiales, "cantidad_supuesta": int(base * factor),
                 "puntaje_contribucion": p[0], "puntaje_liquidez": p[1], "puntaje_riesgo": p[2],
                 "puntaje_facilidad": p[3]}
                for etiqueta, tasa, factor, p in (
                    ("A. Mantener precio", "0", 1, (4, 3, 5, 5)),
                    ("B. Descuento 5 %", "0.05", 1.15, (4, 4, 4, 4)),
                    ("C. Descuento 10 %", "0.10", 1.35, (3, 5, 2, 3)))
            ])
        nuevos["decisiones"] += 1
        if revisada:
            recomendaciones.emitir(decision["id"])
            aprobada = recomendaciones.aprobar(
                decision["id"], escenario_id=decision["escenarios"][1]["id"],
                motivo="Atrae clientas con poco riesgo.", fecha_revision=timezone.localdate())
            seguimiento.registrar_resultado(
                decision["id"], valor_observado=Decimal(aprobada["valor_esperado"]) * Decimal("0.93"),
                comentario="Un poco por debajo de lo esperado. Se mantiene un mes más.")
