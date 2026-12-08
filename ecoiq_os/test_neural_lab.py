import unittest
import importlib.util

from ecoiq_os.neural_lab import TrainingConfig, train_regression
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def context(blocked=False):
    constraints = [MizanConstraint("safety",True,"worker","Safety breach","fixture")] if blocked else []
    case = EcoIQOSCase("test","government","synthetic neural experiment",UniversalFlowGraph((),()),
                       assess_balance(scope_level="company",dimensions=[BalanceDimension("economic",IMBALANCED)],
                                      constraints=constraints),CAUSAL_SUPPORT)
    return ResearchContext(case,("synthetic fixture",),("not actual observations",))


def fixture():
    return dict(features=[[i/100] for i in range(60)],targets=[2*i/100+1 for i in range(60)],
                periods=list(range(60)),feature_names=["synthetic_input"],target_unit="synthetic",
                config=TrainingConfig(epochs=30))


class NeuralLabTests(unittest.TestCase):
    def test_kernel_denial(self):
        with self.assertRaises(ValueError):
            train_regression(context(True), **fixture())

    def test_unknown_rejected(self):
        data=fixture()
        data["features"][0][0]=None
        with self.assertRaises(ValueError):
            train_regression(context(), **data)

    def test_nonchronological_rejected(self):
        data=fixture()
        data["periods"][0]=100
        with self.assertRaises(ValueError):
            train_regression(context(), **data)

    @unittest.skipUnless(importlib.util.find_spec("torch"),"optional CPU torch")
    def test_training_reproducibility(self):
        a=train_regression(context(), **fixture())
        b=train_regression(context(), **fixture())
        self.assertEqual(a,b)
        self.assertFalse(a["publication_authorized"])
        self.assertFalse(a["implementation_authorized"])
        self.assertEqual(a["result"]["split"]["test"],12)
        self.assertAlmostEqual(a["result"]["normalisation"]["feature_mean"][0],0.175)
        self.assertGreaterEqual(a["result"]["test_metrics"]["mae"],0)

    @unittest.skipUnless(importlib.util.find_spec("torch"),"optional CPU torch")
    def test_test_targets_do_not_change_training(self):
        data=fixture()
        a=train_regression(context(), **data)["result"]
        data["targets"][-12:]=[100]*12
        b=train_regression(context(), **data)["result"]
        self.assertEqual(a["model_parameters"],b["model_parameters"])
        self.assertEqual(a["normalisation"],b["normalisation"])
        self.assertNotEqual(a["test_metrics"],b["test_metrics"])
        self.assertNotEqual(a["dataset_sha256"],b["dataset_sha256"])
