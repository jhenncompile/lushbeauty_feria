from ea import Svg, FILL, tw


def casos_de_uso() -> Svg:
    s = Svg(855, 960)
    s.frame("uc", "Casos de uso — Lush Beauty Smart")
    s.rect(305, 44, 525, 892, fill="#FFFFFF")
    s.text(315, 60, "Lush Beauty Smart", 11, bold=True)
    CX, RX = 440, 115
    # una sola columna: lector, administradora y especialista, sin cruces de asociaciones
    casos = [
        "Ver panel financiero",
        "Gestionar usuarios y roles", "Gestionar catálogo y comisiones", "Importar planilla histórica",
        "Consultar auditoría", "Revisar alertas de Guard", "Anular venta con ajuste", "Simular escenario What-If",
        "Evaluar alternativas (matriz)", "Aprobar decisión", "Cerrar caja del día", "Registrar deducción",
        "Generar borrador de liquidación", "Aprobar liquidación", "Aprobar descuento",
        "Registrar venta (idempotente)", "Consultar mi liquidación y comprobante",
    ]
    ys = [85 + 49 * i + (34 if i >= 15 else 0) for i in range(len(casos))]
    for t, cy in zip(casos, ys):
        s.elipse(CX, cy, RX, 19, [t] if len(t) <= 34 else ["Consultar mi liquidación", "y su comprobante"])

    medio = (ys[1] + ys[14]) / 2
    abajo = (ys[15] + ys[16]) / 2
    s.actor(90, ys[0] - 22, "Lector")
    s.actor(90, medio - 22, "Administradora")
    s.actor(90, abajo - 22, "Especialista")
    s.line([(104, ys[0]), (CX - RX, ys[0])])
    for cy in ys[1:15]:
        s.line([(104, medio), (CX - RX, cy)])
    for cy in ys[15:]:
        s.line([(104, abajo), (CX - RX, cy)])
    # generalizaciones: la administradora hereda de Lector y de Especialista
    s.line([(90, medio - 22), (90, ys[0] + 50)], end="tri")
    s.line([(90, medio + 50), (90, abajo - 22)], end="tri")

    s.elipse(720, ys[14], 95, 24, ["Registrar pagos", "por método"])
    s.elipse(720, ys[16], 95, 24, ["Calcular comisión", "por snapshot"])
    s.line([(530, ys[15] - 12), (641, ys[14] + 13)], dash="5,3", end="open")
    s.text(597, ys[14] + 52, "«include»", 9)
    s.line([(530, ys[15] + 12), (641, ys[16] - 13)], dash="5,3", end="open")
    s.text(597, ys[15] + 10, "«include»", 9)
    s.line([(CX, ys[14] + 19), (CX, ys[15] - 19)], dash="5,3", end="open")
    s.text(CX + 8, (ys[14] + ys[15]) / 2 + 3, "«extend»", 9)
    s.nota(595, 80, 220, ["La administradora hereda todos los", "casos de uso de Especialista y", "Lector (permisos ⊇ ambos roles)."])
    return s


def clases() -> Svg:
    s = Svg(1150, 1010)
    s.frame("class", "Dominio de ventas, comisiones, nómina y caja")
    XC = 830  # columna de commissions / cashier

    # --- paquete sales ---
    s.paquete(24, 44, 690, 515, "«module» sales")
    vx, vy, vw, vh = s.clase(44, 84, 250, "Venta", [
        "+ id : UUID", "+ cliente_id : UUID [0..1]", "+ registrado_por : UUID", "+ uuid_cliente : UUID {unique}",
        "+ fecha_servicio : DateTime", "+ registrada_en : DateTime", "+ estado : EstadoVenta",
        "+ origen : Origen", "+ motivo_anulacion : String [0..1]"],
        [])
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
        [])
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
        [])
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
        [])
    s.line([(XC - 20, PY + 100), (760, PY + 100), (760, 575), (520, 575), (520, 559)], dash="5,3", end="open")
    s.text(766, 586, "«use»", 9)

    s.nota(XC - 20, 910, 330, [
        "Convenciones: se omite salon_id (aislamiento por salón).",
        "Entre módulos no hay claves foráneas: se referencia por id.",
        "Las operaciones están en services de cada módulo.",
        "Metodo = EFECTIVO | QR | TRANSFERENCIA | TARJETA."])
    return s
