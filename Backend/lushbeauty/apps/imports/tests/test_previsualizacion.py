from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from openpyxl import Workbook
from rest_framework.test import APIClient

from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, permisos_de_roles
from apps.identity.tests.base import DosSalonesTestCase


URL = "/api/v1/importaciones/"
FIXTURE = Path(__file__).parent / "fixtures" / "ventas-sinteticas.xlsx"


class ImportacionPreviewTests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()

    def entrar(self, rol=ADMINISTRADORA):
        self.client.force_authenticate(SimpleNamespace(is_authenticated=True))
        permisos = patch(
            "apps.identity.api.permissions.permisos_de",
            return_value=permisos_de_roles([rol]),
        )
        permisos.start()
        self.addCleanup(permisos.stop)

    def cargar(self, contenido, nombre="ventas.xlsx"):
        return self.client.post(URL, {"archivo": SimpleUploadedFile(nombre, contenido)})

    def cargar_hojas(self, *filas):
        libro = Workbook()
        for fila in filas:
            libro.active.append(fila)
        archivo = BytesIO()
        libro.save(archivo)
        return self.cargar(archivo.getvalue())

    def test_propone_mapeo_para_encabezados_distintos_por_hoja_sin_escribir_en_bd(self):
        self.entrar()
        respuesta = self.cargar(FIXTURE.read_bytes())
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        primera, segunda = respuesta.json()["hojas"]
        self.assertEqual((primera["nombre"], primera["fila_encabezado"]), ("Especialista demo A", 2))
        self.assertEqual(primera["columnas"][:3], [
            {"columna": "A", "encabezado": " Día ", "campo_sugerido": "fecha"},
            {"columna": "B", "encabezado": "Clienta", "campo_sugerido": "cliente"},
            {"columna": "C", "encabezado": "TRATAMIENTO", "campo_sugerido": "servicio"},
        ])
        self.assertEqual(segunda["fila_encabezado"], 1)
        self.assertEqual(segunda["columnas"][3]["campo_sugerido"], "monto")
        self.assertIsNone(segunda["columnas"][5]["campo_sugerido"])
        self.assertNotIn("DEMO-001", respuesta.content.decode())

    def test_deja_columnas_ambiguas_para_revision(self):
        self.entrar()
        respuesta = self.cargar_hojas(["Fecha", "Servicio", "Monto", "Precio"])
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        columnas = respuesta.json()["hojas"][0]["columnas"]
        self.assertEqual([c["campo_sugerido"] for c in columnas], ["fecha", "servicio", None, None])

    def test_deja_encabezados_desconocidos_para_revision(self):
        self.entrar()
        respuesta = self.cargar_hojas([None, "Columna interna"])
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual(respuesta.json()["hojas"][0]["columnas"], [
            {"columna": "B", "encabezado": "Columna interna", "campo_sugerido": None},
        ])

    def test_rechaza_archivo_invalido_o_vacio(self):
        self.entrar()
        self.assertEqual(self.cargar(b"archivo invalido").status_code, 400)
        self.assertEqual(self.cargar(FIXTURE.read_bytes(), "ventas.xls").status_code, 400)
        self.assertEqual(self.cargar_hojas().status_code, 400)

    def test_requiere_autenticacion(self):
        self.assertEqual(self.cargar(FIXTURE.read_bytes()).status_code, 401)

    @patch("apps.identity.api.permissions.registrar_acceso_denegado")
    def test_rechaza_especialista(self, registrar):
        self.entrar(ESPECIALISTA)
        self.assertEqual(self.cargar(FIXTURE.read_bytes()).status_code, 403)
        self.assertEqual(registrar.call_args.kwargs["permiso"], "IMPORTACION_GESTIONAR")


class ImportacionPermisosTests(DosSalonesTestCase):
    def test_el_token_de_administradora_puede_cargar_pero_el_de_especialista_no(self):
        for correo, esperado in (("admin@a.test", 200), ("esp@a.test", 403)):
            with self.subTest(correo=correo):
                autorizacion = self.login(correo)
                archivo = SimpleUploadedFile(FIXTURE.name, FIXTURE.read_bytes())
                respuesta = self.client.post(URL, {"archivo": archivo}, **autorizacion)
                self.assertEqual(respuesta.status_code, esperado, respuesta.content)
