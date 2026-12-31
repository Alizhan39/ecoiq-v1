"""Pure, dependency-free research contract tests."""
import json
from unittest import TestCase

from ecoiq_os.hikmah_lab import build_prompt, draft_result, preview, validate_answer


class HikmahLabTests(TestCase):
    def setUp(self):
        self.report = {
            "case_id": "synthetic-water-v1", "run_sha256": "digest",
            "question": "How to study water?", "ethics": [
                {"id": "mizan-draft", "concept": "mizan", "question": "Study balance."}],
            "private": "Do not export this.",
        }
        self.row = {"question": "Does delivery scale with supply?",
                    "candidate_family": "proportional", "principle_ids": ["mizan-draft"],
                    "measurements": ["metered supply", "metered delivery"],
                    "experiment": "Fit on earlier data; test on later data.",
                    "falsifier": "Reject if holdout error exceeds baseline."}

    def answer(self, **updates):
        return json.dumps({"hypotheses": [{**self.row, **updates}]})

    def test_preview_never_executes(self):
        result = preview(self.report)
        self.assertFalse(result["model_execution_requested"])
        self.assertEqual(result["hypotheses"], [])
        self.assertNotIn(self.report["private"], build_prompt(self.report))

    def test_valid_draft_never_approves(self):
        result = draft_result(self.report, {"success": True, "answer": self.answer()})
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["implementation_allowed"])
        self.assertTrue(result["requires_human_review"])
        self.assertEqual(result["hypotheses"][0]["validation_status"], "UNTESTED")
        self.assertEqual(result["hypotheses"][0]["religious_review_status"], "PENDING")

    def test_unbound_principle_rejected(self):
        with self.assertRaises(ValueError):
            validate_answer(self.answer(principle_ids=["invented"]), self.report)

    def test_expression_or_approval_rejected(self):
        for update in ({"candidate_family": "eval(x)"}, {"publication_allowed": True},
                       {"formula": "x*x"}, {"measurements": []}, {"falsifier": ""}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                validate_answer(self.answer(**update), self.report)

    def test_malformed_and_duplicate_json_rejected(self):
        for raw in ("not json", '{"hypotheses":[],"hypotheses":[]}', " " * 12001):
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                validate_answer(raw, self.report)

    def test_no_gateway_success_no_draft(self):
        with self.assertRaises(ValueError):
            draft_result(self.report, {"success": False, "answer": self.answer()})
