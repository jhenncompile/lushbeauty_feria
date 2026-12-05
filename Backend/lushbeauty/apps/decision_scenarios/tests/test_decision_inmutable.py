import uuid
from datetime import date

from django.db import DatabaseError, transaction
from django.test import TestCase

from apps.decision_scenarios.persistence.models import Decision, Escenario
from apps.identity.contracts import crear_salon
from shared import tenancy


class DecisionInmutableTests(TestCase):
    """DSS-CP07 en la base: lo decidido no se reescribe aunque alguien salte los servicios."""

    def setUp(self):
        self.salon = crear_salon("Salón A (sintético)")
        with tenancy.en_salon(self.salon):
            self.decision = Decision.objects.create(
                salon_id=self.salon, servicio_id=uuid.uuid4(), creada_por=uuid.uuid4(), tipo="PRECIO",
                titulo="Demo", supuestos="Supuestos.",
            )
            escenario = Escenario.objects.create(
                salon_id=self.salon, decision=self.decision, nombre="A", precio_lista=100, tasa_comision=0,
                base_comision="PRECIO_LISTA", cantidad_supuesta=1, puntaje_contribucion=3, puntaje_liquidez=3,
                puntaje_riesgo=3, puntaje_facilidad=3,
            )
        self.aprobacion = {
            "estado": "APROBADA", "escenario_elegido": escenario, "aprobada_por": uuid.uuid4(),
            "fecha_revision": date(2027, 1, 1), "motivo": "Motivo.",
        }

    def tearDown(self):
        tenancy.limpiar()

    def rechaza(self, **cambio):
        with self.subTest(cambio=cambio), self.assertRaises(DatabaseError), transaction.atomic():
            Decision.objects.filter(id=self.decision.id).update(**cambio)

    def test_aprobar_exige_escenario_responsable_y_fecha(self):
        with tenancy.en_salon(self.salon):
            self.rechaza(estado="APROBADA")
            self.rechaza(estado="REVISADA")

    def test_una_decision_aprobada_solo_admite_el_seguimiento(self):
        with tenancy.en_salon(self.salon):
            filas = Decision.objects.filter(id=self.decision.id)
            filas.update(**self.aprobacion)
            for cambio in ({"supuestos": "otros"}, {"motivo": "otro"}, {"estado": "EN_ANALISIS"},
                           {"valor_observado": 1}, {"estado": "REVISADA", "motivo": "otro"}):
                self.rechaza(**cambio)
            with self.assertRaises(DatabaseError), transaction.atomic():
                filas.delete()
            filas.update(estado="REVISADA", valor_observado=1, comentario_revision="Observado.")
            self.rechaza(valor_observado=2)
