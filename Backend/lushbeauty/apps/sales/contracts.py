"""Interfaz pública de `sales`: lo que `commissions`, `payroll` y `cashier` pueden usar."""

from apps.sales.domain.calculo import METODOS_PAGO, calcular_linea, validar_pagos
from apps.sales.services.anular import anular_venta
from apps.sales.services.liquidables import (
    LineaAnuladaLiquidada, LineaLiquidable, asignar_liquidacion, lineas_anuladas_liquidadas,
    lineas_de_liquidacion, lineas_para_liquidar,
)
from apps.sales.services.consultas import cobros_confirmados, descuentos_confirmados, resumen_de_lineas
from apps.sales.services.control import LineaControl, VentaControl, umbral_descuento, ventas_para_control
from apps.sales.services.errores import VentaRechazada
from apps.sales.services.registrar import LineaEntrada, PagoEntrada, registrar_venta

__all__ = ["METODOS_PAGO", "calcular_linea", "validar_pagos", "anular_venta",
           "LineaEntrada", "PagoEntrada", "registrar_venta", "VentaRechazada", "cobros_confirmados", "descuentos_confirmados",
           "resumen_de_lineas", "LineaControl", "VentaControl", "umbral_descuento", "ventas_para_control",
           "LineaLiquidable", "lineas_para_liquidar", "lineas_de_liquidacion", "asignar_liquidacion",
           "LineaAnuladaLiquidada", "lineas_anuladas_liquidadas"]
