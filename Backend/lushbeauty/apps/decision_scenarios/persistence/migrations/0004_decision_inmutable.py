from django.db import migrations

# DSS-CP07. No está en el esquema SQL: sigue el patrón de `fn_liquidacion_inmutable`.
BLOQUEAR = """
CREATE FUNCTION fn_decision_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.estado = 'EN_ANALISIS' THEN
        IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
        IF NEW.estado <> 'REVISADA' THEN RETURN NEW; END IF;
    ELSIF OLD.estado = 'APROBADA' AND TG_OP = 'UPDATE' AND NEW.estado = 'REVISADA'
          AND to_jsonb(NEW) - 'estado' - 'valor_observado' - 'comentario_revision'
            = to_jsonb(OLD) - 'estado' - 'valor_observado' - 'comentario_revision' THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'DSS-CP07: la decisión tomada no se reescribe';
END $$;
CREATE TRIGGER tg_decision_inmutable BEFORE UPDATE OR DELETE ON decision
    FOR EACH ROW EXECUTE FUNCTION fn_decision_inmutable();
"""
DESBLOQUEAR = "DROP TRIGGER IF EXISTS tg_decision_inmutable ON decision; DROP FUNCTION IF EXISTS fn_decision_inmutable();"


class Migration(migrations.Migration):
    dependencies = [("decision_scenarios", "0003_decision_cierre")]
    operations = [migrations.RunSQL(BLOQUEAR, DESBLOQUEAR)]
