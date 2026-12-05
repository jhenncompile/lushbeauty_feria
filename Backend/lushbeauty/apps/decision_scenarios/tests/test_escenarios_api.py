from django.db import DatabaseError, transaction
from django.test import TestCase

from apps.audit.contracts import historial
from apps.catalog.contracts import crear_servicio, obtener_servicio
from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from shared import tenancy


URL = "/api/v1/decisiones/"
CLAVE = "clave-de-prueba-123"


def escenario(nombre, descuento="0", cantidad=100, **cambios):
    return {
        "nombre": nombre, "precio_lista": "120.00", "tasa_descuento": descuento, "tasa_comision": "0.35",
        "base_comision": "PRECIO_LISTA", "costo_materiales": "20.00", "cantidad_supuesta": cantidad,
        "puntaje_contribucion": "3", "puntaje_liquidez": "3", "puntaje_riesgo": "3", "puntaje_facilidad": "3",
        **cambios,
    }


class EscenariosApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salon = crear_salon("Salón A (sintético)")
        otro = crear_salon("Salón B (sintético)")
        cls.admin = crear_usuario(cls.salon, nombre="A", email="admin@a.test", password=CLAVE, roles=[ADMINISTRADORA])
        crear_usuario(cls.salon, nombre="E", email="esp@a.test", password=CLAVE, roles=[ESPECIALISTA])
        crear_usuario(otro, nombre="B", email="admin@b.test", password=CLAVE, roles=[ADMINISTRADORA])
        with tenancy.en_salon(cls.salon):
            cls.servicio = crear_servicio(categoria="Uñas", nombre="Servicio demo", precio_lista="120.00")

    def tearDown(self):
        tenancy.limpiar()

    def auth(self, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def enviar(self, metodo, url, cuerpo=None, email="admin@a.test"):
        extra = self.auth(email)
        if cuerpo is not None:
            extra["data"] = cuerpo
            extra["content_type"] = "application/json"
        return getattr(self.client, metodo)(url, **extra)

    def crear(self, escenarios=None, **cambios):
        cuerpo = {
            "servicio_id": str(self.servicio.id), "tipo": "DESCUENTO", "titulo": "Descuento de prueba",
            "supuestos": "Volúmenes supuestos, no observados.",
            "escenarios": escenarios or [
                escenario("A"), escenario("B", "0.05", 110), escenario("C", "0.10", 130)],
            **cambios,
        }
        return self.enviar("post", URL, cuerpo)

    def test_compara_tres_escenarios_con_equilibrio_y_trazabilidad(self):
        creada = self.crear()
        self.assertEqual(creada.status_code, 201, creada.content)
        url = f"{URL}{creada.json()['id']}/"
        a = creada.json()["escenarios"][0]
        cuerpo = self.enviar("get", f"{url}?referencia={a['id']}").json()
        self.assertEqual((cuerpo["estado"], cuerpo["naturaleza"], cuerpo["creada_por"]),
                         ("EN_ANALISIS", "SIMULACION", str(self.admin)))
        self.assertEqual([e["resultados"]["contribucion_total"] for e in cuerpo["escenarios"]],
                         ["5800.00", "5720.00", "5980.00"])
        self.assertEqual([e["volumen_minimo"]["cantidad_minima"] for e in cuerpo["escenarios"]], [100, 112, 127])
        self.assertIn("capacidad", cuerpo["escenarios"][2]["volumen_minimo"]["advertencia"])
        for e in cuerpo["escenarios"]:
            self.assertEqual(e["registro"]["creado_por"], str(self.admin))
            self.assertTrue(e["registro"]["creado_en"])
        lista = self.enviar("get", URL).json()
        self.assertEqual([(d["id"], d["cantidad_escenarios"]) for d in lista], [(cuerpo["id"], 3)])

    def test_dss_cp04_guardar_solo_escribe_decision_y_escenarios(self):
        with tenancy.en_salon(self.salon):
            antes = {h.id for h in historial(limite=500)}
        self.assertEqual(self.crear().status_code, 201)
        with tenancy.en_salon(self.salon):
            nuevas = [h for h in historial(limite=500) if h.id not in antes and h.accion == "CREAR"]
            self.assertEqual(sorted(h.entidad for h in nuevas), ["decision", "escenario", "escenario", "escenario"])
            otras = [h for h in historial(limite=500) if h.id not in antes and h.accion in ("MODIFICAR", "ELIMINAR")]
            self.assertEqual(otras, [])
            self.assertEqual(str(obtener_servicio(self.servicio.id).precio_lista), "120.00")

    def test_sin_costo_informa_evidencia_insuficiente(self):
        r = self.crear([escenario("A", costo_materiales=None), escenario("B"), escenario("C")])
        a = r.json()["escenarios"][0]["resultados"]
        self.assertEqual((a["contribucion_unitaria"], a["contribucion_total"], a["evidencia"], a["faltantes"]),
                         (None, None, "INSUFICIENTE", ["costo_materiales"]))
        self.assertEqual(r.json()["escenarios"][1]["resultados"]["evidencia"], "COMPLETA")

    def test_cada_puntaje_admite_una_justificacion_opcional(self):
        creada = self.crear([
            escenario("A", justificaciones={"liquidez": "  La mayoría paga por QR.  ", "riesgo": "  "}),
            escenario("B"), escenario("C"),
        ]).json()
        a, b = creada["escenarios"][:2]
        self.assertEqual((a["justificaciones"], b["justificaciones"]), ({"liquidez": "La mayoría paga por QR."}, {}))
        for mala in ({"precio": "no es un criterio"}, {"riesgo": "x" * 301}):
            respuesta = self.crear([escenario("A", justificaciones=mala), escenario("B"), escenario("C")])
            self.assertEqual(respuesta.status_code, 400)

    def test_agrega_y_edita_un_escenario(self):
        decision = self.crear().json()
        base = f"{URL}{decision['id']}/escenarios/"
        nueva = self.enviar("post", base, escenario("D", "0.20", 150))
        self.assertEqual((nueva.status_code, len(nueva.json()["escenarios"])), (201, 4), nueva.content)
        c = decision["escenarios"][2]
        editada = self.enviar("put", f"{base}{c['id']}/", escenario("C", "0.10", 200))
        self.assertEqual(editada.status_code, 200, editada.content)
        despues = editada.json()["escenarios"][2]
        self.assertEqual((despues["cantidad_supuesta"], despues["resultados"]["contribucion_total"]), (200, "9200.00"))
        self.assertEqual(despues["registro"]["modificado_por"], str(self.admin))
        repetido = self.enviar("put", f"{base}{c['id']}/", escenario("A"))
        self.assertEqual((repetido.status_code, repetido.json()["codigo"]), (422, "nombre_repetido"))

    def test_rechaza_entradas_invalidas_sin_guardar(self):
        casos = [
            {"escenarios": [escenario("A"), escenario("B")]},
            {"escenarios": [escenario("A"), escenario("A "), escenario("C")]},
            {"escenarios": [escenario(str(i)) for i in range(11)]},
            {"escenarios": [escenario("A", "1.5"), escenario("B"), escenario("C")]},
            {"escenarios": [escenario("A", puntaje_riesgo="6"), escenario("B"), escenario("C")]},
            {"servicio_id": "00000000-0000-0000-0000-000000000000"},
            {"tipo": "OTRO"}, {"supuestos": " "},
        ]
        for cambios in casos:
            with self.subTest(cambios=str(cambios)[:60]):
                self.assertIn(self.crear(**cambios).status_code, (400, 422))
        self.assertEqual(self.enviar("get", URL).json(), [])

    def test_aisla_por_salon_y_exige_permiso(self):
        decision = self.crear().json()
        url = f"{URL}{decision['id']}/"
        self.assertEqual(self.enviar("get", url, email="admin@b.test").status_code, 404)
        self.assertEqual(self.enviar("get", URL, email="admin@b.test").json(), [])
        self.assertEqual(self.enviar("post", f"{url}escenarios/", escenario("D"), "admin@b.test").status_code, 404)
        self.assertEqual(self.enviar("get", url, email="esp@a.test").status_code, 403)
        self.assertEqual(self.enviar("get", f"{url}?referencia=no-es-uuid").status_code, 400)

    def test_una_decision_tomada_congela_sus_escenarios(self):
        from apps.decision_scenarios.persistence.models import Decision, Escenario

        decision = self.crear().json()
        with tenancy.en_salon(self.salon):
            Decision.objects.filter(id=decision["id"]).update(estado="RECHAZADA")
        r = self.enviar("post", f"{URL}{decision['id']}/escenarios/", escenario("D"))
        self.assertEqual((r.status_code, r.json()["codigo"]), (409, "decision_tomada"))
        with tenancy.en_salon(self.salon), self.assertRaises(DatabaseError), transaction.atomic():
            Escenario.objects.filter(decision_id=decision["id"]).update(cantidad_supuesta=1)
