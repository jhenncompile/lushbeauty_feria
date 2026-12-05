from datetime import timedelta

from django.utils import timezone

from apps.audit.contracts import historial
from apps.catalog.contracts import obtener_servicio
from apps.recommendations.domain.recomendacion import ELEMENTOS
from apps.recommendations.tests.base import CicloDecisionTestCase, escenario
from shared import tenancy


class RecomendacionApiTests(CicloDecisionTestCase):
    def test_emite_los_seis_elementos_y_sugiere_sin_aplicar(self):
        self.nueva_decision()
        self.assertEqual(self.enviar("get", self.url + "recomendacion/").status_code, 404)
        r = self.recomendar()
        self.assertEqual(r.status_code, 201, r.content)
        cuerpo = r.json()
        self.assertTrue(all(cuerpo[elemento] for elemento in ELEMENTOS))
        self.assertEqual((cuerpo["estado_evidencia"], cuerpo["faltantes"]), ("COMPLETA", []))
        sugerida = cuerpo["alternativa_sugerida"]
        self.assertEqual((sugerida["nombres"], sugerida["requiere_aprobacion"]), (["A"], True))
        self.assertEqual(cuerpo["procedencia"]["catalogo"]["precio_lista_vigente"], "120.00")
        self.assertIn("utilidad neta", " ".join(cuerpo["supuestos_y_limites"]["limites"]))
        self.assertEqual(self.enviar("get", self.url + "recomendacion/").json(), cuerpo)

    def test_sin_costos_responde_evidencia_insuficiente_y_que_falta(self):
        self.nueva_decision(
            escenario("A", "0", 100, (4, 5, 5, 5), costo=None),
            escenario("B", "0.05", 110, (3, 4, 4, 4)),
            escenario("C", "0.10", 130, (5, 3, 2, 3)),
        )
        cuerpo = self.recomendar().json()
        self.assertEqual(cuerpo["estado_evidencia"], "INSUFICIENTE")
        self.assertEqual(cuerpo["faltantes"], [{"escenario": "A", "dato": "costo_materiales"}])
        self.assertEqual(cuerpo["alternativa_sugerida"]["nombres"], [])
        self.assertEqual(cuerpo["alternativas_y_criterios"]["ranking"], [])
        self.assertIn("insuficiente", cuerpo["alternativa_sugerida"]["texto"].lower())

    def test_cambiar_escenarios_o_pesos_anula_la_recomendacion(self):
        self.nueva_decision()
        self.recomendar()
        self.enviar("post", self.url + "escenarios/", escenario("D", "0.20", 150, (2, 2, 2, 2)))
        self.assertEqual(self.enviar("get", self.url + "recomendacion/").status_code, 404)
        self.recomendar()
        pesos = {"contribucion": "0.75", "liquidez": "0.10", "riesgo": "0.10", "facilidad": "0.05"}
        self.assertEqual(self.enviar("put", self.url + "pesos/", pesos).status_code, 200)
        r = self.aprobar()
        self.assertEqual((r.status_code, r.json()["codigo"]), (422, "sin_recomendacion"), r.content)

    def test_dss_cp06_solo_la_administradora_aprueba_y_nada_se_aplica(self):
        decision_id = self.nueva_decision()
        self.recomendar()
        for ruta in ("aprobar/", "rechazar/", "recomendacion/"):
            self.assertEqual(self.enviar("post", self.url + ruta, {}, "esp@a.test").status_code, 403, ruta)
        self.assertEqual(self.aprobar(email="admin@b.test").status_code, 404)
        with tenancy.en_salon(self.salon):
            antes = {h.id for h in historial(limite=500)}
        r = self.aprobar("C")  # la decisión final puede diferir de la sugerencia
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual((cuerpo["estado"], cuerpo["escenario_elegido_id"], cuerpo["aprobada_por"]),
                         ("APROBADA", self.ids["C"], str(self.admin)))
        self.assertEqual((cuerpo["valor_esperado"], cuerpo["id"]), ("5980.00", decision_id))
        with tenancy.en_salon(self.salon):
            nuevas = [(h.entidad, h.accion) for h in historial(limite=500) if h.id not in antes]
            self.assertEqual([n for n in nuevas if n[1] != "INICIAR_SESION"], [("decision", "APROBAR")])
            self.assertEqual(str(obtener_servicio(self.servicio.id).precio_lista), "120.00")
        self.assertEqual(self.aprobar().status_code, 409)
        self.assertEqual(self.recomendar().status_code, 409)

    def test_aprobar_exige_motivo_fecha_y_escenario_elegible(self):
        self.nueva_decision(
            escenario("A", "0", 100, (4, 5, 5, 5)), escenario("B", "0.05", 110, (3, 4, 4, 4)),
            escenario("X", "0.60", 500, (5, 5, 5, 5)),
        )
        self.recomendar()
        ayer = (timezone.localdate() - timedelta(days=1)).isoformat()
        for cambios in ({"motivo": " "}, {"fecha_revision": ayer}, {"fecha_revision": None},
                        {"escenario_id": "00000000-0000-0000-0000-000000000000"}):
            self.assertIn(self.aprobar(**cambios).status_code, (400, 422), cambios)
        r = self.aprobar("X")
        self.assertEqual((r.status_code, r.json()["codigo"]), (422, "escenario_excluido"))

    def test_rechazar_cierra_la_decision(self):
        self.nueva_decision()
        r = self.enviar("post", self.url + "rechazar/", {"motivo": "No conviene ahora."})
        self.assertEqual((r.status_code, r.json()["estado"], r.json()["motivo"]),
                         (200, "RECHAZADA", "No conviene ahora."), r.content)
        self.assertEqual(self.aprobar().status_code, 409)
