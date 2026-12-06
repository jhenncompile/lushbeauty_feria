import getpass
import os
import uuid

from django.core.management.base import BaseCommand, CommandError

from apps.identity.domain.roles import ADMINISTRADORA, ESPECIALISTA, LECTOR
from apps.identity.services.altas import crear_salon, crear_usuario

CLAVE_MINIMA = 10


class Command(BaseCommand):
    help = (
        "Crea una cuenta real: un salón nuevo con su administradora, o una usuaria en un salón existente. "
        "La clave se toma de la variable LUSH_CLAVE o se pide por teclado; nunca va en un argumento ni se imprime."
    )

    def add_arguments(self, parser):
        parser.add_argument("--nombre", required=True, help="Nombre de la usuaria.")
        parser.add_argument("--email", required=True, help="Correo con el que ingresará.")
        parser.add_argument("--salon", help="Nombre del salón nuevo (con esto se crea el salón).")
        parser.add_argument("--salon-id", help="Salón existente al que se agrega la usuaria.")
        parser.add_argument("--rol", default=ADMINISTRADORA, choices=[ADMINISTRADORA, ESPECIALISTA, LECTOR])

    def handle(self, *args, **opciones):
        if bool(opciones["salon"]) == bool(opciones["salon_id"]):
            raise CommandError("Indique --salon (salón nuevo) o --salon-id (salón existente), no ambos.")
        clave = os.environ.get("LUSH_CLAVE") or self._pedir_clave()
        if len(clave) < CLAVE_MINIMA:
            raise CommandError(f"La clave debe tener al menos {CLAVE_MINIMA} caracteres.")
        try:
            salon_id = uuid.UUID(opciones["salon_id"]) if opciones["salon_id"] else crear_salon(opciones["salon"])
        except ValueError as error:
            raise CommandError("--salon-id no es un identificador válido.") from error
        try:
            crear_usuario(salon_id, nombre=opciones["nombre"], email=opciones["email"], password=clave, roles=[opciones["rol"]])
        except Exception as error:  # correo repetido, salón inexistente…
            raise CommandError(f"No se pudo crear la cuenta: {error}") from error
        self.stdout.write(self.style.SUCCESS(f"Cuenta creada: {opciones['email'].strip().lower()} ({opciones['rol']}) en el salón {salon_id}."))

    def _pedir_clave(self) -> str:
        clave = getpass.getpass("Clave: ")
        if clave != getpass.getpass("Repita la clave: "):
            raise CommandError("Las claves no coinciden.")
        return clave
