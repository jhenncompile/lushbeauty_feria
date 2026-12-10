from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.demo.muestra import CLAVE, CUENTAS, SALON, sembrar_muestra


class Command(BaseCommand):
    help = "Carga semanas de historial inventado (ventas, caja, nómina, decisiones, alertas). Idempotente."

    def add_arguments(self, parser):
        parser.add_argument("--dias", type=int, default=98, help="Días de historial hasta hoy (98 = 14 semanas).")

    def handle(self, *args, dias, **opciones):
        if not settings.DEBUG:
            raise CommandError("seed_muestra solo corre con DJANGO_DEBUG=true: crea cuentas con una clave conocida.")
        if settings.ENTORNO not in ("desarrollo", "demo"):
            raise CommandError("seed_muestra no corre en el ambiente piloto: ahí viven datos reales.")
        if not 1 <= dias <= 366:
            raise CommandError("--dias debe estar entre 1 y 366.")
        nuevos = sembrar_muestra(dias)
        self.stdout.write(self.style.SUCCESS(f"{SALON}: " + ", ".join(f"{k}={v}" for k, v in nuevos.items())))
        self.stdout.write(f"Clave de todas las cuentas: {CLAVE}")
        for nombre, email, rol in CUENTAS:
            self.stdout.write(f"  {email:<26} {rol:<15} {nombre}")
