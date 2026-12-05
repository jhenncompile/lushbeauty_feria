from django.test import TestCase

from apps.catalog.contracts import crear_servicio
from apps.decision_scenarios.contracts import crear_decision
from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from shared import tenancy


CLAVE = "clave-de-prueba-123"


def escenario(nombre, descuento, cantidad, puntajes, costo="20.00"):
    return {
        "nombre": nombre, "precio_lista": "120.00", "tasa_descuento": descuento, "tasa_comision": "0.35",
        "base_comision": "PRECIO_LISTA", "costo_materiales": costo, "cantidad_supuesta": cantidad,
        **dict(zip(("puntaje_contribucion", "puntaje_liquidez", "puntaje_riesgo", "puntaje_facilidad"), puntajes)),
    }


class MatrizApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        salon = crear_salon("Salón A (sintético)")
        otro = crear_salon("Salón B (sintético)")
        admin = crear_usuario(salon, nombre="A", email="admin@a.test", password=CLAVE, roles=[ADMINISTRADORA])
        crear_usuario(salon, nombre="E", email="esp@a.test", password=CLAVE, roles=[ESPECIALISTA])
        crear_usuario(otro, nombre="B", email="admin@b.test", password=CLAVE, roles=[ADMINISTRADORA])
        with tenancy.en_salon(salon, admin):
            servicio = crear_servicio(categoria="Uñas", nombre="Servicio demo", precio_lista="120.00")
            decision = crear_decision(
                servicio_id=servicio.id, tipo="DESCUENTO", titulo="Demo", supuestos="Volúmenes supuestos.",
                escenarios=[
                    escenario("A", "0", 100, (4, 5, 5, 5)),
                    escenario("B", "0.05", 110, (3, 4, 4, 4)),
                    escenario("C", "0.10", 130, (5, 3, 2, 3)),
                    escenario("Excedido", "0.60", 500, (5, 5, 5, 5)),
                ],
            )
        cls.url = f"/api/v1/decisiones/{decision['id']}/"
        cls.ids = {e["nombre"]: e["id"] for e in decision["escenarios"]}

    def tearDown(self):
        tenancy.limpiar()

    def enviar(self, metodo, ruta, cuerpo=None, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        extra = {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}
        if cuerpo is not None:
            extra.update(data=cuerpo, content_type="application/json")
        return getattr(self.client, metodo)(self.url + ruta, **extra)

    def test_matriz_con_exclusion_y_sensibilidad_visible(self):
        r = self.enviar("get", "matriz/?peso_contribucion=0.75")
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual([(f["nombre"], f["puntaje"]) for f in cuerpo["ranking"]],
                         [("A", "4.60"), ("B", "3.60"), ("C", "3.60")])
        self.assertEqual([e["nombre"] for e in cuerpo["excluidas"]], ["Excedido"])
        self.assertIn("50", cuerpo["excluidas"][0]["causa"])
        self.assertEqual((cuerpo["preferidas"], cuerpo["pesos"]["contribucion"]), (["A"], "0.4000"))
        s = cuerpo["sensibilidad_pesos"]
        self.assertTrue(s["cambia_la_preferida"])
        self.assertEqual(s["punto"]["preferidas"], ["C"])
        self.assertIn("de A a C", s["punto"]["explicacion"])
        self.assertEqual([t["preferidas"] for t in s["tramos"]], [["A"], ["A", "C"], ["C"]])

    def test_cambiar_pesos_exige_confirmar_la_normalizacion(self):
        pesos = {"contribucion": "0.75", "liquidez": "0.25", "riesgo": "0.20", "facilidad": "0.15"}
        r = self.enviar("put", "pesos/", pesos)
        self.assertEqual((r.status_code, r.json()["codigo"]), (422, "pesos_no_suman"), r.content)
        self.assertEqual(r.json()["pesos_normalizados"]["contribucion"], "0.5556")
        self.assertEqual(self.enviar("get", "matriz/").json()["pesos"]["contribucion"], "0.4000")
        confirmado = self.enviar("put", "pesos/", {**pesos, "normalizar": True})
        self.assertEqual(confirmado.status_code, 200, confirmado.content)
        self.assertEqual(confirmado.json()["pesos"]["contribucion"], "0.5556")

    def test_sensibilidad_a_la_demanda(self):
        r = self.enviar("get", f"sensibilidad-demanda/?escenario={self.ids['C']}")
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual((cuerpo["desde"], cuerpo["hasta"]), (90, 140))
        self.assertEqual([(t["desde"], t["hasta"], t["mayor_contribucion"]) for t in cuerpo["tramos"]],
                         [(90, 126, ["A"]), (127, 140, ["C"])])
        self.assertTrue(cuerpo["cambia"])
        self.assertIn("puntaje", cuerpo["nota"])
        for ruta in ("sensibilidad-demanda/", f"sensibilidad-demanda/?escenario={self.ids['C']}&desde=200&hasta=100",
                     "sensibilidad-demanda/?escenario=00000000-0000-0000-0000-000000000000"):
            self.assertIn(self.enviar("get", ruta).status_code, (400, 422), ruta)

    def test_aislamiento_y_permiso(self):
        self.assertEqual(self.enviar("get", "matriz/", email="admin@b.test").status_code, 404)
        self.assertEqual(self.enviar("get", "matriz/", email="esp@a.test").status_code, 403)
        pesos = {"contribucion": "1", "liquidez": "0", "riesgo": "0", "facilidad": "0"}
        self.assertEqual(self.enviar("put", "pesos/", pesos, "admin@b.test").status_code, 404)
        self.assertEqual(self.enviar("put", "pesos/", pesos, "esp@a.test").status_code, 403)

    def test_con_todo_el_peso_en_contribucion_no_hay_proporcion_que_repartir(self):
        pesos = {"contribucion": "1", "liquidez": "0", "riesgo": "0", "facilidad": "0"}
        r = self.enviar("put", "pesos/", pesos)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["preferidas"], ["C"])
        self.assertIn("no_disponible", r.json()["sensibilidad_pesos"])
