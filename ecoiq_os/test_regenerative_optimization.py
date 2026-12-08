from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from ecoiq_os.research_contract import Provenance
from ecoiq_os.kernel import EcoIQOSCase, SIMULATE_ISLAH
from ecoiq_os.regenerative_optimization import AnnualScenario, Portfolio, compare_portfolios, HORIZONS, GATES


class RegenerativeTests(TestCase):
    def setUp(self):
        self.source = Provenance("fixture","1","synthetic","a"*64,date.today(),
                                 "KAZ","synthetic scenario","owned")
        self.case = EcoIQOSCase.__new__(EcoIQOSCase)
        object.__setattr__(self.case, "case_id", "fixture")
        self.args = dict(scope="KAZ",base_year=2026,resource_unit="m3",
                         metric_units=("KZT","m3","tCO2e","t","person_year","ha_year","KZT"),
                         baseline_key="baseline")

    def portfolio(self,key,cost=10,water=5,gates=None,deficit_year=None,missing=False):
        rows = tuple(AnnualScenario(y, 10 if y==deficit_year else 100,20,10,water,
                     (cost,water,2,3,None if missing else 0,4,5),self.source)
                     for y in range(1,101))
        return Portfolio(key,self.case,gates if gates is not None else (True,)*len(GATES),
                         (("stress",rows),))

    @patch("ecoiq_os.regenerative_optimization.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_dominance(self, evaluate):
        report = compare_portfolios((self.portfolio("baseline"),self.portfolio("improved",cost=8)),**self.args)
        for h in HORIZONS:
            self.assertEqual(report["pareto_by_horizon"][str(h)],["improved"])
        self.assertEqual(report["portfolios"]["improved"]["horizons"]["100"][0],800)
        self.assertIsNone(report["selected"])
        self.assertFalse(report["implementation_authorized"])

    @patch("ecoiq_os.regenerative_optimization.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_late_breach_blocks_every_horizon(self, evaluate):
        report = compare_portfolios((self.portfolio("baseline"),self.portfolio("cheap",cost=1,deficit_year=100)),**self.args)
        self.assertIn("RESOURCE_BUDGET",report["portfolios"]["cheap"]["blocked_by"])
        self.assertEqual(report["pareto_by_horizon"]["5"],["baseline"])

    @patch("ecoiq_os.regenerative_optimization.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_missing_and_ethics(self, evaluate):
        report = compare_portfolios((self.portfolio("baseline"),self.portfolio("unknown",missing=True),
                   self.portfolio("unsafe",gates=(True,False,True,True,True,True,None))),**self.args)
        self.assertIn("MISSING_METRIC",report["portfolios"]["unknown"]["blocked_by"])
        self.assertIn("safety",report["portfolios"]["unsafe"]["blocked_by"])
        self.assertIn("ethical_review",report["portfolios"]["unsafe"]["blocked_by"])
