import uuid

from django.db import transaction
from django.test import TestCase

from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from apps.notifications.contracts import publicar_evento
from apps.notifications.persistence.models import EventoOutbox
from shared import tenancy

CLAVE = "clave-de-prueba-123"
EVENTOS = "/api/v1/notificaciones/eventos/"


class EventosApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.salones = {}
        for nombre, email, rol in (("a", "admin@a.test", ADMINISTRADORA), ("b", "admin@b.test", ADMINISTRADORA)):
            salon = crear_salon(f"Salón {nombre} (sintético)")
            crear_usuario(salon, nombre=email, email=email, password=CLAVE, roles=[rol])
            cls.salones[nombre] = salon
        crear_usuario(cls.salones["a"], nombre="Esp", email="esp@a.test", password=CLAVE, roles=[ESPECIALISTA])

    def tearDown(self):
        tenancy.limpiar()

    def auth(self, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def evento(self, salon="a", **cambios):
        with tenancy.en_salon(self.salones[salon].id), transaction.atomic():
            dto, _ = publicar_evento("liquidacion.aprobada", uuid.uuid4(), {"periodo_inicio": "2026-03-02"})
            if cambios:
                EventoOutbox.objects.filter(id=dto.id).update(**cambios)
        return str(dto.id)

    def test_lista_estados_del_salon_sin_el_contenido_del_aviso(self):
        propio = self.evento(estado="FALLIDO", intentos=5, ultimo_error="TimeoutError: sin respuesta")
        self.evento("b")
        filas = self.client.get(EVENTOS, **self.auth()).json()
        self.assertEqual([f["id"] for f in filas], [propio])
        self.assertEqual((filas[0]["estado"], filas[0]["intentos"]), ("FALLIDO", 5))
        self.assertNotIn("payload", filas[0])

    def test_reintentar_devuelve_a_la_cola_solo_un_fallido_propio(self):
        fallido, enviado = self.evento(estado="FALLIDO", intentos=5), self.evento(estado="ENVIADO")
        ajeno = self.evento("b", estado="FALLIDO")
        admin = self.auth()
        r = self.client.post(f"{EVENTOS}{fallido}/reintentar/", **admin)
        self.assertEqual((r.status_code, r.json()["estado"], r.json()["intentos"]), (200, "PENDIENTE", 0))
        for otro in (enviado, ajeno, str(uuid.uuid4())):
            self.assertEqual(self.client.post(f"{EVENTOS}{otro}/reintentar/", **admin).status_code, 409)

    def test_una_especialista_no_entra(self):
        auth = self.auth("esp@a.test")
        self.assertEqual(self.client.get(EVENTOS, **auth).status_code, 403)
        self.assertEqual(self.client.post(f"{EVENTOS}{uuid.uuid4()}/reintentar/", **auth).status_code, 403)
