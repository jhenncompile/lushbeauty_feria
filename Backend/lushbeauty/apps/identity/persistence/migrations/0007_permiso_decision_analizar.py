from django.db import migrations


def sembrar(apps, schema_editor):
    Rol = apps.get_model("identity", "Rol")
    Permiso = apps.get_model("identity", "Permiso")
    RolPermiso = apps.get_model("identity", "RolPermiso")
    permiso, _ = Permiso.objects.get_or_create(
        codigo="DECISION_ANALIZAR",
        defaults={"modulo": "decision_scenarios", "descripcion": "Crear escenarios y comparar"},
    )
    RolPermiso.objects.get_or_create(rol=Rol.objects.get(codigo="ADMINISTRADORA"), permiso=permiso)


class Migration(migrations.Migration):
    dependencies = [("identity", "0006_permiso_importacion_gestionar")]
    operations = [migrations.RunPython(sembrar, migrations.RunPython.noop)]
