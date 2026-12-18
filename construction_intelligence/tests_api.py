"""Integration tests intended for the full Django repository CI."""
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from construction_intelligence.models import ControlSnapshot, ControlReviewEvent
from construction_intelligence.test_control import fixture
from gold_intelligence.models import GoldProject, ProjectMembership


@override_settings(ALLOWED_HOSTS=["testserver"], CONSTRUCTION_CONTROL_ENABLED=True)
class ConstructionControlAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.project = GoldProject.objects.create(name="Construction test", slug="construction-test",
                                                 commodity="infrastructure", is_demo=True)
        cls.other = GoldProject.objects.create(name="Other project", slug="construction-other",
                                               commodity="infrastructure", is_demo=True)
        cls.users = {}
        for role in ProjectMembership.Role.values:
            u = get_user_model().objects.create_user(username=f"construction-{role}")
            ProjectMembership.objects.create(project=cls.project, user=u, role=role)
            cls.users[role] = u
        cls.stranger = get_user_model().objects.create_user(username="construction-stranger")

    def setUp(self):
        cache.clear()
        self.url = reverse("api_v2:construction_snapshots", kwargs={"project_slug": self.project.slug})

    def upload(self, role="analyst", data=None, extra=None):
        self.client.force_login(self.users[role])
        file = SimpleUploadedFile("control.csv", data if data is not None else fixture({}), content_type="text/csv")
        return self.client.post(self.url, {"file":file, **(extra or {})})

    def snapshot_url(self, name, row=None, project=None):
        row = row or ControlSnapshot.objects.get()
        project = project or self.project
        return reverse("api_v2:" + name, kwargs={"project_slug":project.slug, "snapshot_id":row.pk})

    def review(self, role, outcome="attested", reason="Internal calculation reviewed"):
        self.client.force_login(self.users[role])
        return self.client.post(self.snapshot_url("construction_snapshot_review"),
                                json.dumps({"outcome":outcome,"reason":reason}), content_type="application/json")

    def test_upload_history_idempotent_and_calculated(self):
        r = self.upload()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["snapshot"]["report"]["metrics"]["ev_reported"], "600.000000")
        self.assertEqual(self.upload().status_code, 200)
        self.assertEqual(ControlSnapshot.objects.count(), 1)
        self.client.force_login(self.users["viewer"])
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Cache-Control"], "private, no-store, max-age=0")
        self.assertEqual(len(r.json()["results"]), 1)
        self.assertNotIn("snapshot", r.json()["results"][0])

    def test_invalid_upload_writes_nothing(self):
        self.assertEqual(self.upload(data=b"invalid").status_code, 400)
        self.assertEqual(self.upload(extra={"verified":"true"}).status_code, 400)
        self.assertEqual(ControlSnapshot.objects.count(), 0)

    def test_permissions_and_cross_project_scope(self):
        self.assertIn(self.client.get(self.url).status_code, (401,403))
        self.assertEqual(self.upload("viewer").status_code, 404)
        self.assertEqual(self.upload().status_code, 201)
        row = ControlSnapshot.objects.get()
        self.client.force_login(self.stranger)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_login(self.users["viewer"])
        self.assertEqual(self.client.get(self.snapshot_url("construction_snapshot_detail", row, self.other)).status_code,404)
        self.assertEqual(self.client.get(self.snapshot_url("construction_snapshot_detail", row)).status_code,200)
        ProjectMembership.objects.filter(project=self.project,user=self.users["viewer"]).update(is_active=False)
        self.assertEqual(self.client.get(self.url).status_code,404)

    def test_revocation_before_write(self):
        with patch("construction_intelligence.views.access.can",return_value=False):
            self.assertEqual(self.upload().status_code,404)
        self.assertEqual(ControlSnapshot.objects.count(),0)

    def test_review_is_separate_and_does_not_authorize_execution(self):
        self.assertEqual(self.upload("manager").status_code,201)
        self.assertEqual(self.review("manager").status_code,403)
        self.assertEqual(self.review("analyst").status_code,404)
        r = self.review("reviewer")
        self.assertEqual(r.status_code,201,r.content)
        self.assertEqual(r.json()["snapshot"]["review_state"],"INTERNAL_ATTESTED_NOT_INDEPENDENT")
        self.assertFalse(r.json()["snapshot"]["execution_authorized"])
        self.assertFalse(r.json()["snapshot"]["independently_verified"])
        self.assertEqual(self.review("reviewer","revoked").status_code,201)
        self.assertEqual(ControlReviewEvent.objects.count(),2)
        r = self.client.get(self.snapshot_url("construction_snapshot_detail"))
        self.assertEqual(r.json()["snapshot"]["review_state"],"REVOKED")

    def test_integrity_failure_and_no_patch_delete(self):
        self.assertEqual(self.upload().status_code,201)
        row = ControlSnapshot.objects.get()
        url = self.snapshot_url("construction_snapshot_detail",row)
        self.assertEqual(self.client.delete(url).status_code,405)
        self.assertEqual(self.client.patch(url, data="{}",content_type="application/json").status_code,405)
        ControlSnapshot.objects.filter(pk=row.pk).update(report={"fake":True})
        r = self.client.get(url)
        self.assertEqual(r.json()["snapshot"]["review_state"],"BLOCKED_INTEGRITY")
        self.assertNotIn("report", r.json()["snapshot"])
        self.assertEqual(self.review("reviewer").status_code,409)

    def test_session_csrf(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.users["analyst"])
        r = c.post(self.url,{"file":SimpleUploadedFile("control.csv",fixture({}),content_type="text/csv")})
        self.assertEqual(r.status_code,403)
        self.assertEqual(ControlSnapshot.objects.count(),0)

    @override_settings(CONSTRUCTION_CONTROL_ENABLED=False)
    def test_disabled_by_default(self):
        self.client.force_login(self.users["analyst"])
        self.assertEqual(self.client.get(self.url).status_code,404)
