"""Pure benchmark accounting; no model calls."""
import json
from unittest import TestCase

from ecoiq_os.hikmah_benchmark import evaluate_trial, failed_trial, plan, summarize


class HikmahBenchmarkTests(TestCase):
    def setUp(self):
        self.report = {"case_id": "test", "run_sha256": "digest", "question": "Study water",
                       "ethics": [{"id": "draft", "concept": "mizan", "question": "Study balance"}]}
        self.valid = json.dumps({"hypotheses": [{
            "question": "Does delivery scale?", "candidate_family": "proportional",
            "principle_ids": ["draft"], "measurements": ["Meter readings"],
            "experiment": "Holdout evaluation", "falsifier": "Error exceeds baseline",
        }]})

    def response(self, served="a", fallback=False, answer=None):
        return {"success": True, "answer": self.valid if answer is None else answer,
                "routing": {"model": {"key": served}, "pinned_model": {"key": "a"},
                            "fallback_used": fallback, "resolved_model_name": "fixture"}}

    def test_dry_plan_has_no_result_or_rate(self):
        result = plan(self.report, ["a"], 2)
        self.assertFalse(result["live_execution_requested"])
        self.assertFalse(result["registry_checked"])
        self.assertEqual(result["planned_gateway_requests"], 2)
        self.assertIsNone(summarize(["a"], result["results"])[0]["exact_route_schema_rate"])

    def test_limits(self):
        for keys, trials in ((["a", "a"], 1), (["a", "b", "c", "d"], 1), (["a"], 4)):
            with self.subTest(keys=keys, trials=trials), self.assertRaises(ValueError):
                plan(self.report, keys, trials)

    def test_fallback_excluded_and_failures_counted(self):
        valid = evaluate_trial(self.report, "a", self.response(), 15)
        rejected = evaluate_trial(self.report, "a", self.response(answer="invalid secret"), 20)
        fallback = evaluate_trial(self.report, "a", self.response(served="b", fallback=True), 25)
        failed = failed_trial("a", "MODEL_UNAVAILABLE", 30)
        summary = summarize(["a"], [valid, rejected, fallback, failed])[0]
        self.assertEqual(summary["gateway_requests"], 4)
        self.assertEqual(summary["exact_route_responses"], 2)
        self.assertEqual(summary["exact_route_schema_rate"], 0.5)
        self.assertEqual(summary["gateway_errors"], 1)
        self.assertEqual(summary["unattributed_responses"], 1)
        self.assertNotIn("invalid secret", json.dumps(rejected))
        self.assertEqual(valid["hypotheses"][0]["validation_status"], "UNTESTED")

    def test_missing_routing_not_attributed(self):
        row = evaluate_trial(self.report, "a", {"success": True, "answer": self.valid}, 12)
        self.assertFalse(row["exact_route"])
        self.assertIsNone(summarize(["a"], [row])[0]["exact_route_schema_rate"])
