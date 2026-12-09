from datetime import timedelta
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils import timezone
from gold_intelligence.models import ProjectMembership
from api.test_process_kpi_measurement_claims import KPIMeasurementClaimTests
from api.process_kpi_measurement_reviews import record_review, review_status


from django.test import TestCase


class MeasurementReviewTests(TestCase):
    setUpTestData = classmethod(KPIMeasurementClaimTests.setUpTestData.__func__)
    _source = KPIMeasurementClaimTests._source
    _create = KPIMeasurementClaimTests._create
    def setUp(self):
        self.membership = ProjectMembership.objects.create(
            project=self.project,user=self.reviewer,role="reviewer")
        self.source = self._source(text_chunk="Revenue 1250.25 GBP for 2026-10.")
        self.claim = self._create(self.source)

    def _review(self, **overrides):
        args=dict(user=self.reviewer,project=self.project,claim_id=self.claim.pk,
                  outcome="attested",qualification_reference="fixture qualification",
                  conflict_disclosure="fixture declaration",
                  expires_at=timezone.now()+timedelta(days=30),
                  quote_start=0,quote_end=len(self.source.text_chunk),
                  quoted_value="1250.25",quoted_unit="GBP",quoted_period="2026-10")
        return record_review(**(args | overrides))

    def test_attestation_not_independent(self):
        self._review()
        result=review_status(user=self.viewer,project=self.project,claim_id=self.claim.pk)
        self.assertEqual(result["status"],"HUMAN_ATTESTED_PENDING_INDEPENDENCE")
        self.assertFalse(result["independently_verified"])
        self.assertFalse(result["calculation_authorized"])
        self.membership.is_active=False
        self.membership.save()
        self.assertEqual(review_status(user=self.viewer,project=self.project,
                         claim_id=self.claim.pk)["status"],"BLOCKED")

    def test_invalid_review(self):
        with self.assertRaises(PermissionDenied):
            self._review(user=self.viewer)
        with self.assertRaises(ValueError):
            self._review(quoted_value="1250")
        with self.assertRaises(ValueError):
            self._review(quoted_period="2026-09")
        with self.assertRaises(Http404):
            self._review(claim_id=999999)

    def test_changed_source(self):
        self._review()
        self.source.text_chunk="Revised text"
        self.source.save()
        self.assertEqual(review_status(user=self.viewer,project=self.project,
                         claim_id=self.claim.pk)["status"],"BLOCKED")

    def test_numeric_substring_is_not_exact_measurement(self):
        self.source.text_chunk = "Revenue 11250.25 GBP for 2026-10."
        self.source.save()
        self.claim = self._create(self.source)
        with self.assertRaises(ValueError):
            self._review()
