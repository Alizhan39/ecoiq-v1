from django.db import connection, DatabaseError, transaction
from django.test import TestCase
from unittest import skipUnless
from api.test_process_kpi_measurement_claims import KPIMeasurementClaimTests as Fixtures
from api.models import ProcessKPIMeasurementClaim


@skipUnless(connection.vendor=="postgresql","PostgreSQL trigger integration test")
class ArchiveGuardTests(TestCase):
    setUpTestData=classmethod(Fixtures.setUpTestData.__func__)
    _source=Fixtures._source
    _create=Fixtures._create

    def test_claim_mutations_denied(self):
        claim=self._create(self._source())
        with self.assertRaises(DatabaseError), transaction.atomic():
            ProcessKPIMeasurementClaim.objects.filter(pk=claim.pk).update(value_decimal=10)
        with self.assertRaises(DatabaseError), transaction.atomic():
            ProcessKPIMeasurementClaim.objects.filter(pk=claim.pk).delete()
        claim.refresh_from_db()
        self.assertEqual(str(claim.value_decimal),"1250.250000000000000000")
