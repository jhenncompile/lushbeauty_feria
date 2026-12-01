from django.db import migrations


def sembrar(apps, schema_editor):
    Rol = apps.get_model("identity", "Rol")
    Permiso = apps.get_model("identity", "Permiso")
    RolPermiso = apps.get_model("identity", "RolPermiso")
    permiso, _ = Permiso.objects.get_or_create(
        codigo="IMPORTACION_GESTIONAR",
        defaults={"modulo": "imports", "descripcion": "Preparar importaciones de planillas"},
    )
    RolPermiso.objects.get_or_create(rol=Rol.objects.get(codigo="ADMINISTRADORA"), permiso=permiso)


class Migration(migrations.Migration):
    dependencies = [("identity", "0005_dia_corte_semana")]
    operations = [migrations.RunPython(sembrar, migrations.RunPython.noop)]
