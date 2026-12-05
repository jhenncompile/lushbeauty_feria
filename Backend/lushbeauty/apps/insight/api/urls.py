from django.urls import path

from apps.insight.api import views

urlpatterns = [path("insight/preguntas/", views.PreguntasView.as_view())]
