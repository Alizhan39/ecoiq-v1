from decimal import localcontext, ROUND_UP
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import TestCase
from unittest.mock import patch
from api.test_process_kpi_measurement_claims import KPIMeasurementClaimTests as Fixtures
from api.process_kpi_snapshots import create_snapshot, replay_snapshot
from api.models import ProcessKPICalculationSnapshot


class SnapshotTests(TestCase):
    setUpTestData = classmethod(Fixtures.setUpTestData.__func__)
    _source = Fixtures._source
    _create = Fixtures._create

    def setUp(self):
        self.source = self._source()
        self.claim = self._create(self.source)
        self.args = dict(user=self.analyst,project=self.project,
                         run_id=self.analysis_run.pk,formula_key="revenue",
                         claim_ids=[self.claim.pk])

    def replay(self,snapshot):
        return replay_snapshot(user=self.viewer,project=self.project,snapshot_id=snapshot.pk)

    def test_replay_and_correction(self):
        original=create_snapshot(**self.args)
        with localcontext() as ctx:
            ctx.rounding=ROUND_UP
            self.assertTrue(self.replay(original)["matches"])
        claim=self._create(self.source,reported_value="1300")
        corrected=create_snapshot(**(self.args | {"claim_ids":[claim.pk],"supersedes_id":original.pk}))
        original.refresh_from_db()
        self.assertEqual(corrected.supersedes_id,original.pk)
        self.assertTrue(self.replay(original)["matches"])
        self.assertTrue(self.replay(corrected)["matches"])
        self.assertFalse(original.payload["independently_verified"])

    def test_permissions_and_duplicate(self):
        with self.assertRaises(PermissionDenied):
            create_snapshot(**(self.args | {"user":self.viewer}))
        with self.assertRaises(ValueError):
            create_snapshot(**(self.args | {"claim_ids":[self.claim.pk,self.claim.pk]}))
        snapshot=create_snapshot(**self.args)
        with self.assertRaises(PermissionDenied):
            replay_snapshot(user=self.stranger,project=self.project,snapshot_id=snapshot.pk)
        with self.assertRaises(Http404):
            replay_snapshot(user=self.viewer,project=self.project,snapshot_id=999999)

    def test_evaluator_mismatch_and_tamper(self):
        snapshot=create_snapshot(**self.args)
        with patch("api.process_kpi_snapshots.evaluator_hash",return_value="b"*64):
            self.assertEqual(self.replay(snapshot)["status"],"ARCHIVED_EVALUATOR_REQUIRED")
        ProcessKPICalculationSnapshot.objects.filter(pk=snapshot.pk).update(payload={})
        with self.assertRaises(ValueError):
            self.replay(snapshot)

    def test_stale_source_is_blocked(self):
        self.source.text_chunk="Revised source"
        self.source.save()
        snapshot=create_snapshot(**self.args)
        self.assertIsNone(snapshot.payload["result"])
        self.assertEqual(self.replay(snapshot)["status"],"ORIGINAL_CALCULATION_BLOCKED")
