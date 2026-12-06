"""Lo que un servidor público necesita: límite de intentos, IP real tras el proxy y alta de la primera cuenta."""

import os
from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import override_settings

from apps.audit.persistence.models import Auditoria
from apps.identity.tests.base import CLAVE, DosSalonesTestCase
from shared import tenancy

LOGIN = "/api/auth/login"


class LimiteDeIntentosTests(DosSalonesTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)

    def intentar(self, clave="mala", **extra):
        return self.client.post(LOGIN, {"email": "admin@a.test", "password": clave}, content_type="application/json", **extra)

    @override_settings(LOGIN_RATE="3/min")
    def test_tras_demasiados_intentos_el_servidor_pide_esperar_aunque_la_clave_sea_correcta(self):
        self.assertEqual([self.intentar().status_code for _ in range(3)], [401, 401, 401])
        bloqueado = self.intentar(CLAVE)
        self.assertEqual(bloqueado.status_code, 429)
        self.assertIn("Retry-After", bloqueado.headers)

    @override_settings(LOGIN_RATE="3/min")
    def test_el_limite_es_por_direccion(self):
        for _ in range(3):
            self.intentar()
        self.assertEqual(self.intentar(CLAVE, REMOTE_ADDR="10.9.9.9").status_code, 200)

    @override_settings(LOGIN_RATE="")
    def test_sin_limite_configurado_no_bloquea(self):
        self.assertEqual({self.intentar().status_code for _ in range(15)}, {401})


class DireccionDelClienteTests(DosSalonesTestCase):
    def ip_registrada(self, **extra):
        r = self.client.post(LOGIN, {"email": "admin@a.test", "password": CLAVE}, content_type="application/json", **extra)
        self.assertEqual(r.status_code, 200)
        with tenancy.en_salon(self.salon_a):
            return Auditoria.objects.filter(accion="INICIAR_SESION").order_by("-ocurrido_en").first().direccion_ip

    @override_settings(CONFIAR_EN_PROXY=True)
    def test_tras_el_proxy_se_registra_la_direccion_que_este_vio_y_no_la_que_manda_el_cliente(self):
        ip = self.ip_registrada(REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="6.6.6.6, 203.0.113.7")
        self.assertEqual(ip, "203.0.113.7")

    @override_settings(CONFIAR_EN_PROXY=False)
    def test_sin_proxy_se_ignora_la_cabecera(self):
        self.assertEqual(self.ip_registrada(REMOTE_ADDR="198.51.100.4", HTTP_X_FORWARDED_FOR="6.6.6.6"), "198.51.100.4")


class CrearCuentaTests(DosSalonesTestCase):
    def crear(self, clave="una-clave-larga-1", **extra):
        datos = {"salon": "Salón de prueba", "nombre": "Dueña", "email": "Duena@Prueba.test", **extra}
        if "salon_id" in datos:
            del datos["salon"]
        with mock.patch.dict(os.environ, {"LUSH_CLAVE": clave} if clave else {}, clear=False):
            salida = StringIO()
            call_command("crear_cuenta", stdout=salida, **datos)
        return salida.getvalue()

    def test_crea_el_salon_y_una_administradora_que_puede_ingresar(self):
        self.crear()
        r = self.client.post(LOGIN, {"email": "duena@prueba.test", "password": "una-clave-larga-1"}, content_type="application/json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["usuario"]["roles"], ["ADMINISTRADORA"])
        self.assertIn("ADMIN_USUARIOS", r.json()["usuario"]["permisos"])

    def test_rechaza_una_clave_corta(self):
        with self.assertRaisesMessage(CommandError, "al menos 10"):
            self.crear(clave="corta")

    def test_no_escribe_la_clave_en_la_salida(self):
        self.assertNotIn("una-clave-larga-1", self.crear())

    def test_agrega_otra_usuaria_a_un_salon_existente(self):
        self.crear(salon_id=str(self.salon_a), email="otra@a.test", nombre="Otra", rol="LECTOR")
        r = self.client.post(LOGIN, {"email": "otra@a.test", "password": "una-clave-larga-1"}, content_type="application/json")
        self.assertEqual((r.status_code, r.json()["usuario"]["roles"]), (200, ["LECTOR"]))
        self.assertEqual(r.json()["usuario"]["salon_id"], str(self.salon_a))
