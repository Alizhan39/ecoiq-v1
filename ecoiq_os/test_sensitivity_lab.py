import importlib.util
import unittest

from ecoiq_os.sensitivity_lab import analyze_sensitivity
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(blocked=False):
    case=EcoIQOSCase("synthetic","manufacturing","sensitivity",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("safety",blocked,"worker","Safety","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("independent uniform inputs",))
    params=[dict(name=n,lower=0,upper=1,unit="unit",source="fixture")
            for n in ("a","b","unused")]
    data=dict(parameters=params,linear=[3,1,0],quadratic=[[0,0,0],[0,0,0],[0,0,0]],
              offset=0,output_unit="unit",model_source="fixture",samples=512,seed=42)
    return ctx,data


class SensitivityValidationTests(unittest.TestCase):
    def test_kernel_gate(self):
        ctx,data=fixture(True)
        with self.assertRaises(ValueError):
            analyze_sensitivity(ctx,**data)

    def test_unknown(self):
        ctx,data=fixture()
        data["linear"][0]=None
        with self.assertRaises(ValueError):
            analyze_sensitivity(ctx,**data)

    def test_invalid_bounds(self):
        ctx,data=fixture()
        data["parameters"][0]["upper"]=0
        with self.assertRaises(ValueError):
            analyze_sensitivity(ctx,**data)

    def test_invalid_sobol_size(self):
        ctx,data=fixture()
        data["samples"]=100
        with self.assertRaises(ValueError):
            analyze_sensitivity(ctx,**data)


@unittest.skipUnless(importlib.util.find_spec("SALib"),"optional SALib")
class SensitivityNumericalTests(unittest.TestCase):
    def test_sobol_known_variance_shares(self):
        ctx,data=fixture()
        report=analyze_sensitivity(ctx,**data)
        self.assertEqual(report,analyze_sensitivity(ctx,**data))
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])
        r=report["result"]
        self.assertFalse(r["evidence_promotion_authorized"])
        self.assertEqual(r["evaluations"],512*5)
        rows={x["parameter"]:x for x in r["indices"]}
        self.assertAlmostEqual(rows["a"]["S1"],.9,delta=.05)
        self.assertAlmostEqual(rows["b"]["ST"],.1,delta=.05)
        self.assertAlmostEqual(rows["unused"]["ST"],0,delta=1e-10)

    def test_morris(self):
        ctx,data=fixture()
        data.update(method="morris",samples=64)
        r=analyze_sensitivity(ctx,**data)["result"]
        self.assertEqual(r["evaluations"],64*4)
        rows={x["parameter"]:x for x in r["indices"]}
        self.assertAlmostEqual(rows["a"]["mu_star"],3)
        self.assertAlmostEqual(rows["b"]["mu_star"],1)
        self.assertAlmostEqual(rows["unused"]["mu_star"],0)

    def test_constant_output(self):
        ctx,data=fixture()
        data["linear"]=[0,0,0]
        r=analyze_sensitivity(ctx,**data)["result"]
        self.assertEqual(r["status"],"CONSTANT_OUTPUT")
        self.assertIsNone(r["indices"])

    def test_interactions(self):
        ctx,data=fixture()
        data["linear"]=[0,0,0]
        data["quadratic"]=[[0,1,0],[1,0,0],[0,0,0]]
        r=analyze_sensitivity(ctx,**data)["result"]
        row=r["indices"][0]
        self.assertAlmostEqual(row["S1"],3/7,delta=.08)
        self.assertAlmostEqual(row["ST"],4/7,delta=.08)
