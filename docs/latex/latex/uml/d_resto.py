from ea import Svg, FILL, FILL2, LANE, PKG, tw

DEP = "5,3"


# ======================================================================
# Componentes
# ======================================================================
def componentes() -> Svg:
    s = Svg(1330, 770)
    s.frame("cmp", "Módulos del backend y dependencias por contrato")
    W, H = 150, 46

    def c(cx, top, nombre, estereo="component", fill=FILL):
        s.componente(cx - W // 2, top, W, H, nombre, estereo, fill)

    # ---- finanzas operativas ----
    c(490, 60, "insight")
    c(490, 180, "guard")
    c(150, 300, "imports")
    c(320, 300, "analytics")
    c(490, 300, "cashier")
    c(660, 300, "payroll")
    c(385, 450, "sales")
    c(830, 450, "notifications")
    c(385, 570, "commissions")
    c(830, 570, "n8n", "external", fill="#FFFFFF")
    # ---- soporte para decisiones ----
    c(1170, 60, "recommendations")
    c(1170, 180, "criteria_evaluation")
    c(990, 180, "decision_outcomes")
    c(1080, 300, "decision_scenarios")
    c(1080, 450, "financial_models")

    d = lambda pts: s.line(pts, dash=DEP, end="open")
    d([(490, 106), (490, 180)])                                         # insight → guard
    d([(565, 83), (680, 83), (680, 300)])                               # insight → payroll
    d([(415, 95), (380, 95), (380, 255), (440, 255), (440, 300)])       # insight → cashier
    d([(415, 71), (30, 71), (30, 473), (310, 473)])                     # insight → sales
    d([(520, 226), (520, 300)])                                         # guard → cashier
    d([(565, 212), (578, 212), (578, 473), (460, 473)])                 # guard → sales
    d([(150, 346), (150, 430), (325, 430), (325, 450)])                 # imports → sales
    d([(320, 346), (320, 405), (350, 405), (350, 450)])                 # analytics → sales
    d([(455, 346), (455, 405), (410, 405), (410, 450)])                 # cashier → sales
    d([(630, 346), (630, 430), (435, 430), (435, 450)])                 # payroll → sales
    d([(545, 346), (545, 420), (830, 420), (830, 450)])                 # cashier → notifications
    d([(735, 323), (870, 323), (870, 450)])                             # payroll → notifications
    d([(385, 496), (385, 570)])                                         # sales → commissions
    d([(830, 496), (830, 570)])                                         # notifications → n8n
    s.text(838, 538, "«webhook»", 9)
    d([(1170, 106), (1170, 180)])                                       # recommendations → criteria
    d([(1245, 83), (1285, 83), (1285, 323), (1155, 323)])               # recommendations → scenarios
    d([(1170, 226), (1170, 262), (1130, 262), (1130, 300)])             # criteria → scenarios
    d([(1020, 226), (1020, 300)])                                       # outcomes → scenarios
    d([(1080, 346), (1080, 450)])                                       # scenarios → financial_models

    s.nota(860, 650, 450, [
        "Flecha discontinua = dependencia «use» a través de contracts.py (sin acceso a tablas ajenas).",
        "Se omiten, por claridad, las dependencias hacia identity, catalog y audit,",
        "que usan casi todos los módulos, y el módulo demo (datos sintéticos).",
        "Los dos grupos no se llaman entre sí: el DSS no escribe en ventas, caja ni nómina."])
    return s


# ======================================================================
# Utilidades de secuencia
# ======================================================================
class Seq:
    def __init__(self, w, h, nombre, lifelines, actor=None, top=60):
        self.s = Svg(w, h)
        self.nombre = nombre
        self.x = {}
        self.top = top
        self.bars = []
        self.y = top + 64
        self.names = lifelines
        self.actor = actor
        for k, (key, label, x) in enumerate(lifelines):
            self.x[key] = x

    def header(self):
        s = self.s
        for key, label, x in self.names:
            if key == self.actor:
                continue
            w = max(84, tw(label, 10, True) + 14)
            s.rect(x - w / 2, self.top, w, 28, fill=FILL)
            s.text(x, self.top + 18, label, 10, "middle", bold=True)
        if self.actor:
            x = self.x[self.actor]
            lab = [l for k, l, _ in self.names if k == self.actor][0]
            s.actor(x, self.top - 22, lab)

    def lifelines(self, y_end):
        s = self.s
        out = []
        for key, label, x in self.names:
            y0 = self.top + 28 if key != self.actor else self.top + 50
            out.append(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y_end}" stroke="#000" stroke-width="1" stroke-dasharray="6,4"/>')
        s.e[0:0] = out + self.bars  # antes de los mensajes

    def msg(self, a, b, label, tipo="sync", dy=26):
        """tipo: sync (flecha rellena), async (abierta), ret (discontinua abierta)."""
        s = self.s
        x1, x2 = self.x[a], self.x[b]
        off = 5
        xa = x1 + (off if x2 > x1 else -off)
        xb = x2 - (off if x2 > x1 else -off)
        if tipo == "sync":
            s.line([(xa, self.y), (xb, self.y)], end="solid")
        elif tipo == "async":
            s.line([(xa, self.y), (xb, self.y)], end="open")
        else:
            s.line([(xa, self.y), (xb, self.y)], dash="5,3", end="open")
        s.text((x1 + x2) / 2, self.y - 5, label, 9.5, "middle", italic=(tipo == "ret"), halo=True)
        self.y += dy

    def self_msg(self, a, label, dy=34):
        s = self.s
        x = self.x[a] + 5
        s.line([(x, self.y - 4), (x + 34, self.y - 4), (x + 34, self.y + 12), (x, self.y + 12)], end="solid")
        s.text(x + 40, self.y + 6, label, 9.5, halo=True)
        self.y += dy

    def act(self, key, y0, y1):
        x = self.x[key]
        self.bars.append(f'<rect x="{x - 5}" y="{y0}" width="10" height="{y1 - y0}" fill="#FFFFFF" stroke="#000" stroke-width="1"/>')

    def frag_open(self):
        y0 = self.y - 12
        self.y += 24
        return y0

    def frag_close(self, x1k, x2k, y0, op, guard, sep=None, pad=14):
        s = self.s
        x1, x2 = self.x[x1k] - pad - 8, self.x[x2k] + pad + 8
        x2 = max(x2, x1 + tw(op, 10, True) + 14 + 16 + tw(f"[{guard}]", 9.5))
        y1 = self.y - 6
        s.rect(x1, y0, x2 - x1, y1 - y0, fill="none")
        w = tw(op, 10, True) + 14
        s.poly([(x1, y0), (x1 + w, y0), (x1 + w, y0 + 10), (x1 + w - 7, y0 + 17), (x1, y0 + 17)], fill="#FFFFFF")
        s.text(x1 + 6, y0 + 13, op, 10, bold=True)
        s.text(x1 + w + 8, y0 + 13, f"[{guard}]", 9.5)
        if sep:
            ys, gtxt = sep
            s.line([(x1, ys), (x2, ys)], dash="7,4")
            s.text(x1 + 8, ys + 13, f"[{gtxt}]", 9.5)

    def render(self):
        self.header()
        self.lifelines(self.y + 8)
        marco = Svg(self.s.w, self.s.h)
        marco.frame("sd", self.nombre)
        self.s.e[0:0] = marco.e
        return self.s


# ======================================================================
# Secuencia 1: registrar venta idempotente
# ======================================================================
def sec_venta() -> Svg:
    L = [("esp", "Especialista", 62), ("pwa", ":PWA", 175), ("api", ":VentaView", 290), ("srv", ":ServicioVentas", 430),
         ("idn", ":identity", 570), ("cat", ":catalog", 680), ("com", ":commissions", 795), ("aud", ":audit", 905),
         ("bd", ":PostgreSQL", 1020)]
    q = Seq(1100, 1000, "Registrar una venta idempotente", L, actor="esp")
    s = q.s
    y_top = q.y
    q.msg("esp", "pwa", "registrar servicio(líneas, pagos)")
    q.msg("pwa", "api", "POST /api/ventas {uuid_cliente, líneas, pagos}")
    ya = q.y
    q.msg("api", "srv", "registrar_venta(uuid_cliente, líneas, pagos, usuario)")
    ys = q.y
    q.msg("srv", "idn", "permisos_de(usuario)")
    q.msg("idn", "srv", "permisos", "ret")
    y0 = q.frag_open()
    q.msg("srv", "api", "VentaRechazada(sin_permiso, 403)", "ret", dy=22)
    q.frag_close("api", "srv", y0, "break", "VENTA_REGISTRAR ∉ permisos", pad=16)
    q.y += 8
    q.msg("srv", "bd", "SELECT venta WHERE uuid_cliente = ?")
    q.msg("bd", "srv", "venta | ninguna", "ret")
    # alt exterior
    y_alt = q.frag_open()
    q.msg("srv", "api", "(venta existente, creada = False)", "ret")
    q.msg("api", "pwa", "200 OK (venta original)", "ret")
    ysep = q.y - 6
    q.y += 22
    q.msg("srv", "cat", "obtener_servicio(), especialista_activa_existe()")
    q.msg("cat", "srv", "servicio, precio_lista", "ret")
    q.self_msg("srv", "calcular_linea() · validar_pagos()  «domain»")
    q.msg("srv", "com", "comision_de_linea(especialista, día, precios)")
    q.msg("com", "srv", "Comisión(regla_id, base, tasa, monto)", "ret")
    q.msg("srv", "idn", "descuento_maximo_del_salon()")
    q.msg("idn", "srv", "máximo", "ret")
    y1 = q.frag_open()
    q.msg("srv", "api", "VentaRechazada(requiere_aprobacion, 403)", "ret", dy=22)
    q.frag_close("api", "srv", y1, "break", "descuento > umbral ∧ sin DESCUENTO_APROBAR", pad=16)
    q.y += 8
    y2 = q.frag_open()
    q.msg("srv", "bd", "INSERT Venta, LineaVenta, Pago  «transaction.atomic»", dy=30)
    y3 = q.frag_open()
    q.msg("srv", "aud", "registrar_evento(APROBAR, descuento)", dy=22)
    q.frag_close("srv", "aud", y3, "opt", "descuento sobre el umbral con aprobación", pad=14)
    q.y += 8
    q.frag_close("srv", "bd", y2, "critical", "una sola transacción", pad=14)
    q.y += 8
    q.msg("srv", "api", "(venta, creada = True)", "ret")
    q.msg("api", "pwa", "201 Created", "ret")
    q.frag_close("pwa", "bd", y_alt, "alt", "uuid_cliente ya registrado", sep=(ysep, "uuid_cliente nuevo"), pad=18)
    q.msg("pwa", "esp", "venta confirmada", "ret")
    q.act("api", ya - 8, q.y - 40)
    q.act("srv", ys - 8, q.y - 50)
    q.s.h = int(q.y + 40)
    q.s.nota(30, q.y + 0 - 0, 520, ["Reintento con el mismo UUID (p. ej. tras perder la red): devuelve la venta original sin crear filas.",
                                    "Si la carrera la gana otra petición (IntegrityError), se devuelve la ganadora."])
    q.s.h = int(q.y + 70)
    return q.render()


# ======================================================================
# Secuencia 2: aprobar liquidación
# ======================================================================
def sec_liquidacion() -> Svg:
    L = [("adm", "Administradora", 62), ("pwa", ":PWA", 160), ("api", ":LiquidacionView", 262), ("nom", ":ServicioNomina", 385),
         ("idn", ":identity", 490), ("bd", ":PostgreSQL", 595), ("ven", ":sales", 700), ("aud", ":audit", 795),
         ("ntf", ":notifications", 905), ("pub", ":PublicadorOutbox", 1030), ("n8n", ":n8n", 1140)]
    q = Seq(1210, 1000, "Aprobar una liquidación semanal", L, actor="adm")
    q.msg("adm", "pwa", "pulsa «Aprobar»")
    q.msg("pwa", "api", "POST /api/liquidaciones/{id}/aprobar")
    ya = q.y
    q.msg("api", "nom", "aprobar(liquidacion_id, usuario)")
    yn = q.y
    q.msg("nom", "idn", "permisos_de(usuario)")
    q.msg("idn", "nom", "permisos", "ret")
    y0 = q.frag_open()
    q.msg("nom", "api", "NominaRechazada(sin_permiso, 403)", "ret", dy=22)
    q.frag_close("api", "nom", y0, "break", "LIQUIDACION_APROBAR ∉ permisos", pad=14)
    q.y += 8
    yc = q.frag_open()
    q.msg("nom", "bd", "SELECT liquidación … FOR UPDATE", dy=24)
    q.msg("bd", "nom", "liquidación", "ret", dy=26)
    y1 = q.frag_open()
    q.msg("nom", "api", "NominaRechazada(ya_aprobada, 409)", "ret", dy=22)
    q.frag_close("api", "nom", y1, "break", "estado ≠ BORRADOR", pad=14)
    q.y += 8
    q.self_msg("nom", "generar_borrador()  (recalcula con lo último)")
    y2 = q.frag_open()
    q.msg("nom", "ven", "asignar_liquidacion(línea_ids, liquidacion_id)", dy=24)
    q.msg("ven", "nom", "ok", "ret", dy=22)
    q.frag_close("nom", "ven", y2, "opt", "hay líneas por liquidar", pad=14)
    q.y += 8
    q.msg("nom", "bd", "UPDATE movimientos.liquidacion_id; estado = APROBADA")
    q.msg("nom", "aud", "registrar_evento(APROBAR, liquidacion)")
    q.msg("nom", "ntf", "publicar_evento(liquidacion.aprobada, aviso)")
    q.msg("ntf", "bd", "INSERT outbox (sin importes)")
    q.frag_close("api", "ntf", yc, "critical", "transaction.atomic", pad=26)
    q.y += 10
    q.msg("nom", "api", "Detalle(liquidación APROBADA)", "ret")
    q.msg("api", "pwa", "200 OK", "ret")
    q.msg("pwa", "adm", "liquidación aprobada", "ret")
    q.y += 8
    y3 = q.frag_open()
    q.msg("pub", "ntf", "eventos pendientes()", "async")
    q.msg("pub", "n8n", "POST webhook (firmado)", "async")
    q.msg("n8n", "pub", "2xx", "ret")
    q.msg("pub", "ntf", "marcar publicado", "async")
    q.frag_close("ntf", "n8n", y3, "loop", "proceso aparte «avisos»", pad=14)
    q.y += 8
    q.act("api", ya - 8, y3 - 8)
    q.act("nom", yn - 8, y3 - 18)
    q.s.h = int(q.y + 30)
    return q.render()


# ======================================================================
# Actividad: liquidación semanal con carriles
# ======================================================================
def actividad() -> Svg:
    s = Svg(900, 1420)
    s.frame("act", "Liquidación semanal de una especialista")
    # carriles
    lanes = [(20, 380, "Administradora"), (380, 690, "Sistema (payroll)"), (690, 880, "Automatización (n8n)")]
    for x1, x2, nombre in lanes:
        s.rect(x1, 44, x2 - x1, 1350, fill="#FFFFFF")
        s.rect(x1, 44, x2 - x1, 24, fill=LANE)
        s.text((x1 + x2) / 2, 61, nombre, 11, "middle", bold=True)
    s.add('<g transform="translate(0,40)">')
    A, B, N = 270, 535, 785

    def arrow(pts, label=None, lx=None, ly=None):
        s.line(pts, end="open")
        if label:
            s.text(lx, ly, label, 9.5)

    s.circle(A, 60, 8)
    arrow([(A, 68), (A, 84)])
    s.poly([(A, 84), (A + 14, 94), (A, 104), (A - 14, 94)])                      # merge
    arrow([(A, 104), (A, 120)])
    s.accion(A - 85, 120, 170, 40, ["Solicitar borrador", "de la semana"])
    arrow([(A + 85, 140), (B, 140), (B, 170)])
    s.accion(B - 115, 170, 230, 40, ["Calcular el período", "(día de corte del salón)"])
    arrow([(B, 210), (B, 230)])
    s.accion(B - 115, 230, 230, 40, ["Arrastrar excedente y", "ajustar ventas anuladas"])
    arrow([(B, 270), (B, 290)])
    s.accion(B - 115, 290, 230, 40, ["Sumar líneas y", "movimientos del período"])
    arrow([(B, 330), (B, 350)])
    s.accion(B - 115, 350, 230, 40, ["Guardar la liquidación", "en estado BORRADOR"])
    arrow([(B, 390), (B, 430), (A + 85, 430)])
    s.accion(A - 85, 410, 170, 40, ["Revisar el borrador"])
    arrow([(A, 450), (A, 488)])
    s.poly([(A, 488), (A + 30, 510), (A, 532), (A - 30, 510)])
    s.text(A + 36, 500, "¿Faltan", 9.5)
    s.text(A + 36, 512, "deducciones", 9.5)
    s.text(A + 36, 524, "o ajustes?", 9.5)
    arrow([(A - 30, 510), (170, 510)], "[sí]", 190, 503)
    s.accion(30, 488, 140, 44, ["Registrar deducción", "(adelanto, falta…)"])
    arrow([(100, 488), (100, 94), (A - 14, 94)])
    arrow([(A, 532), (A, 590)], "[no]", A + 6, 560)
    s.accion(A - 85, 590, 170, 40, ["Solicitar la aprobación"])
    arrow([(A + 85, 610), (B, 610), (B, 650)])
    s.poly([(B, 650), (B + 30, 672), (B, 694), (B - 30, 672)])
    s.text(B + 36, 668, "¿Tiene permiso y", 9.5)
    s.text(B + 36, 680, "estado BORRADOR?", 9.5)
    arrow([(B - 30, 672), (440, 672)], "[no]", 440, 665)
    s.circle(432, 672, 9, fill="#FFFFFF")
    s.line([(426, 666), (438, 678)])
    s.line([(438, 666), (426, 678)])
    s.text(432, 696, "Rechazada", 9, "middle")
    s.text(432, 707, "(403 / 409)", 9, "middle")
    arrow([(B, 694), (B, 745)], "[sí]", B + 6, 722)
    # región estructurada «transaction»
    s.add('<rect x="408" y="745" width="254" height="330" rx="12" fill="none" stroke="#000" stroke-width="1" stroke-dasharray="6,4"/>')
    s.text(418, 761, "«transaction» atómica", 9.5, italic=True)
    ys = [775, 835, 895, 955, 1015]
    textos = [["Recalcular el borrador", "con lo último"], ["Ligar líneas y movimientos", "a la liquidación"],
              ["Marcar APROBADA", "(aprobada_por, aprobada_en)"], ["Registrar evento", "de auditoría"],
              ["Publicar liquidacion.aprobada", "en el outbox (sin importes)"]]
    for i, (y, t) in enumerate(zip(ys, textos)):
        s.accion(B - 115, y, 230, 40, t)
        if i:
            arrow([(B, ys[i - 1] + 40), (B, y)])
    arrow([(B, 1075), (B, 1095)])
    s.rect(B - 40, 1095, 80, 6, fill="#000")                                      # fork
    arrow([(B - 40, 1098), (A, 1098), (A, 1130)])
    arrow([(B + 40, 1098), (N, 1098), (N, 1130)])
    s.accion(A - 85, 1130, 170, 40, ["Entregar el pago y", "marcar PAGADA"])
    s.accion(N - 85, 1130, 170, 40, ["Publicar el aviso", "(webhook firmado)"])
    arrow([(N, 1170), (N, 1210)])
    s.accion(N - 85, 1210, 170, 40, ["Enviar correo con enlace", "temporal al comprobante"])
    arrow([(A, 1170), (A, 1290)])
    arrow([(N, 1250), (N, 1290)])
    s.rect(A, 1290, N - A, 6, fill="#000")                                        # join
    arrow([(B, 1296), (B, 1325)])
    s.circle(B, 1334, 9, fill="#FFFFFF")
    s.circle(B, 1334, 5)
    s.add("</g>")
    return s


# ======================================================================
# Máquinas de estados
# ======================================================================
def estado_venta() -> Svg:
    s = Svg(960, 440)
    s.frame("stm", "Ciclo de vida de una venta")
    s.circle(50, 205, 8)
    s.line([(58, 205), (200, 205)], end="open")
    for i, l in enumerate(["registrar_venta(...)", "[pagos = importe ∧", "descuento válido]", "/ crear Venta, Líneas", "y Pagos"]):
        s.text(66, 144 + 12 * i, l, 9.5 if i == 0 else 9)
    # estado compuesto
    s.rect(200, 70, 400, 250, fill=FILL2, rx=14)
    s.text(400, 92, "CONFIRMADA", 11, "middle", bold=True)
    s.line([(200, 100), (600, 100)])
    s.circle(236, 160, 6)
    s.line([(242, 160), (280, 160)], end="open")
    s.estado(280, 138, 120, 44, "Sin liquidar")
    s.estado(450, 138, 120, 44, "Liquidada")
    s.line([(400, 160), (450, 160)], end="open")
    s.text(425, 128, "aprobar liquidación", 9, "middle")
    s.text(425, 195, "/ liquidacion_id := id", 9, "middle")
    s.text(214, 262, "entry / estado := CONFIRMADA", 9.5)
    s.text(214, 278, "registrar_venta(mismo uuid_cliente) / devolver la venta existente", 9.5)
    # anulación
    s.line([(600, 205), (730, 205)], end="open")
    s.text(606, 176, "anular(motivo)", 9.5)
    s.text(606, 188, "[motivo ≠ \"\" ∧ no anulada]", 9)
    s.text(606, 232, "/ auditar antes y después", 9)
    s.estado(730, 183, 120, 44, "ANULADA")
    s.line([(850, 205), (890, 205)], end="open")
    s.circle(900, 205, 10, fill="#FFFFFF")
    s.circle(900, 205, 6)
    s.nota(200, 345, 560, ["Una venta ya liquidada también se anula: la línea conserva su liquidacion_id y payroll",
                           "descuenta el importe como AJUSTE en la siguiente liquidación abierta (RN-05).",
                           "Nada se borra: la anulación guarda el motivo y queda auditada.",
                           "Cada línea conserva precio de lista, comisión y tasa (snapshot)."])
    return s


def estado_liquidacion() -> Svg:
    s = Svg(1080, 400)
    s.frame("stm", "Ciclo de vida de una liquidación")
    s.circle(40, 175, 8)
    s.line([(48, 175), (100, 175)], end="open")
    s.text(52, 147, "generar_", 9.5)
    s.text(52, 159, "borrador()", 9.5)
    s.estado(100, 95, 220, 115, "BORRADOR", [
        "entry / calcular totales y neto",
        "registrar_deduccion / recalcular",
        "generar_borrador / recalcular",
        "           (idempotente)",
        "do / arrastrar excedente previo"])
    s.line([(320, 175), (540, 175)], end="open")
    s.text(430, 128, "aprobar(usuario)", 9.5, "middle")
    s.text(430, 142, "[LIQUIDACION_APROBAR ∧ BORRADOR]", 9, "middle")
    s.text(430, 156, "/ ligar líneas y movimientos;", 9, "middle")
    s.text(430, 198, "auditar; publicar", 9, "middle")
    s.text(430, 210, "liquidacion.aprobada", 9, "middle")
    s.estado(540, 150, 140, 50, "APROBADA")
    s.line([(680, 175), (850, 175)], end="open")
    s.text(765, 150, "marcar_pagada(url?)", 9.5, "middle")
    s.text(765, 164, "[estado = APROBADA]", 9, "middle")
    s.text(765, 198, "/ guardar comprobante", 9, "middle")
    s.estado(850, 150, 120, 50, "PAGADA")
    s.line([(970, 175), (1010, 175)], end="open")
    s.circle(1020, 175, 10, fill="#FFFFFF")
    s.circle(1020, 175, 6)
    s.nota(100, 290, 700, ["Una liquidación aprobada es inmutable (RN-05): la base de datos rechaza modificarla;",
                           "solo admite pasar a PAGADA y fijar el comprobante. Las correcciones entran como ajuste",
                           "auditado en la siguiente liquidación abierta."])
    return s


# ======================================================================
# Despliegue
# ======================================================================
def nodo(s, x, y, w, h, estereo, nombre, fill=FILL, d=12):
    s.poly([(x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y)], fill=fill)
    s.poly([(x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h)], fill=fill)
    s.rect(x, y, w, h, fill=fill)
    s.text(x + w / 2, y + 15, f"«{estereo}»", 9, "middle")
    s.text(x + w / 2, y + 29, nombre, 10.5, "middle", bold=True)


def artefacto(s, x, y, w, nombre, extra=None, fill="#FFFFFF"):
    h = 26 + (13 if extra else 0)
    s.rect(x, y, w, h, fill=fill)
    ix, iy = x + w - 16, y + 4
    s.poly([(ix, iy), (ix + 6, iy), (ix + 10, iy + 4), (ix + 10, iy + 13), (ix, iy + 13)], fill=fill)
    s.line([(ix + 6, iy), (ix + 6, iy + 4), (ix + 10, iy + 4)])
    s.text(x + 8, y + 12, "«artifact»", 8.5)
    s.text(x + 8, y + 23, nombre, 9.5, bold=True)
    if extra:
        s.text(x + 8, y + 36, extra, 9)
    return h


def despliegue() -> Svg:
    s = Svg(1120, 720)
    s.frame("dep", "Despliegue de producción (Docker Compose)")
    # dispositivo
    nodo(s, 30, 230, 200, 200, "device", "Teléfono o computador de la usuaria")
    artefacto(s, 44, 275, 170, "PWA (React + TypeScript)", "Service Worker · IndexedDB")
    artefacto(s, 44, 330, 170, "App móvil (Flutter)", "cliente adicional")
    s.text(130, 408, "navegador / Android", 9, "middle", italic=True)
    # servidor
    nodo(s, 330, 70, 520, 580, "execution environment", "Docker Compose · lushbeauty-prod  (servidor)", fill="#FFFFF0", d=14)
    nodo(s, 355, 150, 215, 160, "container", "web  (Caddy)")
    artefacto(s, 369, 195, 187, "PWA compilada", "servida desde /srv")
    artefacto(s, 369, 247, 187, "Caddyfile", "HTTPS automático · HSTS")
    nodo(s, 625, 150, 195, 160, "container", "api  (gunicorn :8010)")
    artefacto(s, 639, 195, 167, "Django + DRF", "monolito modular")
    artefacto(s, 639, 247, 167, "Migraciones", "al arrancar")
    nodo(s, 625, 390, 195, 130, "container", "db  (postgres:17-alpine)")
    artefacto(s, 639, 435, 167, "pgdata", "«volume» persistente")
    nodo(s, 355, 390, 215, 130, "container", "avisos  (perfil «avisos»)")
    artefacto(s, 369, 435, 187, "publicar_outbox", "manage.py (bucle)")
    # externo
    nodo(s, 920, 390, 160, 130, "execution environment", "n8n  (externo)", fill="#FFFFFF")
    artefacto(s, 932, 435, 136, "Flujos de aviso", "correo")
    # rutas de comunicación
    s.line([(242, 320), (300, 320), (300, 200), (355, 200)], sw=1)
    s.text(246, 312, "«HTTPS»", 9)
    s.text(246, 336, ":443", 9)
    s.line([(582, 230), (625, 230)])
    s.text(597, 222, "«HTTP»", 9, "middle")
    s.text(597, 246, "/api/*", 9, "middle")
    s.line([(722, 310), (722, 378)])
    s.text(730, 345, "«TCP» :5432", 9)
    s.line([(582, 455), (625, 455)])
    s.text(597, 447, "«TCP»", 9, "middle")
    s.text(597, 471, ":5432", 9, "middle")
    s.line([(463, 520), (463, 585), (1000, 585), (1000, 520)])
    s.text(700, 600, "«HTTPS»  webhook firmado con secreto (N8N_WEBHOOK_URL)", 9.5, "middle")
    s.nota(30, 520, 270, ["Solo los puertos 80 y 443 salen del servidor.",
                          "api y db no exponen puertos al exterior.",
                          "El perfil «avisos» se activa solo si hay",
                          "N8N_WEBHOOK_URL y N8N_WEBHOOK_SECRET."])
    return s


# ======================================================================
# Actividad: ciclo de decisión
# ======================================================================
def actividad_decision() -> Svg:
    s = Svg(720, 640)
    s.frame("act", "Ciclo de una decisión")
    for x1, x2, nombre in [(20, 380, "Sistema (DSS)"), (380, 700, "Administradora")]:
        s.rect(x1, 44, x2 - x1, 576, fill="#FFFFFF")
        s.rect(x1, 44, x2 - x1, 24, fill=LANE)
        s.text((x1 + x2) / 2, 61, nombre, 11, "middle", bold=True)
    A, B = 200, 540
    arrow = lambda pts: s.line(pts, end="open")
    s.circle(A, 90, 8)
    arrow([(A, 98), (A, 112)])
    s.decision(A, 122, 14, 10)                                                  # merge
    arrow([(A, 132), (A, 150)])
    s.accion(80, 150, 240, 42, ["Reunir datos verificados", "(caja, nómina, costos)"])
    arrow([(A, 192), (A, 212)])
    s.accion(80, 212, 240, 42, ["Simular y comparar alternativas", "(What-If, matriz, sensibilidad)"])
    arrow([(A, 254), (A, 274)])
    s.accion(80, 274, 240, 42, ["Generar la recomendación", "(fundamento y riesgos)"])
    arrow([(320, 295), (440, 295)])
    s.accion(440, 274, 200, 42, ["Decidir y aprobar"])
    arrow([(B, 316), (B, 365), (320, 365)])
    s.accion(80, 344, 240, 42, ["Registrar la decisión", "y su responsable"])
    arrow([(A, 386), (A, 435), (440, 435)])
    s.accion(440, 414, 200, 42, ["Revisar el resultado", "observado"])
    arrow([(B, 456), (B, 488)])
    s.decision(B, 510, 30, 22)
    s.text(B + 36, 506, "¿Ajustar", 9.5)
    s.text(B + 36, 518, "supuestos?", 9.5)
    arrow([(B - 30, 510), (320, 510)])
    s.text(B - 62, 503, "[sí]", 9.5)
    s.accion(80, 490, 240, 40, ["Ajustar los supuestos"])
    arrow([(80, 510), (50, 510), (50, 122), (A - 14, 122)])
    arrow([(B, 532), (B, 570)])
    s.text(B + 6, 554, "[no]", 9.5)
    s.circle(B, 580, 10, fill="#FFFFFF")
    s.circle(B, 580, 6)
    return s


DIAGRAMAS = {
    "uml_10_actividad_decision": actividad_decision,
    "uml_03_componentes": componentes,
    "uml_04_secuencia_registrar_venta": sec_venta,
    "uml_05_secuencia_aprobar_liquidacion": sec_liquidacion,
    "uml_06_actividad_liquidacion": actividad,
    "uml_07_estados_venta": estado_venta,
    "uml_08_estados_liquidacion": estado_liquidacion,
    "uml_09_despliegue": despliegue,
}
