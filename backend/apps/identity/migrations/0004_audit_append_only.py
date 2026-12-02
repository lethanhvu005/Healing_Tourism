from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('identity', '0003_profileavatar_user_email_verified_at_accountaction')]
    operations = [migrations.RunSQL(
        """
        CREATE FUNCTION prevent_audit_mutation() RETURNS trigger AS $$
        BEGIN
          RAISE EXCEPTION 'audit_logs is append-only' USING ERRCODE = '42501';
        END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();
        """,
        "DROP TRIGGER IF EXISTS audit_append_only ON audit_logs; DROP FUNCTION IF EXISTS prevent_audit_mutation();"
    )]
