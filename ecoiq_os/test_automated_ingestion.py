import json
import tempfile
import unittest
from pathlib import Path
from ecoiq_os.automated_ingestion import parse, ingest, endpoint

CODE = "SP.POP.TOTL"


def fixture(value=100):
    return json.dumps([{"page":1,"pages":1,"total":1,"lastupdated":"2025-01-01"},
        [{"indicator":{"id":CODE},"countryiso3code":"KAZ","date":"2024","value":value}]]).encode()


class IngestionTests(unittest.TestCase):
    def test_missing(self):
        self.assertIsNone(parse(CODE,fixture(None))["observations"][0]["value"])

    def test_invalid(self):
        for value in (-1,True,float("nan")):
            with self.assertRaises(ValueError):
                parse(CODE,fixture(value))
        with self.assertRaises(ValueError):
            endpoint("https://example.org")

    def test_wrong_country(self):
        with self.assertRaises(ValueError):
            parse(CODE,fixture().replace(b"KAZ",b"GBR"))

    def test_versions(self):
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            a=ingest(root,CODE,fixture())
            b=ingest(root,CODE,fixture())
            c=ingest(root,CODE,fixture(200))
            self.assertEqual(a["sha256"],b["sha256"])
            self.assertNotEqual(a["sha256"],c["sha256"])
            self.assertEqual(len(list(root.rglob("raw.json"))),2)
            self.assertFalse(json.loads(next(root.rglob("observations.json")).read_text())["publication_authorized"])
