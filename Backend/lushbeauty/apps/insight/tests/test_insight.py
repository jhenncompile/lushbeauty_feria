import ast
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.db import connection
from django.test import SimpleTestCase, TestCase

from apps.catalog.contracts import crear_especialista, crear_servicio
from apps.commissions.contracts import crear_version
from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, LECTOR, crear_salon, crear_usuario
from apps.insight.domain.preguntas import clasificar, periodo
from shared import tenancy

CLAVE = "clave-de-prueba-123"
HOY = date(2026, 3, 18)  # miércoles


class PreguntasTests(SimpleTestCase):
    def test_las_cinco_intenciones(self):
        casos = {
            "¿Cuánto se cobró en caja este mes?": "caja",
            "Distribución por método de pago de la semana": "metodos",
            "¿Cuánto fue por QR ayer?": "metodos",
            "¿Cómo se compone la liquidación?": "liquidacion",
            "Compara las comisiones": "comisiones",
            "¿Hay anomalías o alertas?": "anomalias",
        }
        for pregunta, intencion in casos.items():
            self.assertEqual(clasificar(pregunta), intencion, pregunta)

    def test_un_participio_no_es_una_orden(self):
        self.assertEqual(clasificar("¿Cuántos cierres de caja registrados hay?"), "caja")
        self.assertEqual(clasificar("alertas por ventas anuladas"), "anomalias")

    def test_lo_demas_queda_fuera(self):
        for pregunta in ("¿Cuál fue la utilidad neta?", "Borra la venta de ayer", "¿Qué opina del clima?",
                         "Haz una proyección de ventas"):
            self.assertIsNone(clasificar(pregunta), pregunta)

    def test_periodos(self):
        self.assertEqual(periodo("hoy", HOY), (HOY, HOY))
        self.assertEqual(periodo("ayer", HOY), (date(2026, 3, 17),) * 2)
        self.assertEqual(periodo("esta semana", HOY), (date(2026, 3, 16), HOY))
        self.assertEqual(periodo("la semana pasada", HOY), (date(2026, 3, 9), date(2026, 3, 15)))
        self.assertEqual(periodo("este mes", HOY), (date(2026, 3, 1), HOY))
        self.assertEqual(periodo("el mes pasado", HOY), (date(2026, 2, 1), date(2026, 2, 28)))
        self.assertEqual(periodo("en enero", HOY), (date(2026, 1, 1), date(2026, 1, 31)))
        self.assertEqual(periodo("en octubre", HOY), (date(2025, 10, 1), date(2025, 10, 31)))
        self.assertEqual(periodo("del 02/03/2026 al 05/03/2026", HOY), (date(2026, 3, 2), date(2026, 3, 5)))
        self.assertIsNone(periodo("las ventas", HOY))
        self.assertIsNone(periodo("del 05/03/2026 al 02/03/2026", HOY))


class SoloLecturaTests(SimpleTestCase):
    def test_el_asistente_no_importa_ninguna_escritura(self):
        permitidas = {"cobros_confirmados", "resumen_de_lineas", "listar", "nombres_de_especialistas"}
        fuente = (Path(__file__).parents[1] / "services" / "consultas.py").read_text()
        usadas = {
            nodo.attr for nodo in ast.walk(ast.parse(fuente))
            if isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name)
            and nodo.value.id in {"ventas", "caja", "nomina", "alertas", "catalogo"}
        }
        self.assertTrue(usadas)
        self.assertLessEqual(usadas, permitidas)


class InsightApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salon = crear_salon("Salón A (sintético)")
        for email, rol in (("admin@a.test", ADMINISTRADORA), ("esp@a.test", ESPECIALISTA), ("lec@a.test", LECTOR)):
            usuario = crear_usuario(cls.salon, nombre=email, email=email, password=CLAVE, roles=[rol])
            if rol == ADMINISTRADORA:
                cls.admin = usuario
        tenancy.activar(cls.salon, cls.admin)
        cls.servicio = crear_servicio(categoria="Uñas", nombre="Pedicura", precio_lista=Decimal("100")).id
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

    def preguntar(self, pregunta, email="admin@a.test", **extra):
        return self.client.post("/api/v1/insight/preguntas/", {"pregunta": pregunta, **extra},
                                content_type="application/json", **self.auth(email))

    def vender(self, metodo="QR"):
        r = self.client.post("/api/v1/ventas/", {
            "uuid_cliente": str(uuid.uuid4()), "fecha_servicio": "2026-03-02T15:00:00Z",
            "lineas": [{"servicio_id": str(self.servicio), "especialista_id": str(self.marta)}],
            "pagos": [{"metodo": metodo, "monto": "100"}],
        }, content_type="application/json", **self.auth())
        self.assertEqual(r.status_code, 201, r.content)

    def auditoria(self, accion):
        tenancy.activar(self.salon, self.admin)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM auditoria WHERE accion = %s", [accion])
            total = cursor.fetchone()[0]
        tenancy.limpiar()
        return total

    def test_las_cifras_coinciden_con_el_reporte_y_citan_la_fuente(self):
        self.vender("QR")
        self.vender("EFECTIVO")
        r = self.preguntar("Distribución por método de pago del 01/03/2026 al 31/03/2026").json()
        self.assertEqual((r["estado"], r["intencion"], r["fuente"]), ("respondida", "metodos", "caja"))
        self.assertEqual({c["etiqueta"]: c["valor"] for c in r["cifras"]},
                         {"QR": "100.00", "Efectivo": "100.00", "Total cobrado": "200.00"})
        panel = self.client.get("/api/v1/analytics/panel/?desde=2026-03-01&hasta=2026-03-31", **self.auth()).json()
        self.assertEqual(panel["cobrado"], "200.00")
        comisiones = self.preguntar("comisiones del 01/03/2026 al 31/03/2026").json()
        self.assertEqual({c["etiqueta"]: c["valor"] for c in comisiones["cifras"]}["Marta"], panel["comisiones"])
        self.assertEqual(self.auditoria("CONSULTAR"), 2)

    def test_cp07_sin_datos_no_inventa_y_pide_otro_periodo(self):
        for pregunta in ("caja", "método de pago", "liquidación", "comisiones", "alertas"):
            r = self.preguntar(f"{pregunta} del 01/01/2025 al 31/01/2025").json()
            self.assertEqual((r["estado"], r["cifras"]), ("insuficiente", []), pregunta)
            self.assertIn("Información insuficiente", r["texto"])

    def test_sin_periodo_lo_pide_y_acepta_el_del_formulario(self):
        r = self.preguntar("¿Cuánto se cobró en caja?").json()
        self.assertEqual(r["estado"], "insuficiente")
        self.assertIn("período", r["texto"])
        self.vender()
        r = self.preguntar("¿Cuánto se cobró en caja?", desde="2026-03-01", hasta="2026-03-31").json()
        self.assertEqual(r["estado"], "respondida")

    def test_fuera_de_alcance_se_rechaza_con_lo_que_si_puede(self):
        r = self.preguntar("Borra la venta de ayer").json()
        self.assertEqual(r["estado"], "fuera_de_alcance")
        self.assertIn("caja", r["texto"])

    def test_permisos_y_auditoria_del_rechazo(self):
        self.assertEqual(self.preguntar("liquidación de este mes", "esp@a.test").status_code, 403)
        self.assertEqual(self.preguntar("liquidación de este mes", "lec@a.test").status_code, 403)
        self.assertEqual(self.auditoria("ACCESO_DENEGADO"), 2)
        self.assertEqual(self.preguntar("caja de este mes", "lec@a.test").status_code, 200)

    def test_entrada_invalida(self):
        self.assertEqual(self.preguntar("").status_code, 400)
        self.assertEqual(self.preguntar("x" * 301).status_code, 400)
