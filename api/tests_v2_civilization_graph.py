"""Graph uses current editorial rights and review gates, not invented claims."""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from islamic_knowledge.imports import import_export
from islamic_knowledge.models import KnowledgePassage
from islamic_knowledge.test_integration import export


class CivilizationGraphAPITests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("graph-staff", is_staff=True)
        self.member = get_user_model().objects.create_user("graph-member")
        self.url = reverse("api_v2:civilization_graph")

    @patch("api.v2_civilization_graph._lookup")
    def test_nonstaff_denied_before_lookup(self, lookup):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        lookup.assert_not_called()

    def test_report_graph_and_no_publication(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        data = response.json()
        self.assertFalse(data["publication_allowed"])
        self.assertFalse(data["interpretation_approved"])
        self.assertFalse(data["ai_executed"])
        self.assertTrue(any(n["kind"] == "candidate_formula" for n in data["nodes"]))
        self.assertTrue(any(n["kind"] == "competency" for n in data["nodes"]))
        self.assertEqual(response.json(), self.client.get(self.url).json())

    def test_review_revocation_and_tampering(self):
        self.client.force_login(self.staff)
        import_export("azan_kz", export(surah=55, ayah_start=7, kind="translation"))
        row = KnowledgePassage.objects.get()

        def records():
            return [n for n in self.client.get(self.url).json()["nodes"]
                    if n["kind"] == "editorially_reviewed_record"]

        self.assertEqual(records(), [])
        KnowledgePassage.objects.filter(pk=row.pk).update(
            reviewed_digest=row.digest, reviewed_by=self.staff, reviewed_at=timezone.now())
        self.assertEqual(len(records()), 1)
        self.assertNotIn("passage", records()[0]["data"])
        self.assertFalse(records()[0]["data"]["interpretation_approved"])
        KnowledgePassage.objects.filter(pk=row.pk).update(passage="Changed without review")
        self.assertEqual(records(), [])
        KnowledgePassage.objects.filter(pk=row.pk).update(passage=row.passage, revoked=True)
        self.assertEqual(records(), [])
