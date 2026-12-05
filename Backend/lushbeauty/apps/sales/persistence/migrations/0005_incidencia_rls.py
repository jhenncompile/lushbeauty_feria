from django.db import migrations

from apps.audit.contracts import sql_activar_auditoria
from shared.tenancy import sql_aislamiento


def _sql():
    pares = [sql_aislamiento("incidencia_sync"), sql_activar_auditoria("incidencia_sync")]
    return "\n".join(p[0] for p in pares), "\n".join(p[1] for p in reversed(pares))


class Migration(migrations.Migration):
    dependencies = [("sales", "0004_incidencia_sync"), ("audit", "0001_initial")]
    operations = [migrations.RunSQL(*_sql())]
