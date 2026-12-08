import json
from unittest import TestCase
from ecoiq_os.twin_calibration import calibrate_population, coverage

YEARS = tuple(range(2000,2010))


def fixture(values):
    return json.dumps([{"page":1,"pages":1,"total":10},[
        {"indicator":{"id":"SP.POP.TOTL"},"countryiso3code":"KAZ","date":str(y),"value":v}
        for y,v in zip(YEARS,values)]]).encode()


class CalibrationTests(TestCase):
    def test_exact_growth(self):
        result=calibrate_population(fixture([100*1.01**i for i in range(10)]),
                                    years=YEARS,training_end=2005)
        self.assertAlmostEqual(result["annual_growth_fraction"],.01)
        self.assertAlmostEqual(result["model_errors"]["rmse_people"],0)
        self.assertTrue(result["beats_persistence_rmse"])
        self.assertFalse(result["national_twin_calibrated"])

    def test_holdout_separation(self):
        values=[100+i for i in range(10)]
        a=calibrate_population(fixture(values),years=YEARS,training_end=2005)
        b=calibrate_population(fixture(values[:6]+[200]*4),years=YEARS,training_end=2005)
        self.assertEqual(a["annual_growth_fraction"],b["annual_growth_fraction"])
        self.assertNotEqual(a["report_sha256"],b["report_sha256"])

    def test_missing(self):
        with self.assertRaises(ValueError):
            calibrate_population(fixture([100]*9+[None]),years=YEARS,training_end=2005)

    def test_coverage(self):
        self.assertEqual(len(coverage()["basins"]),8)
        self.assertFalse(coverage()["water_calibrated"])
