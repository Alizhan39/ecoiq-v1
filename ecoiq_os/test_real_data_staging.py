import unittest
from ecoiq_os.real_data_staging import load_staged_observations


class StagingTests(unittest.TestCase):
    def test_snapshot(self):
        data = load_staged_observations()
        self.assertEqual(len(data["observations"]), 27)
        self.assertFalse(data["publication_authorized"])
        self.assertFalse(data["production_imported"])

    def test_population_rounding(self):
        rows = {r["indicator"]: r["value"] for r in load_staged_observations()["observations"]
                if r["scope"] == "Kazakhstan" and r["period"] == "2026-10-01"}
        self.assertAlmostEqual(rows["population_urban"] + rows["population_rural"],
                               rows["population_total"], places=1)
