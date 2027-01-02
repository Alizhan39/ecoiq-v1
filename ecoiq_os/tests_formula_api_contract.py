"""Contract tests for internal scientific formula discovery."""
from dataclasses import replace
import json
import unittest

from ecoiq_os.formula_api_contract import definition_digest, scientific_catalogue
from ecoiq_os.formula_registry import PROVISIONAL_KPI_FORMULAS
from ecoiq_os.foundation_catalog import CATEGORIES


class ScientificCatalogueTests(unittest.TestCase):
    def test_catalogue_is_complete_and_unique(self):
        result = scientific_catalogue()
        ids = [item["formula_id"] for item in result["formulas"]]
        self.assertEqual(ids, [spec.key for spec in PROVISIONAL_KPI_FORMULAS])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(result["formula_count"], len(ids))

    def test_domains_partition_catalogue(self):
        expected = {item["formula_id"] for item in scientific_catalogue()["formulas"]}
        seen = set()
        for domain in CATEGORIES:
            results = scientific_catalogue(domain=domain)["formulas"]
            self.assertTrue(results)
            for item in results:
                self.assertEqual(item["scientific_domain"], domain)
                self.assertNotIn(item["formula_id"], seen)
                seen.add(item["formula_id"])
        self.assertEqual(seen, expected)

    def test_invalid_domain_fails_closed(self):
        for invalid in ("unknown", "", "Financial"):
            with self.subTest(domain=invalid), self.assertRaises(ValueError):
                scientific_catalogue(domain=invalid)

    def test_candidate_metadata_never_grants_publication_or_execution(self):
        for item in scientific_catalogue()["formulas"]:
            self.assertFalse(item["publication_eligible"])
            self.assertFalse(item["external_execution_enabled"])
            self.assertFalse(item["replay_available"])
            self.assertIn("PROVISIONAL", item["definition"]["validation_status"])
            self.assertNotIn("principle_lenses", item["definition"])

    def test_fingerprint_stable_and_sensitive_to_changes(self):
        first = PROVISIONAL_KPI_FORMULAS[0]
        digest = definition_digest(first, "financial")
        self.assertRegex(digest, r"^sha256:[0-9a-f]{64}$")
        self.assertEqual(digest, definition_digest(first, "financial"))
        changed = replace(first, interpretation_limit=first.interpretation_limit + " Revised.")
        self.assertNotEqual(digest, definition_digest(changed, "financial"))
        self.assertNotEqual(digest, definition_digest(first, "resource"))

    def test_result_can_be_serialized_and_does_not_mutate_registry(self):
        baseline = scientific_catalogue()
        altered = scientific_catalogue()
        altered["formulas"][0]["definition"]["title"] = "Changed"
        self.assertEqual(scientific_catalogue(), baseline)
        self.assertEqual(json.dumps(baseline, sort_keys=True),
                         json.dumps(scientific_catalogue(), sort_keys=True))
