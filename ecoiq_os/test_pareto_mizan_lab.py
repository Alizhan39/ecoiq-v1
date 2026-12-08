import importlib.util
import unittest

from ecoiq_os.pareto_mizan_lab import optimize_mizan
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(breached=False):
    case=EcoIQOSCase("synthetic","government","resource tradeoff",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("water_cap",breached,"water","Water limit","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("affine synthetic model",))
    def metric(name,dimension,direction,coefficients,unit):
        return dict(name=name,dimension=dimension,direction=direction,
                    coefficients=coefficients,offset=0,unit=unit,source="fixture")
    data=dict(variable_names=["production"],lower=[0],upper=[10],
              objectives=[metric("output","economic","max",[2],"units"),
                          metric("water","water","min",[1],"m3")],
              constraints=[dict(metric("water_cap","water","le",[1],"m3"),limit=5)],
              population=40,generations=40,seed=12)
    return ctx,data


class ParetoValidationTests(unittest.TestCase):
    def test_kernel_block(self):
        ctx,data=fixture(True)
        with self.assertRaises(ValueError):
            optimize_mizan(ctx,**data)

    def test_missing_constraint(self):
        ctx,data=fixture()
        data["constraints"][0]["name"]="other"
        with self.assertRaises(ValueError):
            optimize_mizan(ctx,**data)

    def test_source_mismatch(self):
        ctx,data=fixture()
        data["constraints"][0]["source"]="other"
        with self.assertRaises(ValueError):
            optimize_mizan(ctx,**data)

    def test_unknown_coefficients(self):
        ctx,data=fixture()
        data["objectives"][0]["coefficients"]=[None]
        with self.assertRaises(ValueError):
            optimize_mizan(ctx,**data)


@unittest.skipUnless(importlib.util.find_spec("pymoo"),"optional solver")
class ParetoNumericalTests(unittest.TestCase):
    def test_feasible_nondominated_reproducible(self):
        ctx,data=fixture()
        report=optimize_mizan(ctx,**data)
        self.assertEqual(report,optimize_mizan(ctx,**data))
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])
        result=report["result"]
        self.assertIsNone(result["single_mizan_score"])
        self.assertIsNone(result["selected_candidate"])
        self.assertGreater(result["candidate_count"],1)
        for c in result["candidates"]:
            self.assertLessEqual(c["variables"]["production"],5)
            self.assertGreaterEqual(c["constraint_slack"]["water_cap"],0)
            self.assertTrue(c["requires_candidate_mizan_review"])
            self.assertAlmostEqual(c["objectives"]["output"],2*c["variables"]["production"])
        for a in result["candidates"]:
            for b in result["candidates"]:
                av,bv=a["objectives"],b["objectives"]
                self.assertFalse(bv["output"]>=av["output"] and bv["water"]<=av["water"]
                                 and (bv["output"]>av["output"] or bv["water"]<av["water"]))

    def test_no_feasible_candidate(self):
        ctx,data=fixture()
        data["constraints"][0]["limit"]=-1
        result=optimize_mizan(ctx,**data)["result"]
        self.assertEqual(result["status"],"NO_VERIFIED_FEASIBLE_CANDIDATE")
        self.assertEqual(result["candidates"],[])
        self.assertFalse(result["global_optimality_proven"])
