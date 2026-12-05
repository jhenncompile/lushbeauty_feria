from django.urls import path

from apps.decision_scenarios.api import views

urlpatterns = [
    path("decisiones/", views.DecisionesView.as_view(), name="decisiones"),
    path("decisiones/<uuid:decision_id>/", views.DecisionView.as_view(), name="decision"),
    path("decisiones/<uuid:decision_id>/escenarios/", views.EscenariosView.as_view(), name="escenarios"),
    path(
        "decisiones/<uuid:decision_id>/escenarios/<uuid:escenario_id>/",
        views.EscenarioView.as_view(), name="escenario",
    ),
]
