"""El dominio y la vista `v_ranking_escenario` del esquema deben dar la misma contribución.

La vista todavía no existe en las migraciones (F08-T4): aquí se evalúa una copia de su expresión
(`db/LushBeauty_feria_postgresql.sql`). Al crear `escenario`, esta prueba debe consultar la vista.
"""

from decimal import Decimal as D
from itertools import product

from django.db import connection
from django.test import TestCase

from apps.commissions.contracts import BASES
from apps.financial_models.contracts import ParametrosServicio, calcular_contribucion

EXPRESION = """
    SELECT round(e.precio_lista * (1 - e.tasa_descuento)
                 - e.tasa_comision * CASE e.base_comision WHEN 'PRECIO_LISTA' THEN e.precio_lista
                                          ELSE e.precio_lista * (1 - e.tasa_descuento) END
                 - coalesce(e.costo_materiales, 0), 2)
    FROM (SELECT %s::numeric(12,2) AS precio_lista, %s::numeric(5,4) AS tasa_descuento,
                 %s::numeric(5,4) AS tasa_comision, %s::text AS base_comision,
                 %s::numeric(12,2) AS costo_materiales) e
"""


class ParidadContribucionTests(TestCase):
    def test_coincide_con_la_expresion_de_la_vista(self):
        casos = product(
            [D("0.03"), D("10.01"), D("120.00")], [D("0"), D("0.005"), D("0.5")],
            [D("0"), D("0.355"), D("0.5")], BASES, [D("0.00"), D("20.00"), D("500.00")],
        )
        with connection.cursor() as cursor:
            for lista, descuento, comision, base, costo in casos:
                cursor.execute(EXPRESION, [lista, descuento, comision, base, costo])
                esperado = cursor.fetchone()[0]
                obtenido = calcular_contribucion(
                    ParametrosServicio(lista, descuento, comision, base, costo, 1)
                ).contribucion_unitaria
                self.assertEqual(obtenido, esperado, (lista, descuento, comision, base, costo))
