import json
from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from openpyxl import Workbook

from apps.identity.contracts import ADMINISTRADORA, ESPECIALISTA, crear_salon, crear_usuario
from shared import tenancy


URL = "/api/v1/importaciones/revision/"
FIXTURE = Path(__file__).parent / "fixtures" / "ventas-sinteticas.xlsx"
CLAVE = "clave-de-prueba-123"


def planilla(*filas, hoja="Hoja"):
    libro = Workbook()
    libro.active.title = hoja
    for fila in filas:
        libro.active.append(fila)
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


MAPEO = [{"hoja": "Hoja", "fila_encabezado": 1, "columnas": {"servicio": "A", "monto": "B"}}]


class RevisionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        salon_a = crear_salon("Salón A (sintético)")
        salon_b = crear_salon("Salón B (sintético)")
        for salon, email, rol in (
            (salon_a, "admin@a.test", ADMINISTRADORA),
            (salon_a, "esp@a.test", ESPECIALISTA),
            (salon_b, "admin@b.test", ADMINISTRADORA),
        ):
            crear_usuario(salon, nombre=email, email=email, password=CLAVE, roles=[rol])

    def tearDown(self):
        tenancy.limpiar()

    def auth(self, email="admin@a.test"):
        r = self.client.post("/api/auth/login", {"email": email, "password": CLAVE}, content_type="application/json")
        tenancy.limpiar()
        return {"HTTP_AUTHORIZATION": f"Bearer {r.json()['token']}"}

    def cargar(self, contenido, mapeo=MAPEO, email="admin@a.test"):
        datos = {"archivo": SimpleUploadedFile("ventas.xlsx", contenido), "mapeo": json.dumps(mapeo)}
        return self.client.post(URL, datos, **self.auth(email))

    def test_cada_fila_queda_registrada_con_su_origen(self):
        r = self.cargar(planilla(["Servicio", "Monto"], ["PEDI", 80], [None, None], [None, 95], ["X" * 161, 1]))
        self.assertEqual(r.status_code, 201, r.content)
        cuerpo = r.json()
        self.assertEqual(cuerpo["estado"], "EN_REVISION")
        self.assertEqual(cuerpo["resumen"], {"total": 3, "ACEPTADA": 0, "PENDIENTE": 1, "RECHAZADA": 2})
        pedi, sin_servicio, largo = cuerpo["filas"]
        self.assertEqual(
            (pedi["hoja"], pedi["numero_fila"], pedi["texto_servicio"], pedi["datos_originales"]),
            ("Hoja", 2, "PEDI", {"A": "PEDI", "B": "80"}),
        )
        self.assertEqual((sin_servicio["numero_fila"], sin_servicio["estado"]), (4, "RECHAZADA"))
        self.assertEqual(sin_servicio["observacion"], "Falta el servicio.")
        self.assertIn("160", largo["observacion"])

    def test_marca_la_fila_duplicada_y_reporta_hojas_omitidas(self):
        mapeo = [{"hoja": "Especialista A", "fila_encabezado": 2, "columnas": {"servicio": "C", "fecha": "A"}}]
        from openpyxl import load_workbook

        hojas = load_workbook(FIXTURE, read_only=True).sheetnames
        mapeo[0]["hoja"] = hojas[0]
        cuerpo = self.cargar(FIXTURE.read_bytes(), mapeo).json()
        self.assertEqual([f["observacion"] for f in cuerpo["filas"]], [None, None, "Posible duplicado de la fila 4."])
        self.assertEqual({f["estado"] for f in cuerpo["filas"]}, {"PENDIENTE"})
        self.assertEqual(cuerpo["hojas_omitidas"], hojas[1:])

    def test_el_mismo_archivo_no_se_carga_dos_veces_en_el_salon(self):
        contenido = planilla(["Servicio"], ["PEDI"])
        self.assertEqual(self.cargar(contenido).status_code, 201)
        r = self.cargar(contenido)
        self.assertEqual((r.status_code, r.json()["codigo"]), (409, "ARCHIVO_REPETIDO"))
        self.assertEqual(self.cargar(contenido, email="admin@b.test").status_code, 201)

    def test_consulta_aislada_por_salon_y_con_permiso(self):
        creada = self.cargar(planilla(["Servicio"], ["PEDI"])).json()
        url = f"/api/v1/importaciones/{creada['id']}/"
        propia = self.client.get(url, **self.auth())
        self.assertEqual(propia.json()["filas"], creada["filas"])
        self.assertEqual(self.client.get(url, **self.auth("admin@b.test")).status_code, 404)
        self.assertEqual(self.client.get(url, **self.auth("esp@a.test")).status_code, 403)
        self.assertEqual(self.cargar(planilla(["Servicio"], ["A"]), email="esp@a.test").status_code, 403)

    def test_rechaza_mapeos_invalidos_sin_guardar_nada(self):
        contenido = planilla(["Servicio", "Monto"], ["PEDI", 80])
        base = MAPEO[0]
        casos = [
            [],
            [{**base, "hoja": "No existe"}],
            [{**base, "columnas": {"monto": "B"}}],
            [{**base, "columnas": {"servicio": "A", "monto": "A"}}],
            [{**base, "columnas": {"servicio": "ZZZ"}}],
            [{**base, "columnas": {"servicio": "A", "inventado": "B"}}],
            [base, base],
            [{**base, "fila_encabezado": 2}],
        ]
        for mapeo in casos:
            with self.subTest(mapeo=mapeo):
                self.assertEqual(self.cargar(contenido, mapeo).status_code, 400)
        self.assertEqual(self.cargar(contenido).status_code, 201)

    def test_rechaza_planillas_con_demasiadas_filas(self):
        r = self.cargar(planilla(["Servicio"], *[[f"S{i}"] for i in range(2001)]))
        self.assertEqual(r.status_code, 400, r.content)
