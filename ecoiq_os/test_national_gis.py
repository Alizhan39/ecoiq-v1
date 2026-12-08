from dataclasses import replace
from datetime import date
import unittest

from ecoiq_os.research_contract import DataKind, Provenance
from ecoiq_os.national_gis import (
    LAYERS, Location, GeoAsset, DemandPoint, SupplyPoint,
    distance_km, public_geojson, allocate_resource,
)


def source():
    return Provenance("fixture", "1", "synthetic", "a"*64, date(2020, 1, 1),
                      "fixture", "synthetic", "owned")


class NationalGISTests(unittest.TestCase):
    def test_layers_and_coordinates(self):
        self.assertEqual(len(set(LAYERS)), 24)
        with self.assertRaises(ValueError):
            Location(181, 0)
        with self.assertRaises(ValueError):
            Location(0, float("nan"))

    def test_distance(self):
        self.assertEqual(distance_km(Location(0, 0), Location(0, 0)), 0)
        self.assertAlmostEqual(distance_km(Location(0, 0), Location(1, 0)), 111.195, places=3)
        self.assertAlmostEqual(distance_km(Location(179, 0), Location(-179, 0)), 222.390, places=3)

    def test_public_filter(self):
        public = GeoAsset("a", "synthetic", "settlements", Location(0, 1),
                          source(), DataKind.OBSERVED, True)
        private = replace(public, key="b", layer="pipelines")
        simulated = replace(public, key="c", kind=DataKind.SIMULATED)
        hidden = replace(public, key="d", publicly_releasable=False)
        result = public_geojson([public, private, simulated, hidden])
        self.assertEqual(len(result["features"]), 1)
        self.assertEqual(result["features"][0]["geometry"]["coordinates"], [0, 1])

    def test_allocation_and_reserve(self):
        d = DemandPoint("d", Location(0, 0), 90, source())
        s = SupplyPoint("s", Location(0, 0), 100, 30, True, source())
        result = allocate_resource([d], [s], unit="m3", period="fixture", max_distance_km=100)
        self.assertAlmostEqual(result["allocations"][0]["quantity"], 70)
        self.assertAlmostEqual(result["unmet"]["d"], 20)
        self.assertFalse(result["implementation_authorized"])

    def test_unknown_and_permission(self):
        d = DemandPoint("d", Location(0, 0), 10, source())
        s = SupplyPoint("s", Location(0, 0), 100, 30, None, source())
        args = dict(unit="m3", period="fixture", max_distance_km=100)
        self.assertEqual(allocate_resource([d], [s], **args)["status"], "INSUFFICIENT_DATA")
        denied = allocate_resource([d], [replace(s, permitted=False)], **args)
        self.assertEqual(denied["allocations"], [])
        self.assertAlmostEqual(denied["unmet"]["d"], 10)
        self.assertEqual(allocate_resource([d], [replace(s, permitted=True, ecological_reserve=101)],
                                           **args)["status"], "ECOLOGICAL_RESERVE_DEFICIT")

    def test_distance_limit(self):
        d = DemandPoint("d", Location(0, 0), 10, source())
        s = SupplyPoint("s", Location(1, 0), 100, 0, True, source())
        result = allocate_resource([d], [s], unit="m3", period="fixture", max_distance_km=10)
        self.assertEqual(result["allocations"], [])
        self.assertAlmostEqual(result["unmet"]["d"], 10)
