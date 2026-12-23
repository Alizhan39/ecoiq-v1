"""Private, append-only-by-service snapshots; no public or operational authorization."""
from django.conf import settings
from django.db import models


class ControlSnapshot(models.Model):
    project = models.ForeignKey("gold_intelligence.GoldProject", on_delete=models.PROTECT,
                                related_name="construction_control_snapshots")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    source_sha256 = models.CharField(max_length=64)
    formula_sha256 = models.CharField(max_length=64)
    content_sha256 = models.CharField(max_length=64)
    payload = models.JSONField()
    report = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["project", "source_sha256", "formula_sha256"],
                                    name="unique_construct_snapshot_source_formula"),
        ]


class ControlReviewEvent(models.Model):
    """An internal report review, explicitly not independently verified measurement."""
    snapshot = models.ForeignKey(ControlSnapshot, on_delete=models.PROTECT, related_name="review_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    outcome = models.CharField(max_length=16, choices=[
        ("attested", "Attested internally"), ("rejected", "Rejected"), ("revoked", "Revoked"),
    ])
    reason = models.CharField(max_length=500)
    content_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
