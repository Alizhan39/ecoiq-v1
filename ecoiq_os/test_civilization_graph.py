"""No source locator, graph link or synthetic result becomes approval."""
from unittest import TestCase

from ecoiq_os.civilization_graph import build_graph


class CivilizationGraphTests(TestCase):
    def setUp(self):
        self.report = {
            "case_id": "test", "run_sha256": "digest", "question": "Study water",
            "dataset": {"kind": "synthetic"},
            "ethics": [
                {"id": "a", "concept": "mizan", "question": "Review balance",
                 "quran_locators": ["55:7-9"], "hadith_review_locator": "https://example.test/hadith",
                 "blocked_by": ["SCHOLAR_REVIEW_REQUIRED"]},
                {"id": "b", "concept": "amanah", "question": "Review obligations",
                 "quran_locators": ["55:7-9"], "hadith_review_locator": None,
                 "blocked_by": ["SCHOLAR_REVIEW_REQUIRED"]},
            ],
            "formula": {"expression": "y = 0.8*x", "evidence_status": "UNTESTED"},
            "scenarios": [{"id": "base", "title": "Baseline", "year": 2050,
                           "delivery": 120, "unit": "m3"}],
            "proposed_roles": [
                {"title": "Engineer", "research_gap": "Measure flows", "competencies": ["Hydrology"]},
                {"title": "Analyst", "research_gap": "Review data", "competencies": ["Hydrology"]},
            ],
            "storyboard": [{"id": "base", "caption": "Synthetic", "scenario_id": "base",
                            "year": 2050, "kind": "synthetic_scenario"}],
        }

    def test_reproducible_unique_connected_ids(self):
        graph = build_graph(self.report)
        self.assertEqual(graph, build_graph(self.report))
        ids = {node["id"] for node in graph["nodes"]}
        self.assertEqual(len(ids), len(graph["nodes"]))
        for edge in graph["edges"]:
            self.assertIn(edge["source"], ids)
            self.assertIn(edge["target"], ids)
            self.assertFalse(edge["approval"])
        self.assertEqual(sum(n["kind"] == "competency" for n in graph["nodes"]), 1)
        self.assertEqual(sum(n["kind"] == "source_locator" for n in graph["nodes"]), 2)

    def test_missing_records_are_not_evidence(self):
        graph = build_graph(self.report)
        for n in graph["nodes"]:
            if n["kind"] == "source_locator":
                self.assertEqual(n["data"]["source_status"], "NO_REVIEWED_RECORD_AVAILABLE")
        self.assertFalse(graph["interpretation_approved"])

    def test_editorial_record_does_not_approve_question_or_formula(self):
        record = {"id": 1, "work": "Synthetic fixture", "source_digest": "abc",
                  "review_status": "editorially_reviewed", "interpretation_approved": False}
        graph = build_graph(self.report, {("quran", "55:7-9"): {"records": [record], "truncated": True}})
        self.assertNotEqual(graph["graph_sha256"], build_graph(self.report)["graph_sha256"])
        self.assertFalse(graph["publication_allowed"])
        self.assertFalse(graph["implementation_allowed"])
        self.assertFalse(graph["interpretation_approved"])
        self.assertFalse(graph["ai_executed"])
        self.assertTrue(any(n["kind"] == "editorially_reviewed_record" for n in graph["nodes"]))
        self.assertTrue(any(n["kind"] == "source_locator" and n["data"]["truncated"] for n in graph["nodes"]))
        self.assertTrue(all(n["data"]["review_status"] == "PENDING" for n in graph["nodes"]
                            if n["kind"] == "ethical_question"))

    def test_dangling_scenario_rejected(self):
        self.report["storyboard"][0]["scenario_id"] = "missing"
        with self.assertRaises(ValueError):
            build_graph(self.report)
