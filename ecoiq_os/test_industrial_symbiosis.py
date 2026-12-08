from dataclasses import replace
from datetime import date
import unittest

from ecoiq_os.industrial_symbiosis import (
    Stream, ExchangeReview, screen_exchange, optimize_exchanges,
    restoration_scenario, RESTORATION_DOMAINS, RESOURCE_UNITS,
)
from ecoiq_os.national_gis import Location
from ecoiq_os.planetary_cycles import FlowQuantity
from ecoiq_os.research_contract import Provenance


def source():
    return Provenance("fixture", "1", "synthetic", "a"*64, date(2020, 1, 1),
                      "fixture", "synthetic", "owned")


def streams():
    s = Stream("s", "supplier", "reclaimed_water", "fixture-spec", "m3", "2020",
               100, 30, Location(0, 0), source())
    d = replace(s, key="d", organization="receiver", amount=60, reserve=0)
    review = ExchangeReview("s", "d", True, True, True, True, source(), "fixture",
                            2, 3, 10, .1, .2, .5)
    return s, d, review


class SymbiosisTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(RESTORATION_DOMAINS), 18)
        self.assertEqual(len(RESOURCE_UNITS), 10)

    def test_screen(self):
        s, d, review = streams()
        result = screen_exchange(s, d, review, max_distance_km=20)
        self.assertEqual(result["eligible_quantity"], 60)
        self.assertEqual(result["net_cost_saving_kzt_per_unit"], 5)
        self.assertFalse(result["implementation_authorized"])

    def test_hard_gates(self):
        s, d, review = streams()
        for state in (False, None):
            result = screen_exchange(s, d, replace(review, contamination_safe=state),
                                     max_distance_km=20)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIsNone(result["eligible_quantity"])

    def test_specification(self):
        s, d, review = streams()
        with self.assertRaises(ValueError):
            screen_exchange(s, replace(d, specification="different"), review,
                            max_distance_km=20)

    def test_no_double_allocation(self):
        s, d, review = streams()
        other = replace(d, key="d2", organization="receiver2")
        result = optimize_exchanges([s], [d, other],
                    [review, replace(review, receiver_key="d2")],
                    max_distance_km=20, objective="cost")
        self.assertEqual(result["status"], "MODELLED_EXPERIMENTAL")
        self.assertAlmostEqual(sum(a["quantity"] for a in result["allocations"]), 70)
        self.assertAlmostEqual(result["net_cost_saving_kzt"], 350)
        self.assertFalse(result["publication_authorized"])

    def test_negative_benefit(self):
        s, d, review = streams()
        result = optimize_exchanges([s], [d], [replace(review, replacement_cost_per_unit=1)],
                                    max_distance_km=20, objective="cost")
        self.assertEqual(result["allocations"], [])

    def test_restoration_water_gate(self):
        result = restoration_scenario(domain="soil", baseline=FlowQuantity("a", 10, "ha", source()),
                    current=FlowQuantity("b", 15, "ha", source()),
                    target=FlowQuantity("c", 20, "ha", source()),
                    direction="increase", scope="fixture", unit="ha", indicator="synthetic",
                    water_required=100, water_budget=80, ecological_fit=True, maintenance_funded=True)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("WATER_BUDGET", result["blocked_by"])
        self.assertIsNone(result["causal_effect"])
