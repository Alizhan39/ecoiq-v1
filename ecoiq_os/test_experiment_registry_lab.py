import importlib.util
import tempfile
import unittest

from ecoiq_os.experiment_registry_lab import record_experiment, compare_runs
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(blocked=False):
    case=EcoIQOSCase("synthetic","manufacturing","experiment comparison",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("safety",blocked,"worker","Safety","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("illustrative data",))
    report={"case_id":"synthetic","publication_authorized":False,
            "implementation_authorized":False,"requires_human_review":True}
    data=dict(experiment="fixture",algorithm="baseline",algorithm_version="1",
              dataset_sha256="a"*64,evaluation_sha256="b"*64,code_sha256="c"*64,
              seed=42,metrics={"mae":2.0},metric_units={"mae":"units"},
              parameters={"epochs":10},report=report)
    return ctx,data


class RegistryValidationTests(unittest.TestCase):
    def test_kernel_gate(self):
        ctx,data=fixture(True)
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                record_experiment(ctx,root=root,**data)

    def test_unknown_metric(self):
        ctx,data=fixture()
        data["metrics"]["mae"]=None
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                record_experiment(ctx,root=root,**data)

    def test_publication_rejected(self):
        ctx,data=fixture()
        data["report"]["publication_authorized"]=True
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                record_experiment(ctx,root=root,**data)

    def test_bad_digest(self):
        ctx,data=fixture()
        data["dataset_sha256"]="unverified"
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                record_experiment(ctx,root=root,**data)


@unittest.skipUnless(importlib.util.find_spec("mlflow"),"optional MLflow")
class RegistryIntegrationTests(unittest.TestCase):
    def test_tracking_versions_and_comparison(self):
        ctx,data=fixture()
        with tempfile.TemporaryDirectory() as root:
            a=record_experiment(ctx,root=root,**data,model_parameters={"weights":[1,2]})
            data["metrics"]={"mae":1.0}
            b=record_experiment(ctx,root=root,**data,model_parameters={"weights":[2,3]})
            self.assertEqual(a["candidate"]["version"],"1")
            self.assertEqual(b["candidate"]["version"],"2")
            self.assertFalse(b["implementation_authorized"])
            result=compare_runs(ctx,root=root,experiment="fixture",dataset_sha256="a"*64,
                evaluation_sha256="b"*64,metric="mae",unit="units",direction="min")
            self.assertEqual([r["value"] for r in result["runs"]],[1.0,2.0])
            self.assertIsNone(result["selected_model"])
            self.assertFalse(result["publication_authorized"])

    def test_different_evaluation_excluded(self):
        ctx,data=fixture()
        with tempfile.TemporaryDirectory() as root:
            record_experiment(ctx,root=root,**data)
            data["evaluation_sha256"]="d"*64
            record_experiment(ctx,root=root,**data)
            r=compare_runs(ctx,root=root,experiment="fixture",dataset_sha256="a"*64,
                evaluation_sha256="b"*64,metric="mae",unit="units",direction="min")
            self.assertEqual(len(r["runs"]),1)
            r=compare_runs(ctx,root=root,experiment="fixture",dataset_sha256="a"*64,
                evaluation_sha256="b"*64,metric="mae",unit="other",direction="min")
            self.assertEqual(r["runs"],[])
