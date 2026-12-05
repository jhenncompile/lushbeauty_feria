from django.urls import path

from apps.notifications.api import views

urlpatterns = [
    path("notificaciones/eventos/", views.EventosView.as_view()),
    path("notificaciones/eventos/<uuid:evento_id>/reintentar/", views.ReintentarView.as_view()),
]
