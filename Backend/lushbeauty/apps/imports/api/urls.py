from django.urls import path

from apps.imports.api.views import ImportacionesView, RevisionesView, RevisionView

urlpatterns = [
    path("importaciones/", ImportacionesView.as_view(), name="importaciones"),
    path("importaciones/revision/", RevisionesView.as_view(), name="importaciones-revision"),
    path("importaciones/<uuid:importacion_id>/", RevisionView.as_view(), name="importacion"),
]
