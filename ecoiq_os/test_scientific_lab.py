import unittest
import importlib.util

from ecoiq_os import scientific_lab as lab
from ecoiq_os.flow import FlowNode, FlowEdge, UniversalFlowGraph
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.evidence import CAUSAL_SUPPORT, ASSOCIATION_ONLY
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


class ScientificLabTests(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(lab.weighted_total([2,3],[4,5]),23)
        for invalid in (None, True, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                lab.weighted_total([invalid],[1])

    def test_linear(self):
        result=lab.linear_allocation([1,2],[[-1,-1]],[ -3])
        self.assertEqual(result["status"],"SOLVED")
        self.assertAlmostEqual(result["objective"],3)
        self.assertIsNone(lab.linear_allocation([1],[[1]],[-1])["solution"])

    def test_graph(self):
        graph=UniversalFlowGraph((FlowNode("a","A","source"),FlowNode("b","B","sink")),
          (FlowEdge("e","a","b","water",None,"m3"),FlowEdge("f","a","b","water",0,"m3")))
        g=lab.flow_network(graph)
        self.assertEqual(g.number_of_edges(),2)
        self.assertIsNone(g["a"]["b"]["e"]["value"])
        self.assertEqual(g["a"]["b"]["f"]["value"],0)

    def test_monte_carlo(self):
        a=lab.monte_carlo([2],[[1]],[1],seed=42,samples=100)
        self.assertEqual(a,lab.monte_carlo([2],[[1]],[1],seed=42,samples=100))
        with self.assertRaises(ValueError):
            lab.monte_carlo([2],[[-1]],[1],seed=42)

    def test_dynamics(self):
        self.assertAlmostEqual(lab.stock_flow([10],[[0]],1)["stocks"][-1][0],10)

    def test_association(self):
        result=lab.adjusted_association([0,1,0,1,0,1],[1,3,2,4,3,5],[[0],[0],[1],[1],[2],[2]])
        self.assertAlmostEqual(result["coefficient"],2)
        self.assertEqual(result["evidence_status"],ASSOCIATION_ONLY)
        self.assertIsNone(result["causal_effect"])

    def test_pareto(self):
        self.assertEqual(lab.pareto_front([[1,3],[2,2],[3,4]]),[0,1])

    def test_rl(self):
        a=lab.tabular_q_learning([[[1],[1]]],[[0,1]],seed=7)
        self.assertEqual(a["policy"],[1])
        self.assertFalse(a["implementation_authorized"])

    def test_kernel_gate(self):
        graph=UniversalFlowGraph((),())
        dims=[BalanceDimension("economic",IMBALANCED)]
        # Discover a valid domain from the existing registry rather than invent one.
        from ecoiq_os.domains import get_domain
        domain=None
        for key in ("government","government_public_systems","government_public","manufacturing","energy","water","agriculture","oil_gas"):
            try:
                get_domain(key)
                domain=key
                break
            except ValueError:
                continue
        self.assertIsNotNone(domain)
        for constraints in ([],[MizanConstraint("safety",True,"worker","Safety breach","test")]):
            case=EcoIQOSCase("case",domain,"test",graph,assess_balance(scope_level="company",dimensions=dims,constraints=constraints),CAUSAL_SUPPORT)
            ctx=lab.ResearchContext(case,("test-source",),("synthetic fixture",))
            if constraints:
                with self.assertRaises(ValueError):
                    ctx.report("test",{})
            else:
                self.assertFalse(ctx.report("test",{})["implementation_authorized"])

    @unittest.skipUnless(importlib.util.find_spec("pyomo") and importlib.util.find_spec("highspy"),"optional solver")
    def test_pyomo(self):
        result=lab.industrial_allocation([1,2],[[-1,-1]],[-3])
        self.assertAlmostEqual(result["objective"],3)

    @unittest.skipUnless(importlib.util.find_spec("ortools"),"optional solver")
    def test_ortools(self):
        self.assertEqual(lab.transport_assignment([[1,5],[5,1]])["objective"],2)
