"""Dirección de red del cliente, tras un proxy de confianza o sin él."""

from django.conf import settings


def ip_del_cliente(request) -> str | None:
    """Con `CONFIAR_EN_PROXY`, la última dirección de `X-Forwarded-For`: la que vio el proxy propio. Las anteriores
    las manda el cliente y se pueden falsear, así que no se usan. Sin proxy se ignora la cabecera."""
    if settings.CONFIAR_EN_PROXY:
        reenviadas = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
        if reenviadas:
            return reenviadas[-1]
    return request.META.get("REMOTE_ADDR")
