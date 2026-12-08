"""PostgreSQL append-only guards; owners/superusers remain trusted."""
from django.db import migrations

TABLES = ("api_processkpimeasurementclaim", "api_processkpimeasurementreviewevent",
          "api_processkpicalculationsnapshot")


def install(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute("""CREATE FUNCTION ecoiq_kpi_archive_reject_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'Protected scientific archive record'; END;
        $$""")
    for table in TABLES:
        schema_editor.execute(
            f"CREATE TRIGGER ecoiq_archive_no_mutation BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION ecoiq_kpi_archive_reject_mutation()")
        schema_editor.execute(
            f"CREATE TRIGGER ecoiq_archive_no_truncate BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION ecoiq_kpi_archive_reject_mutation()")


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for table in TABLES:
        schema_editor.execute(f"DROP TRIGGER ecoiq_archive_no_mutation ON {table}")
        schema_editor.execute(f"DROP TRIGGER ecoiq_archive_no_truncate ON {table}")
    schema_editor.execute("DROP FUNCTION ecoiq_kpi_archive_reject_mutation()")


class Migration(migrations.Migration):
    dependencies = [("api", "0007_process_kpi_calculation_snapshot")]
    operations = [migrations.RunPython(install, uninstall)]
