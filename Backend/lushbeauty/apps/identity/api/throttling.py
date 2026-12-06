from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle

from shared.red import ip_del_cliente


class LimiteDeInicioDeSesion(SimpleRateThrottle):
    """Limita los intentos de ingreso por dirección (`LOGIN_RATE`, p. ej. «10/min»; vacío = sin límite)."""

    scope = "login"

    def get_rate(self):
        return settings.LOGIN_RATE or None

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": ip_del_cliente(request) or "desconocida"}
