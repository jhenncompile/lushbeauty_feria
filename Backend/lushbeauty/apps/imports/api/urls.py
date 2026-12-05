from django.urls import path

from apps.imports.api.views import ConfirmacionView, DivisionView, FilasView, ImportacionesView, RevisionesView, RevisionView

urlpatterns = [
    path("importaciones/", ImportacionesView.as_view(), name="importaciones"),
    path("importaciones/revision/", RevisionesView.as_view(), name="importaciones-revision"),
    path("importaciones/<uuid:importacion_id>/", RevisionView.as_view(), name="importacion"),
    path("importaciones/<uuid:importacion_id>/filas/", FilasView.as_view(), name="importacion-filas"),
    path("importaciones/<uuid:importacion_id>/filas/<uuid:fila_id>/division/", DivisionView.as_view(),
         name="importacion-division"),
    path("importaciones/<uuid:importacion_id>/confirmar/", ConfirmacionView.as_view(), name="importacion-confirmar"),
]
