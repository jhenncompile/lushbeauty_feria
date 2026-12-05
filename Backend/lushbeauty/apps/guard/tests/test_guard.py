import uuid
from datetime import date
from decimal import Decimal

from django.db import connection
from django.test import SimpleTestCase, TestCase

from apps.cashier.contracts import Declaracion, registrar_cierre
from apps.catalog.contracts import crear_especialista, crear_servicio
from apps.commissions.contracts import crear_version
from apps.guard.domain import reglas
from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from shared import tenancy

CLAVE = "clave-de-prueba-123"
D = Decimal


class ReglasTests(SimpleTestCase):
    def test_descuento_sobre_el_umbral_lleva_regla_valor_y_umbral(self):
        h = reglas.descuento_excedido("l1", precio_lista=D("100"), cantidad=1, descuento=D("15"), umbral=D("0.10"))
        self.assertEqual((h.tipo, h.entidad, h.detalle["valor"], h.detalle["umbral"]),
                         ("DESCUENTO_EXCEDIDO", "linea_venta", "0.1500", "0.10"))
        self.assertIsNone(reglas.descuento_excedido("l1", precio_lista=D("100"), cantidad=1, descuento=D("10"),
                                                    umbral=D("0.10")))

    def test_pagos_y_caja(self):
        self.assertIsNone(reglas.pago_descuadrado("v", cobrado=D("80"), pagado=D("80.00")))
        self.assertEqual(reglas.pago_descuadrado("v", cobrado=D("80"), pagado=D("70")).detalle["valor"], "70")
        self.assertIsNone(reglas.diferencia_caja("c", esperado=D("5"), declarado=D("5"), justificacion=None))
        self.assertEqual(reglas.diferencia_caja("c", esperado=D("100"), declarado=D("95"), justificacion="x")
                         .detalle["valor"], "-5")

    def test_ninguna_descripcion_acusa_a_nadie(self):
        hallazgos = [
            reglas.sin_catalogo("l", "s"), reglas.edicion_tardia("l", "liq"), reglas.clave_repetida("v"),
        ]
        texto = " ".join(h.detalle["descripcion"] for h in hallazgos).lower()
        for palabra in ("fraude", "robo", "indebid", "culpa", "sospech"):
            self.assertNotIn(palabra, texto)


class GuardApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salon = crear_salon("Salón A (sintético)")
        otro = crear_salon("Salón B (sintético)")
        usuarios = {}
        for salon, email, rol in ((cls.salon, "admin@a.test", ADMINISTRADORA), (cls.salon, "esp@a.test", ESPECIALISTA),
                                  (otro, "admin@b.test", ADMINISTRADORA)):
            usuarios[email] = crear_usuario(salon, nombre=email, email=email, password=CLAVE, roles=[rol])
        cls.admin = usuarios["admin@a.test"]
        tenancy.activar(cls.salon, cls.admin)
        cls.servicio = crear_servicio(categoria="Uñas", nombre="Pedicura", precio_lista=D("100")).id
        cls.marta = crear_especialista(nombre="Marta", sueldo_fijo=D("0")).id
        crear_version(porcentaje=D("0.35"), base="PRECIO_LISTA", desde=date(2026, 1, 1), motivo="inicial",
                      hoy=date(2026, 1, 1))
        tenancy.limpiar()

    def tearDown(self):
        tenancy.limpiar()

    def auth(self, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def post(self, ruta, cuerpo, email="admin@a.test"):
        return self.client.post(f"/api/v1/{ruta}", cuerpo, content_type="application/json", **self.auth(email))

    def vender(self, descuento="0", clave=None):
        monto = str(D("100") - D(descuento))
        return self.post("ventas/", {
            "uuid_cliente": clave or str(uuid.uuid4()), "fecha_servicio": "2026-03-02T15:00:00Z",
            "lineas": [{"servicio_id": str(self.servicio), "especialista_id": str(self.marta),
                        "descuento": descuento, "motivo_descuento": "promo" if D(descuento) else None}],
            "pagos": [{"metodo": "EFECTIVO", "monto": monto}],
        })

    def analizar(self, email="admin@a.test"):
        return self.post("alertas/analizar/", {"desde": "2026-03-01", "hasta": "2026-03-31"}, email)

    def lista(self, email="admin@a.test"):
        return self.client.get("/api/v1/alertas/", **self.auth(email))

    def contabilidad(self):
        tenancy.activar(self.salon, self.admin)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*), coalesce(sum(importe_cobrado), 0) FROM linea_venta")
            lineas = cursor.fetchone()
            cursor.execute("SELECT count(*), coalesce(sum(monto), 0) FROM pago")
            pagos = cursor.fetchone()
        tenancy.limpiar()
        return lineas, pagos

    def test_genera_alertas_una_sola_vez_sin_tocar_la_contabilidad(self):
        self.assertEqual(self.vender("20").status_code, 201)
        self.assertEqual(self.vender().status_code, 201)
        tenancy.activar(self.salon, self.admin)
        registrar_cierre(date(2026, 3, 2), [Declaracion("EFECTIVO", D("170"), "faltó cambio")], usuario_id=self.admin)
        tenancy.limpiar()
        antes = self.contabilidad()
        r = self.analizar()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["nuevas"], 2)
        self.assertEqual(self.analizar().json()["nuevas"], 0)
        self.assertEqual(self.contabilidad(), antes)
        alertas = {a["tipo"]: a for a in self.lista().json()}
        self.assertEqual(set(alertas), {"DESCUENTO_EXCEDIDO", "DIFERENCIA_CAJA"})
        descuento = alertas["DESCUENTO_EXCEDIDO"]
        self.assertEqual((descuento["estado"], descuento["detalle"]["valor"], descuento["detalle"]["umbral"]),
                         ("PENDIENTE", "0.2000", "0.10"))
        tenancy.activar(self.salon, self.admin)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM evento_outbox WHERE tipo = 'alerta.creada'")
            self.assertEqual(cursor.fetchone()[0], 2)

    def test_un_reintento_con_la_misma_clave_y_otro_contenido_se_marca(self):
        clave = str(uuid.uuid4())
        self.assertEqual(self.vender(clave=clave).status_code, 201)
        self.assertEqual(self.vender(clave=clave).status_code, 200)
        self.assertEqual(self.analizar().json()["nuevas"], 0)
        self.assertEqual(self.vender("5", clave=clave).status_code, 200)
        self.assertEqual(self.analizar().json()["nuevas"], 1)
        self.assertEqual(self.lista().json()[0]["tipo"], "CLAVE_REPETIDA")

    def test_marcar_como_revisada_con_permiso_y_por_salon(self):
        self.vender("20")
        self.analizar()
        alerta = self.lista().json()[0]["id"]
        self.assertEqual(self.analizar("esp@a.test").status_code, 403)
        self.assertEqual(self.lista("esp@a.test").status_code, 403)
        self.assertEqual(self.lista("admin@b.test").json(), [])
        self.assertEqual(self.post(f"alertas/{alerta}/revisar/", {}, "admin@b.test").status_code, 404)
        r = self.post(f"alertas/{alerta}/revisar/", {})
        self.assertEqual((r.status_code, r.json()["estado"]), (200, "REVISADA"))
        self.assertEqual(r.json()["revisada_por"], str(self.admin))

    def test_el_rango_se_valida(self):
        r = self.post("alertas/analizar/", {"desde": "2026-03-31", "hasta": "2026-03-01"})
        self.assertEqual(r.status_code, 400)
