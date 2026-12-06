"""F13-T4: el flujo exportado cubre los tres avisos, verifica la firma y no lleva secretos. No ejecuta n8n."""

import json
import re
from pathlib import Path

from django.test import SimpleTestCase

FLUJO = Path(__file__).parents[1] / "n8n" / "avisos.json"


class FlujoN8nTests(SimpleTestCase):
    def setUp(self):
        self.texto = FLUJO.read_text()
        self.flujo = json.loads(self.texto)

    def test_cubre_los_tres_avisos_y_verifica_firma_y_duplicado(self):
        for marca in ("cierre_caja.aprobado", "liquidacion.aprobada", "alerta.creada", "x-lush-signature",
                      "x-lush-timestamp", "timingSafeEqual", "event_id"):
            self.assertIn(marca, self.texto)

    def test_toda_conexion_apunta_a_un_nodo_existente(self):
        nombres = {n["name"] for n in self.flujo["nodes"]}
        for origen, salidas in self.flujo["connections"].items():
            self.assertIn(origen, nombres)
            for rama in salidas["main"]:
                self.assertLessEqual({destino["node"] for destino in rama}, nombres)

    def test_sin_secretos_ni_direcciones(self):
        self.assertNotIn("credentials", self.texto)
        self.assertNotRegex(self.texto, r"[\w.]+@[\w-]+\.\w+")
        self.assertEqual(re.findall(r"https?://", self.texto), [])

    def test_el_webhook_lleva_webhook_id_o_n8n_no_registra_la_url_de_produccion(self):
        webhook = next(n for n in self.flujo["nodes"] if n["type"].endswith(".webhook"))
        self.assertTrue(webhook.get("webhookId"))
