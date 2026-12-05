from django.test import TestCase
from django.utils import timezone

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


class CicloDecisionTestCase(TestCase):
    """Un salón con una decisión de tres escenarios (más lo que pida cada prueba)."""

    @classmethod
    def setUpTestData(cls):
        cls.salon = crear_salon("Salón A (sintético)")
        otro = crear_salon("Salón B (sintético)")
        cls.admin = crear_usuario(cls.salon, nombre="A", email="admin@a.test", password=CLAVE, roles=[ADMINISTRADORA])
        crear_usuario(cls.salon, nombre="E", email="esp@a.test", password=CLAVE, roles=[ESPECIALISTA])
        crear_usuario(otro, nombre="B", email="admin@b.test", password=CLAVE, roles=[ADMINISTRADORA])
        with tenancy.en_salon(cls.salon, cls.admin):
            cls.servicio = crear_servicio(categoria="Uñas", nombre="Servicio demo", precio_lista="120.00")

    def tearDown(self):
        tenancy.limpiar()

    def nueva_decision(self, *escenarios):
        with tenancy.en_salon(self.salon, self.admin):
            decision = crear_decision(
                servicio_id=self.servicio.id, tipo="DESCUENTO", titulo="¿Conviene un descuento?",
                supuestos="Volúmenes y puntajes supuestos.",
                escenarios=list(escenarios) or [
                    escenario("A", "0", 100, (4, 5, 5, 5)),
                    escenario("B", "0.05", 110, (3, 4, 4, 4)),
                    escenario("C", "0.10", 130, (5, 3, 2, 3)),
                ],
            )
        self.url = f"/api/v1/decisiones/{decision['id']}/"
        self.ids = {e["nombre"]: e["id"] for e in decision["escenarios"]}
        return decision["id"]

    def enviar(self, metodo, ruta, cuerpo=None, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        extra = {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}
        if cuerpo is not None:
            extra.update(data=cuerpo, content_type="application/json")
        return getattr(self.client, metodo)(ruta, **extra)

    def recomendar(self):
        return self.enviar("post", self.url + "recomendacion/", {})

    def aprobar(self, escenario_nombre="A", email="admin@a.test", **cambios):
        cuerpo = {
            "escenario_id": self.ids[escenario_nombre], "motivo": "Menor riesgo de demanda.",
            "fecha_revision": timezone.localdate().isoformat(), **cambios,
        }
        return self.enviar("post", self.url + "aprobar/", cuerpo, email)
