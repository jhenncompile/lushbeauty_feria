from decimal import Decimal as D

from django.test import SimpleTestCase

from apps.criteria_evaluation.domain import matriz


def alternativa(nombre, contribucion, liquidez, riesgo, facilidad, descuento="0"):
    puntajes = dict(zip(matriz.CRITERIOS, map(D, (contribucion, liquidez, riesgo, facilidad))))
    return matriz.Alternativa(nombre, nombre, puntajes, D(descuento))


A = alternativa("A", "4", "5", "5", "5")
B = alternativa("B", "3", "4", "4", "4", "0.05")
C = alternativa("C", "5", "3", "2", "3", "0.10")
PESOS = dict(zip(matriz.CRITERIOS, map(D, ("0.40", "0.25", "0.20", "0.15"))))
MAXIMO = D("0.50")


class MatrizTests(SimpleTestCase):
    def test_dss_cp03_caso_de_ejemplo(self):
        r = matriz.evaluar([C, B, A], PESOS, MAXIMO)
        self.assertEqual([(f.nombre, f.puntaje, f.posicion) for f in r.ranking],
                         [("A", D("4.60"), 1), ("B", D("3.60"), 2), ("C", D("3.60"), 2)])
        self.assertEqual((r.preferidas, r.excluidas), (["A"], []))

    def test_excluye_antes_del_ranking_lo_que_supera_el_descuento_maximo(self):
        mejor = alternativa("Z", "5", "5", "5", "5", "0.51")
        r = matriz.evaluar([mejor, A], PESOS, MAXIMO)
        self.assertEqual(([f.nombre for f in r.ranking], r.excluidas, r.preferidas), (["A"], ["Z"], ["A"]))
        limite = matriz.evaluar([alternativa("L", "1", "1", "1", "1", "0.50")], PESOS, MAXIMO)
        self.assertEqual(limite.preferidas, ["L"])
        vacio = matriz.evaluar([mejor], PESOS, MAXIMO)
        self.assertEqual((vacio.ranking, vacio.preferidas), ([], []))

    def test_pesos_que_no_suman_cien_se_bloquean(self):
        for valores in (("0.40", "0.25", "0.20", "0.10"), ("1.2", "-0.2", "0", "0")):
            with self.subTest(valores=valores), self.assertRaises(matriz.PesosInvalidos):
                matriz.validar_pesos(dict(zip(matriz.CRITERIOS, map(D, valores))))
        matriz.validar_pesos(PESOS)

    def test_normalizar_suma_exactamente_uno(self):
        iguales = {criterio: D("1") for criterio in matriz.CRITERIOS[:3]}
        pesos = matriz.normalizar({**iguales, matriz.CRITERIOS[3]: D("0")})
        self.assertEqual(sum(pesos.values()), D("1"))
        self.assertEqual(sorted(pesos.values()), [D("0"), D("0.3333"), D("0.3333"), D("0.3334")])
        with self.assertRaises(matriz.PesosInvalidos):
            matriz.normalizar({criterio: D("0") for criterio in matriz.CRITERIOS})

    def test_subir_contribucion_a_75_por_ciento_cambia_la_preferida(self):
        pesos = matriz.redistribuir(PESOS, "contribucion", D("0.75"))
        r = matriz.evaluar([A, B, C], pesos, MAXIMO)
        self.assertEqual([(f.nombre, f.puntaje) for f in r.ranking][:2], [("C", D("4.42")), ("A", D("4.25"))])
        texto = matriz.explicar_cambio([A, B, C], ["A"], r.preferidas)
        for parte in ("de A a C", "contribución (5 frente a 4)", "riesgo (2 frente a 5)"):
            self.assertIn(parte, texto)

    def test_barrido_informa_donde_cambia_la_preferida(self):
        tramos = matriz.barrido([A, B, C], PESOS, "contribucion", MAXIMO)
        self.assertEqual([(t.desde, t.hasta, t.preferidas) for t in tramos], [
            (D("0.00"), D("0.69"), ["A"]), (D("0.70"), D("0.70"), ["A", "C"]), (D("0.71"), D("1.00"), ["C"]),
        ])
