from django.urls import path

from apps.guard.api import views

urlpatterns = [
    path("alertas/", views.AlertasView.as_view()),
    path("alertas/analizar/", views.AnalisisView.as_view()),
    path("alertas/<uuid:alerta_id>/revisar/", views.RevisionView.as_view()),
]
