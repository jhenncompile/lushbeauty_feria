from ea import Svg, FILL, tw


def casos_de_uso() -> Svg:
    s = Svg(1030, 790)
    s.frame("uc", "Casos de uso — Lush Beauty Smart")
    # límite del sistema
    s.rect(215, 44, 665, 700, fill="#FFFFFF")
    s.text(225, 62, "Lush Beauty Smart", 11, bold=True)

    # actores
    s.actor(100, 70, "Lector")          # centro y ≈ 96
    s.actor(100, 240, "Especialista")   # brazos y = 262
    s.actor(960, 340, "Administradora")

    RX, RY = 105, 19
    izq = {}

    def uc_izq(cx, cy, lineas, rx=95, ry=24):
        s.elipse(cx, cy, rx, ry, lineas)
        return (cx, cy, rx, ry)

    panel = uc_izq(330, 100, ["Ver panel financiero"])
    mi_liq = uc_izq(330, 200, ["Consultar mi liquidación", "y su comprobante"])
    venta = uc_izq(330, 356, ["Registrar venta", "(idempotente)"])
    pagos = uc_izq(285, 470, ["Registrar pagos", "por método"], rx=80)
    comis = uc_izq(430, 560, ["Calcular comisión", "por snapshot"], rx=85)

    # columna de la administradora
    derecha = [
        "Gestionar usuarios y roles", "Gestionar catálogo y comisiones", "Importar planilla histórica",
        "Consultar auditoría", "Revisar alertas de Guard", "Anular venta con ajuste", "Aprobar descuento",
        "Simular escenario What-If", "Evaluar alternativas (matriz)", "Aprobar decisión",
        "Cerrar caja del día", "Registrar deducción", "Generar borrador de liquidación", "Aprobar liquidación",
    ]
    CX = 760
    ys = []
    for i, t in enumerate(derecha):
        cy = 90 + 46 * i
        ys.append(cy)
        palabras = t.split(" ")
        if len(t) > 24:
            m = len(palabras) // 2 + (1 if len(palabras) % 2 else 0)
            lineas = [" ".join(palabras[:m]), " ".join(palabras[m:])]
        else:
            lineas = [t]
        s.elipse(CX, cy, RX, RY if len(lineas) == 1 else 20, lineas)
        s.line([(CX + RX, cy), (895, cy)])  # asociación (ramal del bus)
    s.line([(895, ys[0]), (895, ys[-1])])
    s.line([(895, 366), (947, 366)])
    # asociaciones de actores izquierdos
    s.line([(114, 96), (330 - 95, 100)])
    s.line([(114, 262), (330 - 90, 206)])
    s.line([(114, 262), (330 - 92, 346)])
    # include / extend
    s.line([(318, 380), (296, 446)], dash="5,3", end="open")
    s.text(279, 418, "«include»", 9, "end")
    s.line([(352, 380), (418, 536)], dash="5,3", end="open")
    s.text(402, 450, "«include»", 9)
    s.line([(CX - RX, 366), (330 + 92, 362)], dash="5,3", end="open")
    s.text(575, 349, "«extend»", 9, "middle")
    # generalizaciones: la administradora hereda los casos de uso de Especialista y Lector
    s.line([(945, 414), (945, 748), (52, 748), (52, 262), (87, 262)], end="tri")
    s.line([(975, 414), (975, 762), (30, 762), (30, 96), (86, 96)], end="tri")
    s.nota(240, 640, 215, ["La administradora hereda todos los", "casos de uso de Especialista y", "Lector (permisos ⊇ ambos roles)."])
    return s


def clases() -> Svg:
    s = Svg(1150, 1010)
    s.frame("class", "Dominio de ventas, comisiones, nómina y caja")
    XC = 830  # columna de commissions / cashier

    # --- paquete sales ---
    s.paquete(24, 44, 690, 500, "«module» sales")
    vx, vy, vw, vh = s.clase(44, 84, 250, "Venta", [
        "+ id : UUID", "+ cliente_id : UUID [0..1]", "+ registrado_por : UUID", "+ uuid_cliente : UUID {unique}",
        "+ fecha_servicio : DateTime", "+ registrada_en : DateTime", "+ estado : EstadoVenta",
        "+ origen : Origen", "+ motivo_anulacion : String [0..1]"],
        ["+ anular(motivo : String) : Venta"])
    lx, ly, lw, lh = s.clase(364, 84, 330, "LineaVenta", [
        "+ id : UUID", "+ servicio_id : UUID", "+ especialista_id : UUID", "+ liquidacion_id : UUID [0..1]",
        "+ cantidad : Integer = 1", "+ precio_lista : Decimal", "+ descuento : Decimal = 0",
        "+ motivo_descuento : String [0..1]", "+ importe_cobrado : Decimal", "+ costo_materiales : Decimal [0..1]",
        "+ propina : Decimal = 0", "+ metodo_propina : Metodo [0..1]", "+ regla_comision_id : UUID [0..1]",
        "+ base_comision : Base [0..1]", "+ tasa_comision : Decimal [0..1]", "+ comision : Decimal [0..1]"])
    s.clase(44, 330, 250, "Pago", ["+ id : UUID", "+ metodo : Metodo", "+ monto : Decimal", "+ pagado_en : DateTime"])
    s.clase(44, 440, 170, "EstadoVenta", ["PENDIENTE", "CONFIRMADA", "REQUIERE_REVISION", "ANULADA"], estereo="enumeration")
    s.clase(234, 440, 140, "Origen", ["WEB", "PWA_OFFLINE", "IMPORTACION"], estereo="enumeration")
    # composiciones Venta ◆— LineaVenta / Pago
    s.line([(vx + vw, 150), (lx, 150)], start="diaf", end="open")
    s.text(vx + vw + 18, 144, "1", 10)
    s.text(lx - 6, 144, "1..*", 10, "end")
    s.text(vx + vw + 8, 168, "lineas", 9, italic=True)
    s.line([(150, vy + vh), (150, 330)], start="diaf", end="open")
    s.text(156, vy + vh + 28, "1", 10)
    s.text(156, 322, "1..*", 10)
    s.text(200, 306, "pagos", 9, italic=True)

    # --- paquete commissions ---
    s.paquete(XC - 20, 44, 316, 330, "«module» commissions")
    s.clase(XC, 84, 276, "ReglaComision", [
        "+ id : UUID", "+ especialista_id : UUID [0..1]", "+ porcentaje : Decimal", "+ base : Base",
        "+ vigente_desde : Date", "+ vigente_hasta : Date [0..1]", "+ motivo : String", "+ creada_por : UUID [0..1]"],
        ["+ comision_de_linea(...) : Comision"])
    s.clase(XC, 270, 150, "Base", ["PRECIO_LISTA", "PRECIO_COBRADO"], estereo="enumeration")
    s.line([(lx + lw, 150), (XC, 150)], dash="5,3", end="open")
    s.text(lx + lw + 20, 144, "«ref»", 9)
    s.text(lx + lw + 6, 166, "regla_comision_id", 9)

    # --- paquete payroll ---
    PY = 590
    s.paquete(24, PY, 690, 390, "«module» payroll")
    s.clase(44, PY + 40, 270, "MovimientoNomina", [
        "+ id : UUID", "+ especialista_id : UUID", "+ liquidacion_id : UUID [0..1]", "+ tipo : TipoMovimiento",
        "+ monto : Decimal", "+ motivo : String", "+ fecha : Date", "+ registrado_por : UUID [0..1]",
        "+ ajuste_de_linea_id : UUID [0..1]"], [])
    s.clase(384, PY + 40, 310, "Liquidacion", [
        "+ id : UUID", "+ especialista_id : UUID", "+ periodo_inicio : Date", "+ periodo_fin : Date",
        "+ estado : EstadoLiquidacion", "+ sueldo_fijo : Decimal", "+ total_comision : Decimal",
        "+ total_propina : Decimal", "+ total_movimientos : Decimal", "+ neto : Decimal",
        "+ excedente : Decimal", "+ aprobada_por : UUID [0..1]", "+ aprobada_en : DateTime [0..1]",
        "+ comprobante_url : String [0..1]"],
        ["+ generar_borrador() : Detalle", "+ aprobar(usuario) : Detalle", "+ marcar_pagada() : Liquidacion"])
    s.clase(44, PY + 230, 170, "TipoMovimiento", ["ADELANTO", "FALTA", "MATERIAL", "EXCEDENTE", "AJUSTE"], estereo="enumeration")
    s.clase(232, PY + 230, 140, "EstadoLiquidacion", ["BORRADOR", "APROBADA", "PAGADA"], estereo="enumeration")
    s.line([(314, PY + 130), (384, PY + 130)])
    s.text(318, PY + 124, "*", 10)
    s.text(380, PY + 124, "0..1", 10, "end")
    s.line([(600, ly + lh), (600, PY + 40)], dash="5,3", end="open")
    s.text(606, 480, "«ref»", 9)
    s.text(606, 493, "liquidacion_id", 9)

    # --- paquete cashier ---
    s.paquete(XC - 20, PY, 316, 290, "«module» cashier")
    s.clase(XC, PY + 40, 276, "CierreCaja", [
        "+ id : UUID", "+ fecha : Date", "+ metodo : Metodo", "+ esperado : Decimal", "+ declarado : Decimal",
        "+ justificacion : String [0..1]", "+ registrado_por : UUID [0..1]", "+ aprobado_por : UUID [0..1]",
        "+ aprobado_en : DateTime [0..1]"],
        ["+ registrar_cierre(fecha, declaraciones)", "+ aprobar_cierre(cierre_id)"])
    s.line([(XC - 20, PY + 100), (760, PY + 100), (760, 566), (520, 566), (520, 544)], dash="5,3", end="open")
    s.text(766, 586, "«use»", 9)

    s.nota(XC - 20, 910, 330, [
        "Convenciones: se omite salon_id (aislamiento por salón).",
        "Entre módulos no hay claves foráneas: se referencia por id.",
        "Metodo = EFECTIVO | QR | TRANSFERENCIA | TARJETA."])
    return s
