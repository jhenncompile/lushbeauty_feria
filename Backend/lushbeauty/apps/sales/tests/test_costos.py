"""F08-T1 (decisión 13): costo de materiales con vigencia y fuente; cada venta copia el de su fecha."""

import json

from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.catalog.contracts import costo_materiales_en
from apps.catalog.persistence.models import CostoMaterial
from apps.sales.persistence.models import LineaVenta
from apps.sales.tests.base import VentasTestCase
from shared import tenancy


class CostosTests(VentasTestCase):
    def url(self, servicio=None):
        return f"/api/v1/servicios/{servicio or self.corte.id}/costos/"

    def registrar(self, auth, costo, desde, fuente="Factura del proveedor"):
        return self.client.post(self.url(), json.dumps({"costo": costo, "vigente_desde": desde, "fuente": fuente}),
                                content_type="application/json", **auth)

    def test_el_costo_de_una_fecha_es_el_ultimo_vigente_y_antes_vale_el_base(self):
        admin = self.login("admin@a.test")
        self.assertEqual(self.registrar(admin, "18.00", "2026-03-01").status_code, 201)
        self.assertEqual(self.registrar(admin, "22.00", "2099-01-01").status_code, 201)
        with tenancy.en_salon(self.salon_a):
            valores = [str(costo_materiales_en(self.corte.id, d)) for d in
                       (timezone.datetime(2026, 2, 28).date(), timezone.datetime(2026, 3, 1).date())]
        self.assertEqual(valores, ["15.00", "18.00"])
        datos = self.client.get(self.url(), **admin).json()
        self.assertEqual((datos["vigente"]["costo"], datos["vigente"]["fuente"]), ("18.00", "Factura del proveedor"))
        self.assertEqual([f["costo"] for f in datos["historial"]], ["22.00", "18.00"])
        servicios = self.client.get("/api/v1/servicios/", **admin).json()
        self.assertEqual(next(s for s in servicios if s["id"] == str(self.corte.id))["costo_materiales"], "18.00")

    def test_la_venta_copia_el_costo_de_su_fecha_y_no_cambia_despues(self):
        admin = self.login("admin@a.test")
        self.registrar(admin, "18.00", "2026-03-01")
        antigua = {**self.cuerpo(), "fecha_servicio": "2026-02-10T15:00:00Z"}
        nueva = {**self.cuerpo(), "fecha_servicio": "2026-03-10T15:00:00Z"}
        ids = [self.post(admin, c).json()["id"] for c in (antigua, nueva)]
        self.registrar(admin, "30.00", "2026-01-01")
        with tenancy.en_salon(self.salon_a):
            costos = [str(LineaVenta.objects.get(venta_id=i).costo_materiales) for i in ids]
        self.assertEqual(costos, ["15.00", "18.00"])

    def test_exige_fuente_permiso_y_no_cruza_salones(self):
        admin = self.login("admin@a.test")
        self.assertEqual(self.registrar(admin, "18.00", "2026-03-01", fuente=" ").status_code, 400)
        self.assertEqual(self.registrar(admin, "-1.00", "2026-03-01").status_code, 400)
        self.assertEqual(self.registrar(self.login("esp@a.test"), "18.00", "2026-03-01").status_code, 403)
        self.assertEqual(self.registrar(self.login("admin@b.test"), "18.00", "2026-03-01").status_code, 404)

    def test_el_historial_no_se_modifica_ni_se_borra(self):
        self.registrar(self.login("admin@a.test"), "18.00", "2026-03-01")
        with tenancy.en_salon(self.salon_a):
            for accion in (lambda: CostoMaterial.objects.update(costo="1.00"), lambda: CostoMaterial.objects.all().delete()):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    accion()
