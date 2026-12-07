from datetime import date, timedelta
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from ecoiq_os.research_contract import Provenance, digest
from ecoiq_os.risk_amanah import (
    RiskNode, Dependency, cascade, StressAccount, stress_test,
    AmanahReview, review_record, Alternative, compare_alternatives,
)
from ecoiq_os.kernel import EcoIQOSCase, EcoIQOSDecision, SIMULATE_ISLAH


def source():
    return Provenance("fixture","1","synthetic","a"*64,date(2020,1,1),
                      "fixture","synthetic","owned")


class RiskTests(TestCase):
    def test_cascade(self):
        nodes=[RiskNode("a","water",.8,source()),RiskNode("b","energy",0,source()),
               RiskNode("c","economic",0,source())]
        edges=[Dependency("a","b",.5,source()),Dependency("b","c",.5,source())]
        report=cascade(nodes,edges,rounds=5)
        self.assertAlmostEqual(report["loss_fraction"]["c"],.2)
        self.assertIsNone(report["probability"])
        self.assertTrue(report["converged"])

    def test_invalid_graph(self):
        node=RiskNode("a","water",0,source())
        with self.assertRaises(ValueError):
            cascade([node],[Dependency("a","b",.5,source())],rounds=2)
        with self.assertRaises(ValueError):
            replace(node,initial_loss=float("nan"))

    def test_stress(self):
        a=StressAccount("fixture","KZT","2020",100,40,20,10,source())
        report=stress_test(a,revenue_loss=.2,variable_cost_increase=.25,fixed_cost_increase=0)
        self.assertEqual(report["operating_cash_proxy"],10)
        self.assertEqual(report["after_debt_service_proxy"],0)
        self.assertFalse(report["implementation_authorized"])

    def test_zero_debt(self):
        a=StressAccount("fixture","KZT","2020",100,40,20,0,source())
        self.assertIsNone(stress_test(a,revenue_loss=0,variable_cost_increase=0,
                                     fixed_cost_increase=0)["debt_service_coverage_proxy"])

    def test_review_integrity(self):
        payload={"scope":"fixture","pareto_candidates":["a"]}
        report=payload | {"report_sha256":digest(payload),"selected":None,
                          "implementation_authorized":False,"publication_authorized":False,
                          "requires_human_review":True}
        today=date.today()
        receipt=AmanahReview(digest(payload),"owner","reviewer","reason","none declared",
                             today,today+timedelta(days=30),"refer_for_authorized_decision")
        self.assertFalse(review_record(report,receipt)["implementation_authorized"])
        with self.assertRaises(ValueError):
            review_record(report | {"scope":"changed"},receipt)
        with self.assertRaises(ValueError):
            replace(receipt,reviewer="owner")

    def test_pareto_and_gates(self):
        # Isolated adapter unit test; not a full kernel integration fixture.
        case=object.__new__(EcoIQOSCase)
        object.__setattr__(case,"case_id","fixture")
        a=Alternative("a",5,(1,2,3,4),(True,)*4,source(),case)
        b=replace(a,key="b",metrics=(2,3,4,5))
        c=replace(a,key="c",metrics=(0,0,0,0),gates=(False,True,True,True))
        with patch("ecoiq_os.risk_amanah.evaluate_case",
                   return_value=EcoIQOSDecision(SIMULATE_ISLAH,"fixture","fixture",True)):
            report=compare_alternatives([a,b,c],units=("KZT","m3","tCO2e","people"),
                                        scope="fixture",period="2020")
        self.assertEqual(report["pareto_candidates"],["a"])
        self.assertIn("c",report["blocked"])
        self.assertIsNone(report["selected"])
