from hashlib import sha256
from html.parser import HTMLParser
import json
from unittest import TestCase

from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.civilization_report import render_html
from ecoiq_os.evidence import NOT_ALLOWED, UNTESTED
from ecoiq_os.kernel import COLLECT_EVIDENCE


class EmbeddedReportParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.payload = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "report-data":
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.payload.append(data)


class CivilizationDemoTests(TestCase):
    def setUp(self):
        self.report = run_demo()

    def test_reproducible_digest(self):
        self.assertEqual(self.report, run_demo())
        content = dict(self.report)
        digest = content.pop("run_sha256")
        self.assertEqual(digest, sha256(json.dumps(content, sort_keys=True, separators=(",", ":"),
                                                  allow_nan=False).encode()).hexdigest())

    def test_existing_kernel_preserves_gates(self):
        self.assertEqual(self.report["decision"]["next_stage"], COLLECT_EVIDENCE)
        self.assertEqual(self.report["decision"]["intervention_permission"], NOT_ALLOWED)
        self.assertEqual(self.report["formula"]["evidence_status"], UNTESTED)
        self.assertFalse(self.report["publication_allowed"])
        self.assertTrue(self.report["formula"]["requires_review"])
        self.assertTrue(self.report["islah"]["requires_human_review"])

    def test_knowledge_is_unreviewed(self):
        self.assertEqual(len(self.report["ethics"]), 8)
        for e in self.report["ethics"]:
            self.assertFalse(e["ready"])
            self.assertIn("SCHOLAR_REVIEW_REQUIRED", e["blocked_by"])
        self.assertTrue(any(e["hadith_review_locator"] for e in self.report["ethics"]))
        self.assertTrue(any(e["quran_locators"] for e in self.report["ethics"]))

    def test_formula_and_mass_balance(self):
        self.assertAlmostEqual(self.report["formula"]["selected"]["slope"], 0.8)
        self.assertAlmostEqual(self.report["formula"]["holdout_rmse"], 0)
        for s in self.report["scenarios"]:
            self.assertAlmostEqual(s["supply"], s["delivery"] + s["residual"])
            self.assertTrue(s["conserves_water"])
            self.assertFalse(s["implementation_allowed"])
            self.assertIsNone(s["cost"])
        self.assertEqual(self.report["bounded_search"]["best_toy_candidate"], "recovery50")
        self.assertIsNone(self.report["bounded_search"]["policy_recommendation"])

    def test_no_unknowns_imputed(self):
        self.assertEqual(len(self.report["mizan"]["dimensions"]), 11)
        for d in self.report["mizan"]["dimensions"]:
            self.assertIsNone(d["current_value"])
        for e in self.report["flow"]["edges"]:
            self.assertIsNone(e["value"])
        self.assertEqual(self.report["flow"]["validation_issues"], [])

    def test_storyboard_values_match_scenarios(self):
        refs = {s["id"]: s for s in self.report["scenarios"]}
        for f in self.report["storyboard"]:
            if f["scenario_id"] is not None:
                s = refs[f["scenario_id"]]
                self.assertEqual((f["year"], f["delivery"], f["unit"]), (s["year"], s["delivery"], s["unit"]))
        self.assertIsNone(self.report["storyboard"][0]["delivery"])
        self.assertFalse(self.report["video_generated"])
        self.assertEqual(self.report["ai_research"]["status"], "not_executed")

    def test_proposed_roles_do_not_claim_demand(self):
        self.assertEqual(len(self.report["proposed_roles"]), 4)
        for role in self.report["proposed_roles"]:
            self.assertFalse(role["demand_verified"])
            self.assertTrue(role["competencies"])

    def test_html_embeds_exact_report_and_escapes_script_token(self):
        self.report["question"] = "</script><script>alert(1)</script>"
        html = render_html(self.report)
        self.assertNotIn("<script>alert(1)</script>", html)
        parser = EmbeddedReportParser()
        parser.feed(html)
        self.assertEqual(json.loads("".join(parser.payload)), self.report)
