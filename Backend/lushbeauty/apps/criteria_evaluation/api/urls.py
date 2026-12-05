from django.urls import path

from apps.criteria_evaluation.api import views

urlpatterns = [
    path("decisiones/<uuid:decision_id>/matriz/", views.MatrizView.as_view(), name="matriz"),
    path("decisiones/<uuid:decision_id>/pesos/", views.PesosView.as_view(), name="pesos"),
    path(
        "decisiones/<uuid:decision_id>/sensibilidad-demanda/",
        views.DemandaView.as_view(), name="sensibilidad-demanda",
    ),
]
