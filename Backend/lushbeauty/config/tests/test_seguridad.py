"""F14-T1: barreras que deben cumplirse en todo el sistema, no módulo por módulo."""

import logging
import uuid

from django.db import connection
from django.test import TestCase
from django.urls import URLPattern, get_resolver

from apps.identity.contracts import ADMINISTRADORA, crear_salon, crear_usuario
from shared import tenancy

PUBLICAS = {"api/auth/login"}
CLAVE = "clave-muy-secreta-123"
UUID = "00000000-0000-0000-0000-000000000000"


def rutas(patrones=None, prefijo=""):
    for patron in get_resolver().url_patterns if patrones is None else patrones:
        ruta = prefijo + str(patron.pattern)
        if isinstance(patron, URLPattern):
            yield ruta
        else:
            yield from rutas(patron.url_patterns, ruta)


class BarrerasTests(TestCase):
    def test_toda_ruta_salvo_el_ingreso_exige_sesion(self):
        revisadas = 0
        for ruta in rutas():
            if ruta in PUBLICAS:
                continue
            url = "/" + ruta
            while "<" in url:
                inicio, fin = url.index("<"), url.index(">")
                url = url[:inicio] + (UUID if "uuid" in url[inicio:fin] else "x") + url[fin + 1:]
            for metodo in ("get", "post", "put", "delete"):
                respuesta = getattr(self.client, metodo)(url)
                self.assertIn(respuesta.status_code, (401, 405), f"{metodo.upper()} {url}")
            revisadas += 1
        self.assertGreater(revisadas, 30)

    def test_toda_tabla_con_salon_tiene_rls_forzada(self):
        with connection.cursor() as c:
            c.execute("""
                SELECT t.relname, t.relrowsecurity, t.relforcerowsecurity
                FROM pg_class t
                JOIN pg_attribute a ON a.attrelid = t.oid AND a.attname = 'salon_id' AND NOT a.attisdropped
                WHERE t.relkind = 'r' AND t.relnamespace = 'public'::regnamespace""")
            tablas = c.fetchall()
        self.assertGreater(len(tablas), 15)
        self.assertEqual([nombre for nombre, activa, forzada in tablas if not (activa and forzada)], [])

    def test_la_aplicacion_no_usa_un_rol_que_salte_la_rls(self):
        with connection.cursor() as c:
            c.execute("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
            self.assertEqual(c.fetchone(), (False, False))

    def test_los_registros_no_contienen_claves_ni_tokens(self):
        email = f"{uuid.uuid4().hex}@a.test"
        crear_usuario(crear_salon("Salón (sintético)"), nombre="A", email=email, password=CLAVE, roles=[ADMINISTRADORA])
        tenancy.limpiar()
        with self.assertLogs(level=logging.DEBUG) as registro:
            logging.getLogger("django").warning("marca")
            for clave in (CLAVE, CLAVE + "-mala"):
                r = self.client.post("/api/auth/login", {"email": email, "password": clave},
                                     content_type="application/json")
                tenancy.limpiar()
                if clave == CLAVE:
                    token = r.json()["token"]
            self.client.get("/api/v1/ventas/", HTTP_AUTHORIZATION=f"Bearer {token}x")
        texto = "\n".join(registro.output)
        for secreto in (CLAVE, token):
            self.assertNotIn(secreto, texto)
