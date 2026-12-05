from django.test import SimpleTestCase

from apps.recommendations.domain import recomendacion as dominio


class SeisElementosTests(SimpleTestCase):
    def test_no_se_emite_si_falta_un_elemento(self):
        completa = {elemento: {"x": 1} for elemento in dominio.ELEMENTOS}
        dominio.validar(completa)
        self.assertEqual(len(dominio.ELEMENTOS), 6)
        for elemento in dominio.ELEMENTOS:
            for vacio in ({}, None, [], ""):
                with self.subTest(elemento=elemento, vacio=vacio), self.assertRaises(dominio.RecomendacionIncompleta):
                    dominio.validar({**completa, elemento: vacio})
