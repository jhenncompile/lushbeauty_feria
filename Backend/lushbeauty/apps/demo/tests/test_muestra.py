import io
from datetime import timedelta

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.demo.muestra import ADMIN, CLAVE, sembrar_muestra
from shared import tenancy


@override_settings(DEBUG=True)
class SeedMuestraTests(TestCase):
    def tearDown(self):
        tenancy.limpiar()

    def auth(self):
        r = self.client.post("/api/auth/login", {"email": ADMIN, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def test_carga_historial_y_repetir_no_duplica(self):
        ahora = timezone.localtime().replace(hour=23, minute=59)
        primera = sembrar_muestra(21, ahora)
        tenancy.limpiar()
        self.assertGreater(primera["ventas"], 80)
        for clave in ("cierres", "liquidaciones", "decisiones"):
            self.assertGreater(primera[clave], 0, clave)
        segunda = sembrar_muestra(21, ahora)
        self.assertEqual(set(segunda.values()), {0}, segunda)

    def test_un_dia_despues_solo_agrega_lo_nuevo(self):
        ayer = timezone.localtime().replace(hour=23, minute=59) - timedelta(days=1)
        sembrar_muestra(15, ayer)
        tenancy.limpiar()
        sembrar_muestra(16, ayer + timedelta(days=1))
        tenancy.limpiar()
        self.assertEqual(self.client.get("/api/v1/servicios/", **self.auth()).status_code, 200)

    @override_settings(ENTORNO="piloto")
    def test_en_el_piloto_se_niega(self):
        with self.assertRaisesMessage(CommandError, "piloto"):
            call_command("seed_muestra", stdout=io.StringIO())
