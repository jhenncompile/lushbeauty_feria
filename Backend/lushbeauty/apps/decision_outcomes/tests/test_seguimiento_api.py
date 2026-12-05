from apps.recommendations.tests.base import CicloDecisionTestCase


class SeguimientoApiTests(CicloDecisionTestCase):
    def seguimiento(self, email="admin@a.test", **cambios):
        cuerpo = {"valor_observado": "5400.00", "comentario": "Hubo un feriado; se mantiene la política."}
        return self.enviar("post", self.url + "seguimiento/", {**cuerpo, **cambios}, email)

    def test_dss_cp07_registra_lo_observado_sin_reescribir_lo_aprobado(self):
        decision_id = self.nueva_decision()
        antes_de_aprobar = self.seguimiento()
        self.assertEqual((antes_de_aprobar.status_code, antes_de_aprobar.json()["codigo"]), (409, "no_aprobada"))
        recomendacion = self.recomendar().json()
        aprobada = self.aprobar("A").json()
        self.assertEqual(self.seguimiento("esp@a.test").status_code, 403)
        self.assertEqual(self.seguimiento(comentario=" ").status_code, 400)
        r = self.seguimiento()
        self.assertEqual(r.status_code, 200, r.content)
        cuerpo = r.json()
        self.assertEqual((cuerpo["estado"], cuerpo["valor_esperado"], cuerpo["valor_observado"]),
                         ("REVISADA", "5800.00", "5400.00"))
        for campo in ("escenario_elegido_id", "aprobada_por", "aprobada_en", "motivo", "fecha_revision"):
            self.assertEqual(cuerpo[campo], aprobada[campo], campo)
        self.assertEqual(cuerpo["recomendacion"], recomendacion)
        self.assertEqual(self.seguimiento().status_code, 409)

        bitacora = self.enviar("get", "/api/v1/decisiones/bitacora/").json()
        fila = bitacora["decisiones"][0]
        self.assertEqual((fila["id"], fila["diferencia"], fila["escenario_elegido"]), (decision_id, "-400.00", "A"))
        self.assertIn("no demuestra", bitacora["nota"])
        self.assertEqual(self.enviar("get", "/api/v1/decisiones/bitacora/", email="admin@b.test").json()["decisiones"], [])
