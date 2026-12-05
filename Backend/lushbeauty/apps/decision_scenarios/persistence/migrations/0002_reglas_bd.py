from django.db import migrations

from apps.audit.contracts import sql_activar_auditoria
from shared.tenancy import sql_aislamiento

TABLAS = ["decision", "escenario"]

# DSS-CP07: tras decidir, los escenarios quedan congelados (copia de db/LushBeauty_feria_postgresql.sql).
CONGELAR = """
CREATE FUNCTION fn_escenario_congelado() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE did uuid;
BEGIN
    IF TG_OP = 'INSERT' THEN did := NEW.decision_id; ELSE did := OLD.decision_id; END IF;
    IF EXISTS (SELECT 1 FROM decision WHERE id = did AND estado <> 'EN_ANALISIS') THEN
        RAISE EXCEPTION 'La decisión ya fue tomada; sus escenarios no se modifican';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER tg_escenario BEFORE INSERT OR UPDATE OR DELETE ON escenario
    FOR EACH ROW EXECUTE FUNCTION fn_escenario_congelado();
"""
DESCONGELAR = "DROP TRIGGER IF EXISTS tg_escenario ON escenario; DROP FUNCTION IF EXISTS fn_escenario_congelado();"


def _sql():
    adelante, atras = [], []
    for tabla in TABLAS:
        for par in (sql_aislamiento(tabla), sql_activar_auditoria(tabla)):
            adelante.append(par[0])
            atras.append(par[1])
    return "\n".join(adelante), "\n".join(reversed(atras))


class Migration(migrations.Migration):
    dependencies = [("decision_scenarios", "0001_initial"), ("audit", "0001_initial")]
    operations = [migrations.RunSQL(*_sql()), migrations.RunSQL(CONGELAR, DESCONGELAR)]
