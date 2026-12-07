from datetime import date
import unittest

from ecoiq_os.research_contract import Provenance
from ecoiq_os.planetary_cycles import (
    BOUNDARIES, BoundaryLimit, FlowQuantity, balance, resource_capacity,
    restoration_progress, screen_boundary,
)


def source(scope="basin"):
    return Provenance("fixture", "1", "synthetic", "a"*64,
                      date(2020, 1, 1), scope, "synthetic", "owned")


def q(key, value, unit="m3"):
    return FlowQuantity(key, value, unit, source() if value is not None else None)


class PlanetaryTests(unittest.TestCase):
    def test_nine_boundaries(self):
        self.assertEqual(len(set(BOUNDARIES)), 9)

    def test_no_automatic_downscaling(self):
        with self.assertRaises(ValueError):
            BoundaryLimit("freshwater_change", "withdrawal", "basin", "2020",
                          "m3", "le", 100, source("global"), "unverified")

    def test_uncertainty(self):
        limit = BoundaryLimit("freshwater_change", "withdrawal", "basin", "2020",
                              "m3", "le", 100, source(), "synthetic")
        def check(value, interval):
            return screen_boundary(limit, value=value, uncertainty=interval,
                                   scope="basin", period="2020", unit="m3",
                                   source=source())["status"]
        self.assertEqual(check(95, (90, 105)), "POSSIBLE_EXCEEDANCE")
        self.assertEqual(check(95, (90, 100)), "WITHIN_DECLARED_LIMIT")
        self.assertEqual(check(120, (110, 130)), "BEYOND_DECLARED_LIMIT")
        self.assertEqual(check(95, None), "UNKNOWN_UNCERTAINTY")
        self.assertEqual(check(None, None), "UNKNOWN")

    def test_water_balance(self):
        args = dict(cycle="water", scope="basin", period="2020", unit="m3",
                    opening=q("opening", 100), closing=q("closing", 110),
                    inflows=[q("in", 40)], outflows=[q("out", 30)], tolerance=.01)
        self.assertEqual(balance(**args)["residual"], 0)
        self.assertEqual(balance(**(args | {"outflows": [q("out", None)]}))["status"], "UNKNOWN")
        self.assertEqual(balance(**(args | {"outflows": [q("out", 20)]}))["status"], "UNRECONCILED")

    def test_energy_units(self):
        with self.assertRaises(ValueError):
            balance(cycle="energy", scope="basin", period="2020", unit="m3",
                    opening=q("a", 1), closing=q("b", 1), inflows=[], outflows=[], tolerance=0)
        result = balance(cycle="energy", scope="basin", period="2020", unit="MWh",
                         opening=q("a", 10, "MWh"), closing=q("b", 5, "MWh"),
                         inflows=[q("in", 20, "MWh")], outflows=[q("out", 25, "MWh")],
                         tolerance=0)
        self.assertEqual(result["residual"], 0)

    def test_capacity(self):
        result = resource_capacity(availability=q("available", 100),
                    ecological_reserve=q("reserve", 30), essential_needs=q("people", 25),
                    proposed_use=q("industry", 50), scope="basin", period="2020", unit="m3")
        self.assertEqual(result["remaining"], -5)
        self.assertEqual(result["status"], "BUDGET_DEFICIT")

    def test_restoration(self):
        result = restoration_progress(baseline=q("base", 20), current=q("now", 35),
                    target=q("target", 50), direction="increase", scope="basin",
                    unit="m3", indicator="synthetic")
        self.assertEqual(result["progress_fraction"], .5)
        self.assertIsNone(result["causal_effect"])
