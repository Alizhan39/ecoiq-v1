from datetime import date
import unittest

from ecoiq_os.research_contract import Provenance
from ecoiq_os.green_compute import (
    ResourceBudget, EnergyAssumption, admit_research, estimate_energy,
    observed_usage, cache_identity, measure_offline,
)


class GreenComputeTests(unittest.TestCase):
    def setUp(self):
        self.budget = ResourceBudget(10, 10, 1024, 100)
        self.source = Provenance("fixture","1","synthetic","a"*64,date(2020,1,1),
                                 "fixture","synthetic","owned")

    def test_admission(self):
        self.assertFalse(admit_research("neural",execution_profile="web",input_items=1,budget=self.budget)["admitted"])
        self.assertFalse(admit_research("optimization",execution_profile="offline",input_items=101,budget=self.budget)["admitted"])
        self.assertTrue(admit_research("optimization",execution_profile="offline",input_items=100,budget=self.budget)["admitted"])
        self.assertFalse(admit_research("optimization",execution_profile="offline",input_items=100,budget=self.budget)["execution_authorized"])

    def test_estimates(self):
        self.assertIsNone(estimate_energy(3600,None)["estimated_kwh"])
        result=estimate_energy(3600,EnergyAssumption(100,400,self.source))
        self.assertAlmostEqual(result["estimated_kwh"],.1)
        self.assertAlmostEqual(result["estimated_gco2e"],40)
        self.assertFalse(result["measured"])

    def test_budget(self):
        result=observed_usage(wall_seconds=11,cpu_seconds=2,peak_rss_mib=1025,budget=self.budget)
        self.assertEqual(result["exceeded"],["WALL","PROCESS_PEAK_RSS"])
        self.assertFalse(result["hard_limits_enforced"])

    def test_measurement(self):
        result=measure_offline(lambda:42,budget=self.budget)
        self.assertEqual(result["result"],42)
        self.assertGreaterEqual(result["usage"]["wall_seconds"],0)

    def test_cache_scope(self):
        args=dict(tenant_scope="a",authorization_scope="read",module="optimization",model_version="1",
                  code_sha256="a"*64,source_hashes=("b"*64,),input_sha256="c"*64,policy_version="1")
        key=cache_identity(**args)
        for name,value in (("tenant_scope","b"),("authorization_scope","admin"),("policy_version","2"),("input_sha256","d"*64)):
            self.assertNotEqual(key,cache_identity(**(args|{name:value})))
        with self.assertRaises(ValueError):
            cache_identity(**(args|{"input_sha256":"invalid"}))

    def test_invalid_numeric(self):
        with self.assertRaises(ValueError):
            ResourceBudget(float("nan"),10,1024,100)
        with self.assertRaises(ValueError):
            estimate_energy(-1,None)
