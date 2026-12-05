"""F13-T3: enlace temporal al comprobante; solo lo usa su destinataria, identificada, y vence."""

from django.test import override_settings

from apps.audit.persistence.models import Auditoria
from apps.notifications.persistence.models import EventoOutbox
from apps.payroll.tests.test_api_bd import LIST
from apps.payroll.tests.test_aprobacion import AprobarTestCase
from shared import tenancy

ENLACE = "/api/v1/nomina/mis-liquidaciones/enlace/"


class EnlaceTests(AprobarTestCase):
    def aprobar_la_de_paty(self):
        admin = self.login("admin@a.test")
        self.vender(admin)
        lid = self.borrador(admin)["id"]
        self.aprobar(admin, lid)
        with tenancy.en_salon(self.salon_a):
            (evento,) = EventoOutbox.objects.filter(tipo="liquidacion.aprobada")
        return admin, lid, evento.payload

    def pedir(self, auth, payload):
        token = payload["enlace"].removeprefix("/comprobante/")
        return self.client.get(f"{ENLACE}{token}/pdf/", **auth)

    def test_el_aviso_lleva_destinataria_y_enlace_sin_importes(self):
        _, _, payload = self.aprobar_la_de_paty()
        self.assertEqual(set(payload), {"periodo_inicio", "periodo_fin", "enlace", "destinatario_email"})
        self.assertEqual(payload["destinatario_email"], "esp@a.test")
        self.assertTrue(payload["enlace"].startswith("/comprobante/"))

    def test_su_destinataria_obtiene_el_pdf(self):
        _, _, payload = self.aprobar_la_de_paty()
        r = self.pedir(self.login("esp@a.test"), payload)
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "application/pdf"))

    def test_otra_persona_o_sin_sesion_no_lo_obtiene_y_queda_registrado(self):
        admin, _, payload = self.aprobar_la_de_paty()
        self.assertEqual(self.pedir(admin, payload).status_code, 403)
        self.assertEqual(self.pedir({}, payload).status_code, 401)
        with tenancy.en_salon(self.salon_a):
            self.assertTrue(Auditoria.objects.filter(accion="ACCESO_DENEGADO").exists())

    def test_vencido_o_alterado_se_rechaza(self):
        _, _, payload = self.aprobar_la_de_paty()
        esp = self.login("esp@a.test")
        with override_settings(ENLACE_COMPROBANTE_HORAS=0):
            self.assertEqual(self.pedir(esp, payload).status_code, 403)
        self.assertEqual(self.pedir(esp, {"enlace": payload["enlace"] + "x"}).status_code, 403)
