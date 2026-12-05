import json
import uuid
from datetime import date
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase

from apps.catalog.contracts import crear_especialista, crear_servicio
from apps.commissions.contracts import crear_version
from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from apps.sales.persistence.models import LineaVenta
from apps.imports.domain.conversion import leer_fecha, leer_metodo, leer_monto
from apps.imports.domain.sugerencia import sugerir
from apps.imports.tests.test_revision import CLAVE, planilla
from apps.sales.contracts import cobros_confirmados
from shared import tenancy


class ConversionTests(SimpleTestCase):
    def test_montos_fechas_y_metodos(self):
        self.assertEqual(leer_monto("Bs 80,50"), Decimal("80.50"))
        self.assertEqual(leer_monto("1.200,00"), Decimal("1200.00"))
        self.assertEqual(leer_monto("80"), Decimal("80.00"))
        for dudoso in ("1.200", "ochenta", "-5", "", "12,345"):
            self.assertIsNone(leer_monto(dudoso), dudoso)
        self.assertEqual(leer_fecha("05/01/2026"), date(2026, 1, 5))
        self.assertEqual(leer_fecha("2026-01-05T00:00:00"), date(2026, 1, 5))
        self.assertIsNone(leer_fecha("31/02/2026"))
        self.assertEqual(leer_metodo(" qr "), "QR")
        self.assertEqual(leer_metodo("Transferencia"), "TRANSFERENCIA")
        self.assertIsNone(leer_metodo("fiado"))


class SugerenciaTests(SimpleTestCase):
    CATALOGO = {"p": "Pedicura", "m": "Manicura", "g": "Manicura gel"}

    def test_orden_nombre_alias_aproximado(self):
        self.assertEqual(sugerir("  MANICURA ", self.CATALOGO, {}), ("m", "CATALOGO"))
        self.assertEqual(sugerir("uñas pies", self.CATALOGO, {"unas pies": "p"}), ("p", "ALIAS"))
        self.assertEqual(sugerir("PEDI", self.CATALOGO, {}), ("p", "APROXIMADA"))
        self.assertIsNone(sugerir("tinte", self.CATALOGO, {}))

    def test_un_empate_no_se_adivina(self):
        self.assertIsNone(sugerir("mani", {"m": "Manicura", "g": "Manicura gel"}, {}))

    def test_un_alias_de_un_servicio_que_ya_no_existe_se_ignora(self):
        self.assertIsNone(sugerir("xyz", self.CATALOGO, {"xyz": "borrado"}))


ENCABEZADO = ["Fecha", "Servicio", "Especialista", "Monto", "Método de pago"]
MAPEO = [{"hoja": "Hoja", "fila_encabezado": 1,
          "columnas": {"fecha": "A", "servicio": "B", "especialista": "C", "monto": "D", "metodo_pago": "E"}}]


class BaseImportacion(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salon = crear_salon("Salón A (sintético)")
        for email, rol in (("admin@a.test", ADMINISTRADORA), ("esp@a.test", ESPECIALISTA)):
            usuario = crear_usuario(cls.salon, nombre=email, email=email, password=CLAVE, roles=[rol])
            if rol == ADMINISTRADORA:
                admin = usuario
        tenancy.activar(cls.salon, admin)
        cls.pedicura = crear_servicio(categoria="Uñas", nombre="Pedicura", precio_lista=Decimal("80")).id
        cls.marta = crear_especialista(nombre="Marta", sueldo_fijo=Decimal("0")).id
        crear_version(porcentaje=Decimal("0.35"), base="PRECIO_LISTA", desde=date(2026, 1, 1), motivo="inicial",
                      hoy=date(2026, 1, 1))
        tenancy.limpiar()

    def tearDown(self):
        tenancy.limpiar()

    def auth(self, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def cargar(self, *filas, mapeo=MAPEO):
        datos = {"archivo": SimpleUploadedFile("v.xlsx", planilla(ENCABEZADO, *filas)), "mapeo": json.dumps(mapeo)}
        r = self.client.post("/api/v1/importaciones/revision/", datos, **self.auth())
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def post(self, ruta, cuerpo, email="admin@a.test"):
        return self.client.post(f"/api/v1/importaciones/{ruta}", cuerpo, content_type="application/json",
                                **self.auth(email))

    def aceptar(self, revision, filas=None):
        ids = [f["id"] for f in (filas or revision["filas"])]
        r = self.post(f"{revision['id']}/filas/", {"filas": ids, "estado": "ACEPTADA", "servicio_id": str(self.pedicura)})
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def ventas(self):
        tenancy.activar(self.salon, None)
        try:
            return cobros_confirmados(date(2026, 1, 1), date(2026, 12, 31))
        finally:
            tenancy.limpiar()


class ConfirmacionTests(BaseImportacion):
    def test_cp05_pedi_con_y_sin_espacios_sugiere_el_mismo_servicio(self):
        r = self.cargar(["05/01/2026", " PEDI", "Marta", 80, "QR"], ["06/01/2026", "PEDI", "Marta", 80, "QR"])
        sugeridas = [f["sugerencia"] for f in r["filas"]]
        self.assertEqual([s["servicio_id"] for s in sugeridas], [str(self.pedicura)] * 2)
        self.assertEqual({f["estado"] for f in r["filas"]}, {"PENDIENTE"})

    def test_lo_aceptado_antes_se_sugiere_despues(self):
        self.aceptar(self.cargar(["05/01/2026", "pies spa", "Marta", 80, "QR"]))
        r = self.cargar(["07/01/2026", "PIES  SPA", "Marta", 80, "QR"])
        self.assertEqual(r["filas"][0]["sugerencia"]["origen"], "ALIAS")

    def test_confirmar_crea_las_ventas_una_sola_vez(self):
        r = self.cargar(["05/01/2026", "Pedicura", "marta", 80, "QR"], ["06/01/2026", "Pedicura", "Marta", 80, "efectivo"])
        self.aceptar(r)
        confirmado = self.post(f"{r['id']}/confirmar/", {})
        self.assertEqual(confirmado.status_code, 200, confirmado.content)
        self.assertEqual(confirmado.json()["ventas_creadas"], 2)
        self.assertEqual(confirmado.json()["estado"], "CONFIRMADA")
        self.assertEqual(len(self.ventas()), 2)
        self.assertEqual(self.post(f"{r['id']}/confirmar/", {}).status_code, 409)
        self.assertEqual(len(self.ventas()), 2)

    def test_el_metodo_que_falta_lo_elige_la_administradora_y_queda_registrado(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 80, None])
        self.aceptar(r)
        sin = self.post(f"{r['id']}/confirmar/", {}).json()
        self.assertEqual((sin["ventas_creadas"], sin["estado"]), (0, "EN_REVISION"))
        self.assertIn("método de pago", sin["filas"][0]["observacion"])
        self.aceptar(sin)
        con = self.post(f"{r['id']}/confirmar/", {"metodo_pago": "QR"}).json()
        self.assertEqual(con["ventas_creadas"], 1)
        self.assertIn("elegido al confirmar: QR", con["filas"][0]["observacion"])

    def test_una_fila_que_no_se_puede_convertir_queda_pendiente_con_la_causa(self):
        r = self.cargar(
            ["05/01/2026", "Pedicura", "Desconocida", 80, "QR"],
            ["05/01/2026", "Pedicura", "Marta", 95, "QR"],
            ["ayer", "Pedicura", "Marta", 80, "QR"],
            ["05/01/2025", "Pedicura", "Marta", 80, "QR"],
            ["05/01/2026", "Pedicura", "Marta", 80, "QR"],
        )
        self.aceptar(r)
        c = self.post(f"{r['id']}/confirmar/", {}).json()
        self.assertEqual(c["ventas_creadas"], 1)
        self.assertEqual(c["estado"], "EN_REVISION")
        causas = [f["observacion"] for f in c["filas"] if f["estado"] == "PENDIENTE"]
        self.assertEqual(len(causas), 4)
        for fragmento, causa in zip(("especialista", "precio del catálogo", "fecha", "comisión"), causas):
            self.assertIn(fragmento, causa)

    def test_una_fila_sin_especialista_lo_dice(self):
        r = self.cargar(["05/01/2026", "Pedicura", None, 80, "QR"])
        self.aceptar(r)
        c = self.post(f"{r['id']}/confirmar/", {}).json()
        self.assertEqual(c["filas"][0]["observacion"], "La fila no indica especialista: elíjala al confirmar.")

    def test_la_especialista_que_falta_se_elige_al_confirmar_y_queda_registrada(self):
        r = self.cargar(["05/01/2026", "Pedicura", None, 80, "QR"], ["05/01/2026", "Pedicura", "Desconocida", 80, "QR"])
        self.aceptar(r)
        ajena = {"especialista_sin_nombre": str(uuid.uuid4())}
        self.assertEqual(self.post(f"{r['id']}/confirmar/", ajena).status_code, 400)
        c = self.post(f"{r['id']}/confirmar/", {"especialista_sin_nombre": str(self.marta)}).json()
        self.assertEqual(c["ventas_creadas"], 1, c)  # un nombre no reconocido no se rellena con ella
        self.assertIn("Especialista elegida al confirmar: Marta", c["filas"][0]["observacion"])

    def test_un_precio_antiguo_se_acepta_solo_en_las_filas_marcadas(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 95, "QR"], ["06/01/2026", "Pedicura", "Marta", 70, "QR"])
        aceptada = self.aceptar(r)
        self.assertEqual([f["precio_distinto"] for f in aceptada["filas"]],
                         [{"planilla": "95.00", "catalogo": "80.00"}, {"planilla": "70.00", "catalogo": "80.00"}])
        marcada = aceptada["filas"][0]["id"]
        c = self.post(f"{r['id']}/confirmar/", {"precio_de_planilla": [marcada]}).json()
        self.assertEqual(c["ventas_creadas"], 1, c)
        self.assertIn("precio de la planilla (95.00)", c["filas"][0]["observacion"])
        self.assertIn("precio del catálogo", c["filas"][1]["observacion"])
        self.assertEqual([monto for *_, monto in self.ventas()], [Decimal("95.00")])

    def test_el_api_de_ventas_no_admite_fijar_el_precio(self):
        r = self.client.post("/api/v1/ventas/", {
            "uuid_cliente": str(uuid.uuid4()), "pagos": [{"metodo": "QR", "monto": "1.00"}],
            "lineas": [{"servicio_id": str(self.pedicura), "especialista_id": str(self.marta), "precio_historico": "1.00"}],
        }, content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 422, r.content)  # se ignora: el pago no cuadra con el precio del catálogo

    def test_la_especialista_se_puede_asignar_al_confirmar(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Martita", 80, "QR"])
        self.aceptar(r)
        c = self.post(f"{r['id']}/confirmar/", {"especialistas": {"Martita": str(self.marta)}}).json()
        self.assertEqual(c["ventas_creadas"], 1, c)

    def test_si_falla_a_mitad_no_queda_nada(self):
        from unittest.mock import patch
        from apps.imports.services import confirmacion

        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 80, "QR"], ["06/01/2026", "Pedicura", "Marta", 80, "QR"])
        self.aceptar(r)
        real, llamadas = confirmacion.ventas.registrar_venta, []

        def falla_en_la_segunda(**kwargs):
            llamadas.append(1)
            if len(llamadas) == 2:
                raise RuntimeError("corte simulado")
            return real(**kwargs)

        with patch.object(confirmacion.ventas, "registrar_venta", falla_en_la_segunda):
            with self.assertRaises(RuntimeError):
                self.post(f"{r['id']}/confirmar/", {})
        tenancy.limpiar()
        self.assertEqual(self.ventas(), [])

    def test_rechazar_pide_motivo_y_una_fila_importada_no_cambia(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 80, "QR"])
        fila = r["filas"][0]["id"]
        ruta = f"{r['id']}/filas/"
        self.assertEqual(self.post(ruta, {"filas": [fila], "estado": "RECHAZADA"}).status_code, 400)
        self.assertEqual(self.post(ruta, {"filas": [fila], "estado": "ACEPTADA"}).status_code, 400)
        self.aceptar(r)
        self.post(f"{r['id']}/confirmar/", {})
        cambio = self.post(ruta, {"filas": [fila], "estado": "RECHAZADA", "motivo": "x"})
        self.assertEqual(cambio.status_code, 409)

    def test_las_cargas_se_pueden_retomar(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 80, "QR"])
        lista = self.client.get("/api/v1/importaciones/", **self.auth()).json()
        self.assertEqual([(x["id"], x["estado"], x["nombre_archivo"]) for x in lista],
                         [(r["id"], "EN_REVISION", "v.xlsx")])
        detalle = self.client.get(f"/api/v1/importaciones/{r['id']}/", **self.auth()).json()
        self.assertEqual(detalle["mapeo"]["Hoja"]["monto"], "D")

    def test_solo_la_administradora(self):
        r = self.cargar(["05/01/2026", "Pedicura", "Marta", 80, "QR"])
        self.assertEqual(self.post(f"{r['id']}/confirmar/", {}, "esp@a.test").status_code, 403)
        self.assertEqual(self.post(f"{r['id']}/filas/", {}, "esp@a.test").status_code, 403)


class CombosTests(BaseImportacion):
    """F06-T3: la administradora divide la fila; la diferencia contra el precio de lista es descuento."""

    def setUp(self):
        tenancy.activar(self.salon, None)
        self.cejas = crear_servicio(categoria="Rostro", nombre="Cejas", precio_lista=Decimal("60")).id
        tenancy.limpiar()

    def partes(self, pedicura="70.00", cejas="50.00"):
        return [{"servicio_id": str(self.pedicura), "monto": pedicura}, {"servicio_id": str(self.cejas), "monto": cejas}]

    def dividir(self, revision, partes, indice=0):
        fila = revision["filas"][indice]["id"]
        return self.post(f"{revision['id']}/filas/{fila}/division/", {"partes": partes})

    def combo(self, monto=120, fecha="05/01/2026"):
        return self.cargar([fecha, "Pedi + cejas", "Marta", monto, "QR"])

    def test_la_division_debe_sumar_el_monto_y_no_superar_el_precio_de_lista(self):
        r = self.combo()
        for partes in (self.partes(cejas="40.00"), self.partes("90.00", "30.00"), self.partes("120.00", "0.00"),
                       self.partes()[:1]):
            self.assertEqual(self.dividir(r, partes).status_code, 400, partes)

    def test_confirma_una_venta_con_una_linea_por_servicio_y_la_diferencia_como_descuento(self):
        r = self.combo()
        dividida = self.dividir(r, self.partes())
        self.assertEqual(dividida.status_code, 200, dividida.content)
        fila = dividida.json()["filas"][0]
        self.assertEqual((fila["estado"], [p["nombre"] for p in fila["division"]], fila["precio_distinto"]),
                         ("ACEPTADA", ["Pedicura", "Cejas"], None))
        c = self.post(f"{r['id']}/confirmar/", {}).json()
        self.assertEqual(c["ventas_creadas"], 1, c)
        tenancy.activar(self.salon, None)
        lineas = {(str(l.precio_lista), str(l.descuento), str(l.importe_cobrado), l.motivo_descuento)
                  for l in LineaVenta.objects.filter(venta_id=c["filas"][0]["venta_id"])}
        tenancy.limpiar()
        self.assertEqual(lineas, {("80.00", "10.00", "70.00", "Combo importado"),
                                  ("60.00", "10.00", "50.00", "Combo importado")})

    def test_la_division_se_recuerda_y_solo_se_sugiere(self):
        self.dividir(self.combo(), self.partes())
        otra = self.cargar(["06/01/2026", " pedi + CEJAS", "Marta", 120, "QR"])["filas"][0]
        self.assertEqual((otra["estado"], otra["sugerencia"], otra["monto"]), ("PENDIENTE", None, "120.00"))
        self.assertEqual([(p["servicio_id"], p["monto"]) for p in otra["division_sugerida"]],
                         [(str(self.pedicura), "70.00"), (str(self.cejas), "50.00")])

    def test_deshacer_borra_la_division(self):
        r = self.combo()
        self.dividir(r, self.partes())
        fila = self.post(f"{r['id']}/filas/", {"filas": [r["filas"][0]["id"]], "estado": "PENDIENTE"}).json()["filas"][0]
        self.assertIsNone(fila["division"])
