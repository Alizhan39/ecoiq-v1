from dataclasses import replace
from datetime import date
import unittest

from ecoiq_os.environmental_biodiversity import (
    DOMAIN_METRICS, EnvironmentalRecord, SpeciesSurvey, compare_surveys, habitat_connectivity,
)
from ecoiq_os.research_contract import DataKind, Provenance


def source():
    return Provenance("fixture", "1", "synthetic", "a"*64, date(2020,1,1),
                      "fixture", "synthetic", "owned")


class EnvironmentTests(unittest.TestCase):
    def test_domains(self):
        self.assertEqual(len(DOMAIN_METRICS), 30)

    def test_unknown(self):
        row = EnvironmentalRecord("water", None, "m3", DataKind.UNAVAILABLE, "site", "2020", None)
        with self.assertRaises(ValueError):
            replace(row, value=0)

    def test_known(self):
        row = EnvironmentalRecord("water", 3, "m3", DataKind.OBSERVED, "site", "2020", source())
        for kw in ({"unit":"t"}, {"provenance":None}, {"value":float("nan")}):
            with self.assertRaises(ValueError):
                replace(row, **kw)

    def test_effort(self):
        a = SpeciesSurvey("fixture","synthetic","mammal","site","2020","transect","km",10,20,source())
        b = replace(a, period="2021", effort=20, detections=40)
        self.assertEqual(compare_surveys(a,b)["relative_change"],0)
        self.assertIsNone(compare_surveys(a,b)["population_estimate"])
        self.assertIsNone(compare_surveys(a,replace(b,detections=None))["relative_change"])
        with self.assertRaises(ValueError):
            compare_surveys(a,replace(b,protocol="other"))

    def test_connectivity(self):
        r=habitat_connectivity(["a","b","c"],[("a","b")])
        self.assertEqual(r["components"],[["a","b"],["c"]])
        self.assertAlmostEqual(r["largest_component_fraction"],2/3)
        self.assertIsNone(r["movement_probability"])
        with self.assertRaises(ValueError):
            habitat_connectivity(["a"],[("a","b")])
