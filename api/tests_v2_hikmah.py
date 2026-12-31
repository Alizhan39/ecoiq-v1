"""Session-only opt-in gateway boundary. No network calls in tests."""
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from ecoiq_os.civilization_demo import CASE_ID, run_demo


@override_settings(AI_FREE_ONLY=True, AI_ALLOW_PAID_MODELS=False)
class HikmahLabAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = get_user_model().objects.create_user("hikmah-staff", is_staff=True)
        self.member = get_user_model().objects.create_user("hikmah-member")
        self.url = reverse("api_v2:hikmah_lab")

    def post(self, **data):
        return self.client.post(self.url, data, content_type="application/json")

    @patch("api.v2_hikmah.service.chat")
    def test_access_and_preview_no_model(self, chat):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.force_login(self.member)
        self.assertEqual(self.post(case_id=CASE_ID, execute=True).status_code, 403)
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertFalse(response.json()["model_execution_requested"])
        chat.assert_not_called()

    @patch("api.v2_hikmah.service.chat")
    def test_explicit_opt_in_and_no_routing_override(self, chat):
        self.client.force_login(self.staff)
        for data in ({"case_id": CASE_ID}, {"case_id": CASE_ID, "execute": False},
                     {"case_id": CASE_ID, "execute": True, "provider": "nvidia"}):
            self.assertEqual(self.post(**data).status_code, 400)
            cache.clear()
        chat.assert_not_called()

    @override_settings(AI_FREE_ONLY=False)
    @patch("api.v2_hikmah.service.chat")
    def test_paid_policy_blocked(self, chat):
        self.client.force_login(self.staff)
        self.assertEqual(self.post(case_id=CASE_ID, execute=True).status_code, 503)
        chat.assert_not_called()

    @patch("api.v2_hikmah.service.chat")
    def test_gateway_draft_and_invalid_output(self, chat):
        self.client.force_login(self.staff)
        principle = run_demo()["ethics"][0]["id"]
        answer = {"hypotheses": [{
            "question": "Does delivery scale with supply?", "candidate_family": "proportional",
            "principle_ids": [principle], "measurements": ["meter readings"],
            "experiment": "Compare later holdout observations.",
            "falsifier": "Holdout error exceeds baseline.",
        }]}
        chat.return_value = {"success": True, "answer": json.dumps(answer), "request_id": "mock"}
        response = self.post(case_id=CASE_ID, execute=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["publication_allowed"])
        self.assertEqual(response.json()["hypotheses"][0]["validation_status"], "UNTESTED")
        self.assertEqual(chat.call_args.kwargs["context"], {"module": "civilization_hikmah"})
        chat.return_value = {"success": True, "answer": "invalid raw model text"}
        cache.clear()
        rejected = self.post(case_id=CASE_ID, execute=True)
        self.assertEqual(rejected.status_code, 502)
        self.assertNotContains(rejected, "invalid raw model text", status_code=502)

    @patch("api.v2_hikmah.service.chat")
    def test_csrf_required(self, chat):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.post(self.url, {"case_id": CASE_ID, "execute": True},
                               content_type="application/json")
        self.assertEqual(response.status_code, 403)
        chat.assert_not_called()
