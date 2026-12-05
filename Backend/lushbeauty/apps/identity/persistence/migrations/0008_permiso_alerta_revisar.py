from django.db import migrations


def sembrar(apps, schema_editor):
    Rol = apps.get_model("identity", "Rol")
    Permiso = apps.get_model("identity", "Permiso")
    RolPermiso = apps.get_model("identity", "RolPermiso")
    permiso, _ = Permiso.objects.get_or_create(
        codigo="ALERTA_REVISAR",
        defaults={"modulo": "guard", "descripcion": "Revisar alertas"},
    )
    RolPermiso.objects.get_or_create(rol=Rol.objects.get(codigo="ADMINISTRADORA"), permiso=permiso)


class Migration(migrations.Migration):
    dependencies = [("identity", "0007_permiso_decision_analizar")]
    operations = [migrations.RunPython(sembrar, migrations.RunPython.noop)]
