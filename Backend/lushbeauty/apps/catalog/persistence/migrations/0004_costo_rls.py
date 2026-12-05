from django.db import migrations

from apps.audit.contracts import sql_activar_auditoria
from shared.tenancy import sql_aislamiento

SOLO_AGREGAR = """
CREATE FUNCTION costo_material_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'El historial de costos no se modifica ni se borra: registre un costo nuevo.';
END $$;
CREATE TRIGGER costo_material_inmutable BEFORE UPDATE OR DELETE ON costo_material
    FOR EACH ROW EXECUTE FUNCTION costo_material_inmutable();
"""
QUITAR = "DROP TRIGGER costo_material_inmutable ON costo_material; DROP FUNCTION costo_material_inmutable();"


def _sql():
    pares = [sql_aislamiento("costo_material"), sql_activar_auditoria("costo_material"), (SOLO_AGREGAR, QUITAR)]
    return "\n".join(p[0] for p in pares), "\n".join(p[1] for p in reversed(pares))


class Migration(migrations.Migration):
    dependencies = [("catalog", "0003_costo_material"), ("audit", "0001_initial")]
    operations = [migrations.RunSQL(*_sql())]
