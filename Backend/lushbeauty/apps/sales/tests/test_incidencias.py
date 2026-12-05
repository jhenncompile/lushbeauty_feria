"""F05-T2 (decisión 10): el rechazo de una venta registrada sin conexión queda guardado en el servidor."""

import uuid

from apps.sales.persistence.models import IncidenciaSync, Venta
from apps.sales.tests.base import VentasTestCase
from apps.sales.tests.test_ventas_api import contar

CONFLICTOS = "/api/v1/ventas/conflictos/"


class IncidenciasTests(VentasTestCase):
    def rechazada(self, auth, clave, origen="PWA_OFFLINE", precio="100.00"):
        linea = self.linea(precio_lista_esperado=precio)
        return self.post(auth, {**self.cuerpo(uuid_cliente=clave, lineas=[linea]), "origen": origen})

    def test_el_rechazo_offline_se_guarda_una_vez_con_la_causa(self):
        esp, clave = self.login("esp@a.test"), uuid.uuid4()
        self.assertEqual(self.rechazada(esp, clave).status_code, 409)
        self.assertEqual(self.rechazada(esp, clave).status_code, 409)
        self.assertEqual((contar(IncidenciaSync, self.salon_a), contar(Venta, self.salon_a)), (1, 0))
        (fila,) = self.client.get(CONFLICTOS, **self.login("admin@a.test")).json()
        self.assertEqual((fila["codigo"], fila["uuid_cliente"], fila["resuelta"]), ("precio_cambiado", str(clave), False))
        self.assertIn("cambió", fila["causa"])
        self.assertEqual(fila["registrado_por"], "Esp A")

    def test_queda_resuelta_cuando_la_venta_llega_a_confirmarse(self):
        esp, clave = self.login("esp@a.test"), uuid.uuid4()
        self.rechazada(esp, clave)
        self.assertEqual(self.rechazada(esp, clave, precio="120.00").status_code, 201)
        (fila,) = self.client.get(CONFLICTOS, **self.login("admin@a.test")).json()
        self.assertTrue(fila["resuelta"])

    def test_una_venta_web_rechazada_no_genera_incidencia(self):
        self.rechazada(self.login("admin@a.test"), uuid.uuid4(), origen="WEB")
        self.assertEqual(contar(IncidenciaSync, self.salon_a), 0)

    def test_solo_quien_puede_anular_las_ve_y_cada_salon_las_suyas(self):
        self.rechazada(self.login("esp@a.test"), uuid.uuid4())
        self.assertEqual(self.client.get(CONFLICTOS, **self.login("esp@a.test")).status_code, 403)
        self.assertEqual(self.client.get(CONFLICTOS, **self.login("admin@b.test")).json(), [])
