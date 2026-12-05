from django.urls import path

from apps.decision_outcomes.api import views

urlpatterns = [
    path("decisiones/bitacora/", views.BitacoraView.as_view(), name="bitacora-decisiones"),
    path("decisiones/<uuid:decision_id>/seguimiento/", views.SeguimientoView.as_view(), name="seguimiento"),
]
