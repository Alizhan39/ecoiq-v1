"""The web preview must not widen the API's staff-only research boundary."""
from base64 import b64encode
from hashlib import sha256
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.test_civilization_demo import EmbeddedReportParser
from ecoiq_os.test_civilization_graph_report import embedded


class CivilizationStudioTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.staff = users.create_user("studio-staff", is_staff=True)
        self.member = users.create_user("studio-member")
        self.inactive = users.create_user("studio-inactive", is_staff=True, is_active=False)
        self.url = reverse("civilization_studio")

    @patch("api.v2_civilization.run_demo")
    def test_unauthorised_never_compute_or_expose_report(self, run):
        for user in (None, self.member, self.inactive):
            if user is not None:
                self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 403)
            self.assertIn("no-store", response["Cache-Control"])
            self.assertIn("noindex", response["X-Robots-Tag"])
            self.assertNotContains(response, 'id="report-data"', status_code=403)
        run.assert_not_called()

    def test_staff_report_matches_api_payload(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response["Content-Type"])
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("Cookie", response["Vary"])
        self.assertIn("noindex", response["X-Robots-Tag"])
        parser = EmbeddedReportParser()
        parser.feed(response.content.decode())
        report = json.loads("".join(parser.payload))
        self.assertEqual(report, run_demo())
        self.assertEqual(report, self.client.get(reverse("api_v2:civilization_demo")).json())
        self.assertFalse(report["publication_allowed"])
        self.assertFalse(report["video_generated"])
        graph = embedded(response.content.decode(), 'graph-data')
        self.assertEqual(graph, self.client.get(reverse('api_v2:civilization_graph')).json())
        self.assertFalse(graph['interpretation_approved'])

    def test_script_is_hash_allowed_without_network_access(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        script = response.content.decode().rsplit("<script>", 1)[1].split("</script>", 1)[0]
        digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
        policy = response["Content-Security-Policy"]
        self.assertIn("script-src 'sha256-" + digest + "'", policy)
        self.assertIn("default-src 'none'", policy)
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertNotIn("script-src 'unsafe-inline'", policy)
        self.assertNotIn("connect-src", policy)

    @patch("api.v2_civilization.run_demo")
    def test_mutating_methods_rejected_without_computation(self, run):
        self.client.force_login(self.staff)
        for method in ("post", "put", "patch", "delete"):
            response = getattr(self.client, method)(self.url)
            self.assertEqual(response.status_code, 405)
            self.assertIn("no-store", response["Cache-Control"])
        run.assert_not_called()
