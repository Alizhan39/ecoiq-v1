"""The research endpoint must never become an unauthorised publication gate."""
import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone

from islamic_knowledge.imports import import_export
from islamic_knowledge.models import KnowledgePassage
from islamic_knowledge.test_integration import export


class LivingMizanAPITests(TestCase):
    url = '/api/v2/living-mizan/'

    def setUp(self):
        self.staff = get_user_model().objects.create_user('living-mizan-reviewer', is_staff=True)
        self.other = get_user_model().objects.create_user('living-mizan-other')

    def post(self, **data):
        return self.client.post(self.url, json.dumps(data), content_type='application/json')

    def test_access_and_input_validation(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.post(domain_code='04', demo=True).status_code, 403)
        self.client.force_login(self.staff)
        catalog = self.client.get(self.url)
        self.assertEqual(catalog.status_code, 200)
        self.assertIn('no-store', catalog['Cache-Control'])
        self.assertEqual(len(catalog.json()['formula_candidates']), 20)
        self.assertEqual(self.post(domain_code='00').status_code, 400)
        self.assertEqual(self.post(domain_code='04', publication_permitted=True).status_code, 400)

    def test_video_plan_is_research_only_and_never_executes_provider(self):
        self.client.force_login(self.staff)
        response = self.post(domain_code='04', demo=True, video_formula='living_wage_coverage')
        self.assertEqual(response.status_code, 200)
        plan = response.json()['video_plan']
        self.assertFalse(plan['provider_called'])
        self.assertFalse(plan['video_generated'])
        self.assertFalse(plan['publication_permitted'])
        self.assertEqual(plan['remotion_props']['baseline'], '60.0')
        self.assertEqual(plan['remotion_props']['alternative'], '90.0')
        self.assertEqual(self.post(domain_code='04', demo=True, video_formula='water_intensity').status_code, 400)

    def test_csrf_required_even_for_staff(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        response = client.post(self.url, json.dumps({'domain_code': '04', 'demo': True}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 403)

    def test_unpublished_and_changed_sources_withheld(self):
        self.client.force_login(self.staff)
        import_export('azan_kz', export(surah=16, ayah_start=90, kind='translation'))
        row = KnowledgePassage.objects.get()
        def verse():
            body = self.post(domain_code='04', demo=True).json()
            self.assertFalse(body['publication_permitted'])
            self.assertFalse(body['implementation_permitted'])
            return next(lead for lead in body['quran_reference_leads'] if lead['locator'] == '16:90')
        self.assertEqual(verse()['passages'], [])
        KnowledgePassage.objects.filter(pk=row.pk).update(
            reviewed_digest=row.digest, reviewed_by=self.staff, reviewed_at=timezone.now())
        self.assertEqual(len(verse()['passages']), 1)
        self.assertFalse(verse()['contextual_interpretation_approved'])
        KnowledgePassage.objects.filter(pk=row.pk).update(passage='Unreviewed change')
        self.assertEqual(verse()['passages'], [])
        KnowledgePassage.objects.filter(pk=row.pk).update(passage=row.passage, revoked=True)
        self.assertEqual(verse()['passages'], [])
