from dataclasses import replace
from unittest import TestCase

from ecoiq_os.evidence import NOT_ALLOWED, UNTESTED, intervention_permission
from ecoiq_os.formula_discovery import Formula, Observation, discover


def rows():
    return tuple(Observation(2000 + i, float(i), float(3 + 2 * i), f"synthetic:{i}") for i in range(8))


def fit(data=None, **kwargs):
    options = dict(dataset_id="water-demo", dataset_kind="synthetic", input_unit="m3", output_unit="m3", holdout_start=2005)
    options.update(kwargs)
    return discover(rows() if data is None else data, **options)


class FormulaDiscoveryTests(TestCase):
    def test_recovers_synthetic_affine_relationship(self):
        report = fit()
        self.assertEqual(report.selected.family, "affine")
        self.assertAlmostEqual(report.selected.intercept, 3)
        self.assertAlmostEqual(report.selected.slope, 2)
        self.assertAlmostEqual(report.holdout_rmse, 0)
        self.assertGreater(report.baseline_holdout_rmse, report.holdout_rmse)
        self.assertTrue(report.holdout_outside_training_range)
        self.assertEqual(report.training_periods, tuple(range(2000, 2005)))
        self.assertEqual(report.holdout_periods, tuple(range(2005, 2008)))

    def test_holdout_cannot_change_fit_or_selection(self):
        original = fit()
        altered = tuple(replace(r, y=999.0) if r.period >= 2005 else r for r in rows())
        changed = fit(altered)
        self.assertEqual(original.selected, changed.selected)
        self.assertEqual(original.training_rmse, changed.training_rmse)
        self.assertGreater(changed.holdout_rmse, original.holdout_rmse)
        self.assertNotEqual(original.dataset_sha256, changed.dataset_sha256)

    def test_zero_is_valid_unknown_is_not(self):
        data = tuple(replace(r, y=0.0) for r in rows())
        self.assertEqual(fit(data).holdout_rmse, 0.0)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            fit((replace(data[0], y=None),) + data[1:])

    def test_constant_input_keeps_constant_model(self):
        report = fit(tuple(replace(r, x=2.0) for r in rows()))
        self.assertEqual(report.selected.family, "constant")

    def test_proportional_model(self):
        report = fit(tuple(replace(r, y=2 * r.x) for r in rows()))
        self.assertEqual(report.selected.family, "proportional")
        self.assertAlmostEqual(report.selected.slope, 2)

    def test_order_independent_digest(self):
        self.assertEqual(fit().dataset_sha256, fit(tuple(reversed(rows()))).dataset_sha256)

    def test_source_and_units_bound_to_digest(self):
        r = rows()
        self.assertNotEqual(fit().dataset_sha256, fit((replace(r[0], source_ref="new"),) + r[1:]).dataset_sha256)
        self.assertNotEqual(fit().dataset_sha256, fit(input_unit="litre").dataset_sha256)

    def test_validates_observations(self):
        for v in (True, float("nan"), float("inf"), 1e13, 10**1000, "5"):
            with self.subTest(v=v), self.assertRaises(ValueError):
                Observation(2000, v, 1, "ref")
        with self.assertRaises(ValueError):
            Observation(2000, 1, 1, "")
        with self.assertRaises(ValueError):
            Observation(True, 1, 1, "ref")

    def test_duplicate_year_and_invalid_split(self):
        with self.assertRaisesRegex(ValueError, "only once"):
            fit(rows() + (rows()[0],))
        with self.assertRaises(ValueError):
            fit(holdout_start=2001)
        with self.assertRaises(ValueError):
            fit(holdout_start=2007)
        with self.assertRaises(ValueError):
            fit(list(rows()))

    def test_no_claim_to_causality_or_permission(self):
        for kind in ("synthetic", "observed"):
            report = fit(dataset_kind=kind)
            self.assertEqual(report.evidence_status, UNTESTED)
            self.assertTrue(report.requires_review)
            self.assertEqual(intervention_permission(report.evidence_status), NOT_ALLOWED)

    def test_rejects_arbitrary_family_and_bad_coefficients(self):
        for args in (("eval", 0, 1), ("constant", 0, 1), ("proportional", 1, 1), ("affine", float("nan"), 1), ("affine", 10**1000, 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Formula(*args)
