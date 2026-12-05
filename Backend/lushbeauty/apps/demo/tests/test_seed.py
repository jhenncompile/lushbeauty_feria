import io
import json
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.demo.seed import CLAVE_DEMO, SALONES_DEMO
from shared import tenancy


def sembrar():
    call_command("seed_demo", stdout=io.StringIO())


@override_settings(DEBUG=True)
class SeedDemoTests(TestCase):
    def tearDown(self):
        tenancy.limpiar()

    def login(self, email):
        return self.client.post("/api/auth/login", {"email": email, "password": CLAVE_DEMO},
                                content_type="application/json")

    @override_settings(ENTORNO="piloto")
    def test_en_el_piloto_se_niega_aunque_este_en_modo_depuracion(self):
        with self.assertRaisesMessage(CommandError, "piloto"):
            sembrar()
        self.assertEqual(self.login("admin@lush.test").status_code, 401)

    def test_la_planilla_de_demostracion_se_importa_y_llega_al_panel(self):
        sembrar()
        tenancy.limpiar()
        auth = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        tenancy.limpiar()
        especialista = self.client.get("/api/v1/especialistas/", **auth).json()[0]["id"]
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "demo.xlsx"
            call_command("planilla_demo", str(ruta), stdout=io.StringIO())
            contenido = ruta.read_bytes()
        archivo = lambda: SimpleUploadedFile("demo.xlsx", contenido)
        hoja = self.client.post("/api/v1/importaciones/", {"archivo": archivo()}, **auth).json()["hojas"][0]
        columnas = {c["campo_sugerido"]: c["columna"] for c in hoja["columnas"] if c["campo_sugerido"]}
        columnas["especialista"] = next(c["columna"] for c in hoja["columnas"] if c["encabezado"] == "Especialista")
        mapeo = [{"hoja": hoja["nombre"], "fila_encabezado": hoja["fila_encabezado"], "columnas": columnas}]
        revision = self.client.post("/api/v1/importaciones/revision/",
                                    {"archivo": archivo(), "mapeo": json.dumps(mapeo)}, **auth).json()
        url = f"/api/v1/importaciones/{revision['id']}/"
        sugeridas = [f for f in revision["filas"] if f["sugerencia"]]
        self.assertEqual((len(revision["filas"]), len(sugeridas)), (5, 4))  # una fila es un combo sin regla
        for fila in sugeridas:
            self.client.post(url + "filas/", {"filas": [fila["id"]], "estado": "ACEPTADA",
                                              "servicio_id": fila["sugerencia"]["servicio_id"]},
                             content_type="application/json", **auth)
        r = self.client.post(url + "confirmar/", {"metodo_pago": "QR", "especialista_sin_nombre": especialista},
                             content_type="application/json", **auth).json()
        self.assertEqual(r["ventas_creadas"], 4, [f["observacion"] for f in r["filas"]])

    def test_crea_usuarios_que_pueden_iniciar_sesion_con_cada_rol(self):
        sembrar()
        esperados = {"admin@lush.test": "ADMINISTRADORA", "especialista@lush.test": "ESPECIALISTA",
                     "lector@lush.test": "LECTOR"}
        for email, rol in esperados.items():
            with self.subTest(email=email):
                r = self.login(email)
                self.assertEqual(r.status_code, 200, r.content)
                self.assertEqual(r.json()["usuario"]["roles"], [rol])

    def test_es_idempotente(self):
        sembrar()
        sembrar()
        self.assertEqual(self.login("admin@lush.test").status_code, 200)
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        servicios = self.client.get("/api/v1/servicios/", **cab).json()
        self.assertEqual(len(servicios), len({s["nombre"] for s in servicios}))

    def test_hay_catalogo_y_especialista_vinculada_al_usuario(self):
        sembrar()
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        self.assertGreaterEqual(len(self.client.get("/api/v1/servicios/", **cab).json()), 3)
        self.assertGreaterEqual(len(self.client.get("/api/v1/especialistas/", **cab).json()), 2)
        self.assertGreaterEqual(len(self.client.get("/api/v1/clientes/", **cab).json()), 2)

    def test_deja_politicas_de_comision_general_y_propia(self):
        sembrar()
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        reglas = self.client.get("/api/v1/comisiones/reglas/", **cab).json()
        self.assertEqual(sorted(r["base"] for r in reglas), ["PRECIO_COBRADO", "PRECIO_LISTA"])
        ventas = self.client.get("/api/v1/ventas/", **cab).json()
        self.assertTrue(all(l["comision"] is not None for v in ventas for l in v["lineas"]))

    def test_deja_el_caso_de_la_feria_listo_para_recorrer(self):
        sembrar()
        sembrar()
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        decisiones = self.client.get("/api/v1/decisiones/", **cab).json()
        self.assertEqual(sorted(d["estado"] for d in decisiones), ["EN_ANALISIS", "REVISADA"])
        abierta = next(d for d in decisiones if d["estado"] == "EN_ANALISIS")
        url = f"/api/v1/decisiones/{abierta['id']}/"
        detalle = self.client.get(url, **cab).json()
        a, _, c = detalle["escenarios"]  # DEC-01: mantener, 5 % y 10 %
        equilibrio = self.client.get(f"{url}?referencia={a['id']}", **cab).json()["escenarios"][2]
        self.assertEqual((c["resultados"]["contribucion_unitaria"], equilibrio["volumen_minimo"]["cantidad_minima"]),
                         ("46.00", 127))
        matriz = self.client.get(f"{url}matriz/?peso_contribucion=0.75", **cab).json()  # DEC-02
        self.assertEqual([f["puntaje"] for f in matriz["ranking"]], ["4.60", "3.60", "3.60"])
        self.assertEqual(len(matriz["sensibilidad_pesos"]["punto"]["preferidas"]), 1)
        self.assertNotEqual(matriz["sensibilidad_pesos"]["punto"]["preferidas"], matriz["preferidas"])
        fila, = self.client.get("/api/v1/decisiones/bitacora/", **cab).json()["decisiones"]  # DEC-03
        self.assertTrue(fila["recomendacion"] and fila["fecha_revision"] and fila["comentario_revision"])
        self.assertIsNotNone(fila["diferencia"])

    def test_hay_un_segundo_salon_para_probar_aislamiento(self):
        sembrar()
        self.assertGreaterEqual(len(SALONES_DEMO), 2)
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@otro.test').json()['token']}"}
        self.assertEqual(self.client.get("/api/v1/servicios/", **cab).status_code, 200)

    def test_deja_ventas_de_ejemplo(self):
        sembrar()
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.login('admin@lush.test').json()['token']}"}
        self.assertTrue(self.client.get("/api/v1/ventas/", **cab).json())


class SeedProduccionTests(TestCase):
    @override_settings(DEBUG=False)
    def test_se_niega_fuera_de_desarrollo(self):
        with self.assertRaises(CommandError):
            sembrar()
