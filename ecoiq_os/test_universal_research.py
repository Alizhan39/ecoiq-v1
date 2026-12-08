import json
from datetime import date, timedelta
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from ecoiq_os.research_contract import Study, Provenance
from ecoiq_os.universal_research import series_manifest, mean_plan, run_historical_mean, module_inventory

CODE = "SP.POP.TOTL"


def fixture(second=120):
    return json.dumps([{"page":1,"pages":1,"total":2}, [
        {"indicator":{"id":CODE},"countryiso3code":"KAZ","date":"2023","value":100},
        {"indicator":{"id":CODE},"countryiso3code":"KAZ","date":"2024","value":second},
    ]]).encode()


class UniversalResearchTests(TestCase):
    def setUp(self):
        self.raw = fixture()
        self.years = (2023, 2024)
        self.dataset = series_manifest(CODE, self.raw, years=self.years)
        source = Provenance("wdi", self.dataset["source_version"], self.dataset["source_url"],
                            self.dataset["raw_sha256"], date.today(), "KAZ", "fixture", "licensed")
        self.study = Study(SimpleNamespace(case_id="fixture"), "study", "1", "a"*64,
                           "KAZ", "2023:2024", "descriptive mean", ("equal weights",),
                           ("synthetic test",), (source,))
        self.review = {"reviewer":"fixture reviewer","receipt_id":"test-only",
                       "dataset_sha256":self.dataset["dataset_sha256"],"code_sha256":"a"*64,
                       "method":"equal_weight_historical_mean","rights":"licensed",
                       "outcome":"approved_for_research","reviewed_on":date.today().isoformat(),
                       "expires_on":(date.today()+timedelta(days=1)).isoformat()}
        self.args = dict(years=self.years, study=self.study, review=self.review,
                         authenticate_review=lambda review: True)

    def test_dataset(self):
        self.assertEqual(self.dataset, series_manifest(CODE,self.raw,years=self.years))
        self.assertNotEqual(self.dataset["dataset_sha256"],
                            series_manifest(CODE,fixture(121),years=self.years)["dataset_sha256"])
        with self.assertRaises(ValueError):
            series_manifest(CODE,fixture(None),years=self.years)

    @patch.object(Study,"validate")
    def test_review(self, validate):
        with self.assertRaises(ValueError):
            mean_plan(CODE,self.raw,**(self.args | {"authenticate_review":lambda r: False}))
        with self.assertRaises(ValueError):
            mean_plan(CODE,fixture(121),**self.args)
        plan=mean_plan(CODE,self.raw,**self.args)
        self.assertEqual(plan["inputs"]["inputs"]["values"],[100,120])
        self.assertEqual(plan,mean_plan(CODE,self.raw,**self.args))

    @patch.object(Study,"validate")
    @patch("ecoiq_os.universal_research.version",return_value="fixture")
    @patch("ecoiq_os.universal_research.run_study")
    def test_reference(self, run, version, validate):
        run.return_value={"result":{"result":110}}
        result=run_historical_mean(CODE,self.raw,**self.args)
        self.assertTrue(result["reference_parity"])
        self.assertIsNone(result["uncertainty_interval"])
        run.return_value={"result":{"result":111}}
        with self.assertRaises(ValueError):
            run_historical_mean(CODE,self.raw,**self.args)

    def test_inventory(self):
        inventory=module_inventory()
        self.assertEqual(len(inventory),10)
        self.assertEqual(sum(x["adapter_available"] for x in inventory.values()),1)
