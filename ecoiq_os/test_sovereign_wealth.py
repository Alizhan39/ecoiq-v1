from datetime import date
from dataclasses import replace
import unittest

from ecoiq_os.research_contract import Provenance
from ecoiq_os.sovereign_wealth import portfolio_snapshot, CapitalCandidate, screen_allocation


class SovereignTests(unittest.TestCase):
    def test_snapshot(self):
        data = portfolio_snapshot()
        self.assertEqual(len(data["rows"]), 10)
        self.assertFalse(data["complete_portfolio"])

    def test_constraints(self):
        source = Provenance("fixture", "1", "synthetic", "a"*64, date(2020,1,1),
                            "fixture", "synthetic", "owned")
        row = CapitalCandidate("a", 100, 5, 1000, 10, 20, 5, True, True, True, True, source)
        def run(item):
            return screen_allocation([item], budget_kzt=100, horizon_years=5,
                                     water_limit_m3=20, ghg_limit_tco2e=5)
        self.assertEqual(run(row)["status"], "PASSES_DECLARED_SCREEN_ONLY")
        self.assertFalse(run(row)["implementation_authorized"])
        self.assertEqual(run(replace(row,safety_gate=False))["status"], "BLOCKED")
        self.assertEqual(run(replace(row,water_m3=None))["status"], "BLOCKED")
        self.assertEqual(run(replace(row,cost_kzt=101))["status"], "BLOCKED")
