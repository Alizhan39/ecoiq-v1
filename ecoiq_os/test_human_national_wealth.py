from dataclasses import replace
from datetime import date
import unittest

from ecoiq_os.human_national_wealth import (
    CAPITALS, WELFARE_DOMAINS, CapitalAccount, ServiceAccess,
    GenerationScenario, capital_accounts, access_report, generation_screen,
)
from ecoiq_os.research_contract import Provenance


def source(scope="fixture"):
    return Provenance("fixture", "1", "synthetic", "a"*64,
                      date(2020, 1, 1), scope, "synthetic", "owned")


class HumanWealthTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(set(CAPITALS)), 15)
        self.assertEqual(len(set(WELFARE_DOMAINS)), 23)

    def test_accounts(self):
        row = CapitalAccount("water", "water", "fixture", "2020", "m3",
                             100, 20, 30, 90, source(), ("natural",))
        result = capital_accounts([row], scope="fixture", period="2020", tolerance=0)
        self.assertEqual(result["accounts"][0]["residual"], 0)
        self.assertEqual(result["accounts"][0]["change"], -10)
        self.assertIsNone(result["national_wealth_total"])
        with self.assertRaises(ValueError):
            capital_accounts([row, replace(row, category="natural", tags=())],
                             scope="fixture", period="2020", tolerance=0)

    def test_missing_account(self):
        row = CapitalAccount("water", "water", "fixture", "2020", "m3",
                             None, 20, 30, 90, source())
        result = capital_accounts([row], scope="fixture", period="2020", tolerance=0)
        self.assertEqual(result["accounts"][0]["status"], "UNKNOWN")

    def test_weighted_access(self):
        a = ServiceAccess("a", "clean_water_access", "2020", "fixture", 1000, 900, source("a"))
        b = replace(a, region="b", population=100, served=50, source=source("b"))
        self.assertIsNone(access_report([a,b])["population_weighted_access_pct"])
        result = access_report([a,b], disjoint_regions_confirmed=True)
        self.assertAlmostEqual(result["population_weighted_access_pct"], 950/1100*100)
        self.assertEqual(result["regional_gap_percentage_points"], 40)
        self.assertFalse(result["individual_eligibility_authorized"])

    def test_small_cells(self):
        row = ServiceAccess("a", "housing", "2020", "fixture", 100, 99, source("a"))
        result = access_report([row], disjoint_regions_confirmed=True)
        self.assertEqual(result["regions"][0]["status"], "SUPPRESSED")
        self.assertIsNone(result["regions"][0]["served"])
        self.assertIsNone(result["population_weighted_access_pct"])

    def test_incomparable(self):
        a = ServiceAccess("a", "housing", "2020", "fixture", 100, 50, source("a"))
        with self.assertRaises(ValueError):
            access_report([a, replace(a, region="b", definition="different", source=source("b"))])
        with self.assertRaises(ValueError):
            replace(a, served=101)

    def test_generation_screen(self):
        row = GenerationScenario("water", 50, "m3", 100, 90, (80,100), 85, source())
        self.assertEqual(generation_screen(row)["status"], "POSSIBLE_DEFICIT")
        self.assertEqual(generation_screen(replace(row,minimum=80))["status"], "WITHIN_DECLARED_MINIMUM")
        self.assertEqual(generation_screen(replace(row,minimum=101))["status"], "BELOW_DECLARED_MINIMUM")
        self.assertEqual(generation_screen(replace(row,uncertainty=None))["status"], "UNKNOWN")
        self.assertFalse(generation_screen(row)["implementation_authorized"])
