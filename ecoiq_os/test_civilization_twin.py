from dataclasses import replace
from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from ecoiq_os.research_contract import Provenance
from ecoiq_os.kernel import EcoIQOSCase, SIMULATE_ISLAH
from ecoiq_os.civilization_twin import InitialState, AnnualInputs, simulate


class TwinTests(TestCase):
    def setUp(self):
        self.source = Provenance("fixture","1","synthetic","a"*64,date.today(),
                                 "KAZ","synthetic","owned")
        self.case = EcoIQOSCase.__new__(EcoIQOSCase)
        object.__setattr__(self.case,"case_id","fixture")
        self.initial = InitialState(100,1000,self.source)
        self.annual = tuple(AnnualInputs(y,0,100,0,20,100,1,1,500,.5,100,1,1,10,.2,self.source)
                            for y in range(1,6))
        self.args = dict(scope="KAZ",base_year=2026,case=self.case)

    @patch("ecoiq_os.civilization_twin.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_conservation_and_coupling(self, evaluate):
        report = simulate(self.initial,self.annual,**self.args)
        first = report["history"][0]
        self.assertEqual(first["industrial_output_t"],100)
        self.assertEqual(first["water_closing_m3"],880)
        self.assertAlmostEqual(first["water_balance_residual_m3"],0)
        self.assertFalse(report["implementation_authorized"])
        self.assertEqual(report,simulate(self.initial,self.annual,**self.args))

    @patch("ecoiq_os.civilization_twin.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_energy_shortage_blocks_industry(self, evaluate):
        annual = (replace(self.annual[0],energy_supply_mwh=120),*self.annual[1:])
        first = simulate(self.initial,annual,**self.args)
        self.assertEqual(first["history"][0]["industrial_output_t"],0)
        self.assertEqual(first["history"][0]["unmet_household_water_m3"],60)
        self.assertTrue(first["blocked"])

    @patch("ecoiq_os.civilization_twin.evaluate_case",
           return_value=SimpleNamespace(blocked_by=[],next_stage=SIMULATE_ISLAH))
    def test_reserve_deficit(self, evaluate):
        annual = (replace(self.annual[0],closing_water_reserve_m3=2000),*self.annual[1:])
        report = simulate(self.initial,annual,**self.args)
        self.assertEqual(report["history"][0]["industrial_output_t"],0)
        self.assertIn("ECOLOGICAL_OR_PHYSICAL_DEFICIT",report["blocked"][0]["reasons"])

    def test_incomplete_horizon(self):
        with self.assertRaises(ValueError):
            simulate(self.initial,self.annual[:4],**self.args)
