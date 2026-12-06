import importlib.util
import unittest
import numpy as np

from ecoiq_os.distributed_lab import evaluate_scenarios
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(blocked=False):
    case=EcoIQOSCase("synthetic","manufacturing","batch research",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("safety",blocked,"worker","Safety","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("explicit quadratic response",))
    data=dict(points=[[i,i+1] for i in range(24)],linear=[2,3],
              curvature=[[2,0],[0,0]],output_unit="unit",
              model_source="fixture",batch_size=8,workers=2)
    return ctx,data


class DistributedValidationTests(unittest.TestCase):
    def test_kernel_gate(self):
        ctx,data=fixture(True)
        with self.assertRaises(ValueError):
            evaluate_scenarios(ctx,**data,backend="serial")

    def test_unknown(self):
        ctx,data=fixture()
        data["points"][0][0]=None
        with self.assertRaises(ValueError):
            evaluate_scenarios(ctx,**data,backend="serial")

    def test_worker_budget(self):
        ctx,data=fixture()
        data["workers"]=5
        with self.assertRaises(ValueError):
            evaluate_scenarios(ctx,**data,backend="serial")

    def test_serial_reference(self):
        ctx,data=fixture()
        report=evaluate_scenarios(ctx,**data,backend="serial")
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])
        np.testing.assert_allclose(report["result"]["values"],[i*i+5*i+3 for i in range(24)])
        self.assertEqual(report["result"]["gpu_count"],0)


@unittest.skipUnless(importlib.util.find_spec("ray"),"optional Ray")
class RayIntegrationTests(unittest.TestCase):
    def test_real_local_workers(self):
        import ray
        ctx,data=fixture()
        serial=evaluate_scenarios(ctx,**data,backend="serial")["result"]
        actual=evaluate_scenarios(ctx,**data)["result"]
        self.assertEqual(actual["input_sha256"],serial["input_sha256"])
        self.assertTrue(actual["serial_parity_verified"])
        self.assertEqual(actual["values"],serial["values"])
        self.assertEqual(actual["tasks"],3)
        self.assertFalse(ray.is_initialized())
