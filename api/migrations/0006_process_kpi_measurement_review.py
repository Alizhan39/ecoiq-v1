from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("api","0005_process_kpi_measurement_claim"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="ProcessKPIMeasurementReviewEvent",
            fields=[
                ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
                ("outcome",models.CharField(max_length=16,choices=[("attested","Attested"),("rejected","Rejected"),("revoked","Revoked")])),
                ("claim_sha256",models.CharField(max_length=64)),
                ("quote_sha256",models.CharField(max_length=64,blank=True)),
                ("quote_start",models.PositiveIntegerField(null=True)),
                ("quote_end",models.PositiveIntegerField(null=True)),
                ("qualification_reference",models.CharField(max_length=200)),
                ("conflict_disclosure",models.CharField(max_length=500)),
                ("expires_at",models.DateTimeField()),
                ("created_at",models.DateTimeField(auto_now_add=True)),
                ("claim",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="measurement_review_events",to="api.processkpimeasurementclaim")),
                ("actor",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering":["-created_at","-pk"]},
        ),
    ]
