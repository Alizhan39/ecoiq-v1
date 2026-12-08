import unittest
from platform_registry.mizan360_coverage import (
    PILLARS, ENVIRONMENTAL_DOMAINS, REQUIREMENTS, CoverageRecord, Status, coverage_report,
)


class CoverageTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(PILLARS), 23)
        self.assertEqual(len(ENVIRONMENTAL_DOMAINS), 30)
        self.assertEqual(len(REQUIREMENTS), 413)
        self.assertEqual(len(set(REQUIREMENTS)), 413)

    def test_unknown_is_not_complete(self):
        result = coverage_report()
        self.assertEqual(result["status_counts"]["NOT_ASSESSED"], 413)
        self.assertEqual(result["declared_validated_fraction"], 0)
        self.assertFalse(result["production_readiness_certified"])

    def test_evidence_required(self):
        with self.assertRaises(ValueError):
            CoverageRecord(REQUIREMENTS[0], Status.OPERATIONAL)

    def test_duplicate_rejected(self):
        row = CoverageRecord(REQUIREMENTS[0], Status.NOT_ASSESSED)
        with self.assertRaises(ValueError):
            coverage_report((row, row))

    def test_declared_not_certified(self):
        row = CoverageRecord(REQUIREMENTS[0], Status.VALIDATED, ("fixture",), "reviewer", "test")
        result = coverage_report((row,))
        self.assertAlmostEqual(result["declared_validated_fraction"], 1/413)
        self.assertFalse(result["evidence_independently_verified"])
        self.assertFalse(result["publication_authorized"])
