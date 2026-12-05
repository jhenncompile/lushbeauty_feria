from django.urls import path

from apps.recommendations.api import views

urlpatterns = [
    path("decisiones/<uuid:decision_id>/recomendacion/", views.RecomendacionView.as_view(), name="recomendacion"),
    path("decisiones/<uuid:decision_id>/aprobar/", views.AprobarView.as_view(), name="aprobar-decision"),
    path("decisiones/<uuid:decision_id>/rechazar/", views.RechazarView.as_view(), name="rechazar-decision"),
]
