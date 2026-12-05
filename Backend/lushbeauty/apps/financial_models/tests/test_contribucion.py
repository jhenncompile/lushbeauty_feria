from decimal import Decimal as D

from django.test import SimpleTestCase

from apps.financial_models.contracts import (
    PRECIO_COBRADO,
    PRECIO_LISTA,
    ParametrosInvalidos,
    ParametrosServicio,
    calcular_contribucion,
    volumen_minimo_para_igualar,
)


def parametros(**cambios):
    base = dict(precio_lista=D("120"), tasa_descuento=D("0"), tasa_comision=D("0.35"),
                base_comision=PRECIO_LISTA, costo_materiales=D("20"), cantidad=100)
    return ParametrosServicio(**{**base, **cambios})


class ContribucionTests(SimpleTestCase):
    def test_dss_cp01(self):
        r = calcular_contribucion(parametros(tasa_descuento=D("0.10"), cantidad=130))
        self.assertEqual(
            (r.precio_cobrado, r.comision, r.contribucion_unitaria, r.contribucion_total),
            (D("108.00"), D("42.00"), D("46.00"), D("5980.00")),
        )
        self.assertTrue(r.datos_completos)

    def test_la_base_puede_ser_el_precio_cobrado(self):
        r = calcular_contribucion(parametros(tasa_descuento=D("0.10"), base_comision=PRECIO_COBRADO))
        self.assertEqual((r.comision, r.contribucion_unitaria), (D("37.80"), D("50.20")))

    def test_sin_costo_de_materiales_no_informa_contribucion(self):
        r = calcular_contribucion(parametros(costo_materiales=None))
        self.assertFalse(r.datos_completos)
        self.assertEqual((r.materiales, r.contribucion_unitaria, r.contribucion_total), (None, None, None))
        self.assertEqual((r.precio_cobrado, r.comision), (D("120.00"), D("42.00")))

    def test_redondea_una_sola_vez_al_final(self):
        r = calcular_contribucion(parametros(
            precio_lista=D("0.03"), tasa_descuento=D("0.5"), tasa_comision=D("0.5"), costo_materiales=D("0")))
        # Exacto: 0.015 - 0.015 = 0.00. Redondeando cobro y comisión antes: 0.02 - 0.02.
        self.assertEqual((r.contribucion_unitaria, r.precio_cobrado, r.comision), (D("0.00"), D("0.02"), D("0.02")))

    def test_admite_contribucion_negativa(self):
        r = calcular_contribucion(parametros(costo_materiales=D("100"), cantidad=2))
        self.assertEqual((r.contribucion_unitaria, r.contribucion_total), (D("-22.00"), D("-44.00")))

    def test_rechaza_parametros_fuera_de_rango_y_float(self):
        casos = [
            {"precio_lista": D("-1")}, {"precio_lista": D("1.001")}, {"tasa_descuento": D("1.01")},
            {"tasa_comision": D("-0.1")}, {"tasa_comision": D("0.12345")}, {"base_comision": "OTRA"},
            {"costo_materiales": D("-1")}, {"cantidad": -1}, {"cantidad": 1.5},
        ]
        for cambios in casos:
            with self.subTest(**cambios), self.assertRaises(ParametrosInvalidos):
                calcular_contribucion(parametros(**cambios))
        with self.assertRaises(TypeError):
            calcular_contribucion(parametros(precio_lista=120.0))


class VolumenMinimoTests(SimpleTestCase):
    def test_dss_cp02(self):
        referencia = parametros()
        alternativa = parametros(tasa_descuento=D("0.10"))
        r = volumen_minimo_para_igualar(referencia, alternativa)
        self.assertEqual((r.contribucion_objetivo, r.cantidad_minima), (D("5800.00"), 127))
        self.assertIn("capacidad", r.advertencia)

    def test_una_division_exacta_no_sube_de_unidad(self):
        r = volumen_minimo_para_igualar(parametros(cantidad=46), parametros(tasa_descuento=D("0.10")))
        self.assertEqual(r.cantidad_minima, 58)

    def test_es_inalcanzable_si_la_alternativa_no_aporta(self):
        r = volumen_minimo_para_igualar(parametros(), parametros(costo_materiales=D("78")))
        self.assertEqual((r.cantidad_minima, r.datos_completos), (None, True))

    def test_un_objetivo_no_positivo_se_iguala_sin_vender(self):
        r = volumen_minimo_para_igualar(parametros(cantidad=0), parametros(costo_materiales=D("100")))
        self.assertEqual(r.cantidad_minima, 0)

    def test_sin_costos_no_estima(self):
        for referencia, alternativa in (
            (parametros(costo_materiales=None), parametros()),
            (parametros(), parametros(costo_materiales=None)),
        ):
            r = volumen_minimo_para_igualar(referencia, alternativa)
            self.assertIsNone(r.cantidad_minima)
            self.assertFalse(r.datos_completos)
