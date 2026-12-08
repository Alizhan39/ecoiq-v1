from dataclasses import replace
from datetime import date
import unittest

from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.evidence import CAUSAL_SUPPORT
from ecoiq_os.research_contract import (
    DataKind, Observation, Provenance, Study, EthicalLimit, digest,
)
from ecoiq_os.scientific_dispatch import MODULES, run_study
from islamic_knowledge.contracts import KnowledgeBinding, PrincipleDefinition
from mizan.system_balance import BalanceDimension, IMBALANCED, assess_balance


def source():
    return Provenance("fixture", "1", "synthetic", "a"*64,
                      date(2020, 1, 1), "fixture", "synthetic", "owned")


def study():
    case = EcoIQOSCase("fixture", "government", "test",
                        UniversalFlowGraph((), ()),
                        assess_balance(scope_level="company",
                            dimensions=[BalanceDimension("economic", IMBALANCED)]),
                        CAUSAL_SUPPORT)
    return Study(case, "study", "1", "b"*64, "fixture", "2020",
                 "synthetic", ("assumption",), ("limitation",), (source(),))


class ResearchContractTests(unittest.TestCase):
    def test_missing_not_zero(self):
        obs = Observation("water_withdrawal", None, "m3", DataKind.UNAVAILABLE,
                          "site", "2020", None)
        self.assertIsNone(obs.value)
        with self.assertRaises(ValueError):
            replace(obs, value=0)

    def test_units_and_provenance(self):
        obs = Observation("energy_use", 1, "MWh", DataKind.OBSERVED,
                          "site", "2020", source())
        for kwargs in ({"unit": "m3"}, {"provenance": None}, {"value": float("nan")},
                       {"uncertainty": (2, 3)}):
            with self.assertRaises(ValueError):
                replace(obs, **kwargs)

    def test_rights(self):
        with self.assertRaises(ValueError):
            replace(source(), rights="permission_pending")

    def test_unreviewed_principle_blocks(self):
        binding = KnowledgeBinding(PrincipleDefinition("fixture", "mizan", "1",
                                   "synthetic statement", "site", ()))
        limit = EthicalLimit("cap", "water_withdrawal", "site", "2020", "le",
                             10, "m3", binding, source(), "reviewer", "a"*64)
        obs = Observation("water_withdrawal", 9, "m3", DataKind.OBSERVED,
                          "site", "2020", source())
        with self.assertRaises(ValueError):
            limit.evaluate(obs)

    def test_registry_and_dispatch(self):
        self.assertEqual(len(MODULES), 10)
        result = run_study(study(), "optimization",
                           {"method": "numpy", "inputs": {"values": [2, 3], "weights": [1, 2]}})
        self.assertEqual(result["result"]["result"], 8)
        self.assertEqual(result["result_sha256"], digest(result["result"]))
        self.assertFalse(result["implementation_authorized"])
        self.assertFalse(result["publication_authorized"])
        self.assertIsNone(result["confidence_level"])

    def test_unknown_dispatch(self):
        with self.assertRaises(ValueError):
            run_study(study(), "arbitrary", {})
