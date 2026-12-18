import csv
import unittest
from io import StringIO
from construction_intelligence.control import FIELDS, FORMULA_SHA, inspect, MAX_BYTES


def fixture(*rows):
    out = StringIO()
    writer = csv.writer(out)
    writer.writerow(FIELDS)
    for row in rows:
        base = dict(work_id="W1", name="Masonry", unit="m2", total_quantity="100",
                    planned_quantity="80", reported_quantity="60", budget="1000",
                    actual_cost="750", currency="KZT", period="2026-12", source_ref="BOQ-1")
        base.update(row)
        writer.writerow([base[k] for k in FIELDS])
    return out.getvalue().encode()


class ControlTests(unittest.TestCase):
    def test_evm_and_conditional_eac(self):
        _, report = inspect(fixture({}))
        self.assertEqual(report["metrics"], {
            "bac": "1000.000000", "pv": "800.000000", "ev_reported": "600.000000",
            "ac": "750.000000", "spi": "0.750000", "cpi": "0.800000", "sv": "-200.000000",
            "cv": "-150.000000", "eac_conditional": "1250.000000", "etc_conditional": "500.000000",
            "vac_conditional": "-250.000000"})
        self.assertIsNone(report["completion_probability"])
        self.assertFalse(report["execution_authorized"])
        self.assertEqual(len(report["signals"]), 2)
        self.assertEqual(report["formula_sha256"], FORMULA_SHA)

    def test_multiple_units_weighted_by_budget_not_volume(self):
        _, report = inspect(fixture({}, dict(work_id="W2", unit="m3", budget="2000",
                                              reported_quantity="100", planned_quantity="100", actual_cost="1800")))
        self.assertEqual(report["metrics"]["ev_reported"], "2600.000000")
        self.assertEqual(report["metrics"]["bac"], "3000.000000")

    def test_missing_not_zero(self):
        _, report = inspect(fixture({}, dict(work_id="W2", budget="", reported_quantity="")))
        self.assertIsNone(report["metrics"]["pv"])
        self.assertIsNone(report["metrics"]["ev_reported"])
        self.assertIsNone(report["metrics"]["bac"])
        self.assertEqual(report["metrics"]["ac"], "1500.000000")
        self.assertEqual(report["coverage"]["budget"], {"known":1, "required":2})

    def test_measured_zero_is_valid_and_denominator_zero_unknown(self):
        _, report = inspect(fixture(dict(actual_cost="0", planned_quantity="0", reported_quantity="0")))
        self.assertEqual(report["metrics"]["ac"], "0.000000")
        self.assertIsNone(report["metrics"]["cpi"])
        self.assertIsNone(report["metrics"]["spi"])
        self.assertIsNone(report["metrics"]["eac_conditional"])

    def test_bad_quantities_and_invalid_values(self):
        for row in (dict(total_quantity="0"), dict(reported_quantity="101"), dict(budget="-1"),
                    dict(budget="NaN"), dict(actual_cost="Infinity"), dict(planned_quantity="1e3"),
                    dict(unit="unknown"), dict(currency="BTC"), dict(period="2026-13"), dict(source_ref="")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                inspect(fixture(row))

    def test_duplicate_and_mixed_scope_rejected(self):
        for row in ({}, dict(work_id="W2", currency="USD"), dict(work_id="W2", period="2027-01")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                inspect(fixture({}, row))

    def test_size_schema_encoding_and_quote_rejection(self):
        for raw in (b"x"*(MAX_BYTES+1), b"\xff", b"", b"work_id,name\nW1,X", fixture(),
                    fixture({}) + b'"unterminated'):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                inspect(raw)

    def test_deterministic_snapshot_and_revisions(self):
        a, r = inspect(fixture({}))
        b, s = inspect(fixture({}))
        self.assertEqual(a,b)
        self.assertEqual(r,s)
        _, changed = inspect(fixture(dict(reported_quantity="61")))
        self.assertNotEqual(changed["snapshot_sha256"], r["snapshot_sha256"])
        self.assertEqual(changed["formula_sha256"], r["formula_sha256"])

    def test_external_review_not_implied_by_claim(self):
        snap, report = inspect(fixture(dict(source_ref="APPROVED-1")))
        self.assertEqual(snap["source_authentication"], "NOT_VERIFIED")
        self.assertFalse(report["independently_verified"])
        self.assertFalse(report["publication_authorized"])
        self.assertTrue(report["requires_human_review"])

    def test_extreme_extrapolation_withheld(self):
        _, report = inspect(fixture(dict(total_quantity="99999999999999", reported_quantity="0.000001",
                                         planned_quantity="100", budget="100", actual_cost="99999999999999")))
        self.assertIsNone(report["metrics"]["eac_conditional"])
        self.assertIn("OUTSIDE_REPORTABLE_RANGE", [s["code"] for s in report["signals"]])
        self.assertNotEqual(report["metrics"]["cpi"], "0.000000")
