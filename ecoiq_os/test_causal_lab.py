import importlib.util
import unittest

import numpy as np

from ecoiq_os.causal_lab import estimate_effect
from ecoiq_os.evidence import UNTESTED
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.scientific_lab import ResearchContext
from mizan.system_balance import assess_balance, BalanceDimension, IMBALANCED


def fixture():
    rng=np.random.default_rng(19)
    z=rng.normal(size=(1200,1))
    p=1/(1+np.exp(-.7*z[:,0]))
    t=rng.binomial(1,p)
    y=3*t+2*z[:,0]+rng.normal(scale=.5,size=len(t))
    case=EcoIQOSCase("synthetic","government","test a hypothesis",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                                   dimensions=[BalanceDimension("economic",IMBALANCED)]),
                    UNTESTED)
    ctx=ResearchContext(case,("synthetic fixture",),("known simulated mechanism",))
    data=dict(treatment=t.tolist(),outcome=y.tolist(),controls=z.tolist(),
              control_names=["C"],edges=[("C","T"),("C","Y"),("T","Y")],
              outcome_unit="synthetic",population="simulated",period="fixture")
    return ctx,data


class CausalValidationTests(unittest.TestCase):
    def test_unknown(self):
        ctx,data=fixture()
        data["outcome"][0]=None
        with self.assertRaises(ValueError):
            estimate_effect(ctx,**data)

    def test_cycle(self):
        ctx,data=fixture()
        data["edges"].append(("Y","C"))
        with self.assertRaises(ValueError):
            estimate_effect(ctx,**data)

    def test_missing_edge(self):
        ctx,data=fixture()
        data["edges"].pop()
        with self.assertRaises(ValueError):
            estimate_effect(ctx,**data)

    def test_nonbinary(self):
        ctx,data=fixture()
        data["treatment"][0]=2
        with self.assertRaises(ValueError):
            estimate_effect(ctx,**data)

    def test_missing_metadata(self):
        ctx,data=fixture()
        data["population"]=""
        with self.assertRaises(ValueError):
            estimate_effect(ctx,**data)


@unittest.skipUnless(importlib.util.find_spec("dowhy") and importlib.util.find_spec("econml"),
                     "optional causal runtime")
class CausalNumericalTests(unittest.TestCase):
    def test_recover_simulated_effect_without_promotion(self):
        ctx,data=fixture()
        result=estimate_effect(ctx,**data)
        self.assertAlmostEqual(result["dowhy_ate"],3,delta=.2)
        self.assertAlmostEqual(result["econml_ate"],3,delta=.2)
        self.assertLess(result["econml_ci95"][0],result["econml_ci95"][1])
        self.assertEqual(result["evidence_status"],UNTESTED)
        self.assertFalse(result["evidence_promotion_authorized"])
        self.assertFalse(result["implementation_authorized"])
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(result["placebo_repeats"],20)
