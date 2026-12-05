from django.urls import path

from apps.imports.api.views import ImportacionesView

urlpatterns = [
    path("importaciones/", ImportacionesView.as_view(), name="importaciones"),
]
