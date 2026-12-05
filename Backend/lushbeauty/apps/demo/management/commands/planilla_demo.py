"""Escribe la planilla sintética de la demostración, coherente con el catálogo de `seed_demo` (F14-T5)."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from openpyxl import Workbook

ENCABEZADO = ["Fecha", "Servicio", "Especialista", "Precio (Bs)", "Método de pago"]


def filas(hoy):
    """Fechas del mes en curso, para que las ventas se vean en el panel de «este mes»."""
    ayer = max(hoy - timedelta(days=1), hoy.replace(day=1))
    dia = lambda fecha: fecha.strftime("%d/%m/%Y")
    return [
        [dia(ayer), " PEDI", "Especialista Demo", 100, "QR"],
        [dia(ayer), "PEDI", "Especialista Dos", 100, "Efectivo"],
        [dia(hoy), "Pedicura", None, 100, "QR"],  # falta la especialista: se elige al confirmar
        [dia(hoy), "Corte de cabello", "Especialista Demo", 80, None],  # falta el método
        [dia(hoy), "LIFTING+HENNA+CEJAS", "Especialista Dos", 150, "QR"],  # combo: se divide o se rechaza a mano
    ]


class Command(BaseCommand):
    help = "Genera la planilla sintética para la demostración. Uso: planilla_demo salida.xlsx"

    def add_arguments(self, parser):
        parser.add_argument("salida")

    def handle(self, *args, salida, **opciones):
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Demostración"
        hoja.append(ENCABEZADO)
        for fila in filas(timezone.localdate()):
            hoja.append(fila)
        libro.save(salida)
        self.stdout.write(f"Planilla de demostración escrita en {salida}")
