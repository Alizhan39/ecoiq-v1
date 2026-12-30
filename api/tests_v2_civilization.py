"""The demo API must preserve the research contract and permission boundary."""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.evidence import NOT_ALLOWED


class CivilizationDemoAPITests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.staff = users.create_user("civilization-reviewer", is_staff=True)
        self.other = users.create_user("civilization-member")
        self.url = reverse("api_v2:civilization_demo")

    @patch("api.v2_civilization.run_demo")
    def test_access_denied_before_calculation(self, calculate):
        for user in (None, self.other):
            if user:
                self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 403)
            self.assertIn("no-store", response["Cache-Control"])
        calculate.assert_not_called()

    def test_inactive_staff_denied(self):
        self.staff.is_active = False
        self.staff.save(update_fields=["is_active"])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_staff_receives_exact_reproducible_contract(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("Cookie", response["Vary"])
        self.assertEqual(response.json(), run_demo())
        self.assertEqual(response.json(), self.client.get(self.url).json())

    def test_research_gates_and_nulls_survive_transport(self):
        self.client.force_login(self.staff)
        report = self.client.get(self.url, {"publication_allowed": "true"}).json()
        self.assertFalse(report["publication_allowed"])
        self.assertFalse(report["video_generated"])
        self.assertEqual(report["decision"]["intervention_permission"], NOT_ALLOWED)
        self.assertEqual(report["ai_research"]["status"], "not_executed")
        self.assertTrue(all(d["current_value"] is None for d in report["mizan"]["dimensions"]))
        self.assertTrue(all(not item["ready"] for item in report["ethics"]))

    @patch("api.v2_civilization.run_demo")
    def test_mutating_methods_rejected(self, calculate):
        self.client.force_login(self.staff)
        for method in ("post", "put", "patch", "delete"):
            response = getattr(self.client, method)(self.url)
            self.assertEqual(response.status_code, 405)
            self.assertIn("no-store", response["Cache-Control"])
        calculate.assert_not_called()
