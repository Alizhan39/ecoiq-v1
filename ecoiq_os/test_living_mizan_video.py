"""Plan fidelity, network boundaries and explicit billable action guard."""
import io
import json
import unittest
from unittest.mock import MagicMock

from ecoiq_os.living_mizan import analyse, catalogue
from ecoiq_os.living_mizan_video import build_video_plan, cloud_payload, demo_plan
from ecoiq_os.wan_video import WanClient, WanError, wan22_command


class LivingMizanVideoTests(unittest.TestCase):
    def test_every_context_and_formula_supports_video_plan(self):
        seen = set()
        for domain in catalogue()['domains']:
            for key in domain['formula_keys']:
                plan = demo_plan(domain['code'], key)
                seen.add(key)
                self.assertEqual(sum(scene['duration_seconds'] for scene in plan['scenes']), 30)
                self.assertFalse(plan['provider_called'])
                self.assertFalse(plan['publication_permitted'])
                self.assertEqual(plan['remotion_props']['mode'], 'ILLUSTRATIVE SYNTHETIC SCENARIO')
                self.assertEqual(plan['provider_payload']['parameters']['duration'], 5)
        self.assertEqual(len(seen), 20)

    def test_video_data_preserves_numbers_and_never_exposes_private_inputs_to_provider(self):
        key = 'living_wage_coverage'
        result = analyse('04', situation='PRIVATE PERSON NAME', period='2026-04', observations={key: {
            'baseline': {'eligible_workers_at_or_above_local_benchmark': 60, 'assessed_workers': 100},
            'alternative': {'eligible_workers_at_or_above_local_benchmark': 85, 'assessed_workers': 100},
            'source_ref': 'private payroll file', 'alternative_ref': 'private proposed pay plan'}})
        plan = build_video_plan(result, key)
        props = plan['remotion_props']
        self.assertEqual(props['baseline'], '60.0')
        self.assertEqual(props['alternative'], '85.00')
        self.assertEqual(props['baselineSources'], ['private payroll file'])
        self.assertEqual(props['period'], '2026-04')
        self.assertEqual(props['referenceLeads'], ['4:29', '16:90'])
        self.assertEqual(plan['provider_payload'], cloud_payload('04'))
        self.assertNotIn('private', json.dumps(plan['provider_payload']).lower())
        self.assertNotIn('16:90', json.dumps(plan['provider_payload']))
        self.assertEqual(props['mode'], 'USER-REPORTED INPUTS — NOT VERIFIED')
        with self.assertRaises(ValueError):
            build_video_plan(result, 'water_intensity')
        self.assertIsNone(build_video_plan(analyse('08'), 'water_intensity')['remotion_props']['baseline'])

    def test_wan_uses_only_fixed_generic_prompt_and_no_automatic_paid_generation(self):
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value = io.BytesIO(json.dumps({'output': {'task_id': 'job-123', 'task_status': 'PENDING'}}).encode())
        client = WanClient('test-workspace', 'eu-central-1', 'test-key', opener=opener)
        with self.assertRaises(WanError):
            client.submit('08')
        opener.open.assert_not_called()
        result = client.submit('08', confirm_paid=True)
        self.assertEqual(result['status'], 'PENDING')
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, 'https://test-workspace.eu-central-1.maas.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis')
        self.assertEqual(json.loads(request.data), cloud_payload('08'))
        self.assertEqual(request.get_header('X-dashscope-async'), 'enable')
        self.assertEqual(request.get_header('Authorization'), 'Bearer test-key')
        self.assertFalse(cloud_payload('08')['parameters']['audio'])
        self.assertFalse(cloud_payload('08')['parameters']['prompt_extend'])
        self.assertIn('ti2v-5B', wan22_command('08'))
        with self.assertRaises(ValueError):
            cloud_payload('08', 'arbitrary-model')

    def test_poll_rejects_foreign_id_and_never_fetches_output(self):
        opener = MagicMock()
        def response(task, url):
            opener.open.return_value.__enter__.return_value = io.BytesIO(json.dumps({'output': {'task_id': task, 'task_status': 'SUCCEEDED', 'video_url': url}}).encode())
        client = WanClient('test-workspace', 'eu-central-1', 'test-key', opener=opener)
        response('job-123', 'https://example.oss-eu-central-1.aliyuncs.com/output.mp4')
        self.assertEqual(client.poll('job-123')['status'], 'SUCCEEDED')
        self.assertEqual(opener.open.call_count, 1)
        response('other', 'https://example.oss-eu-central-1.aliyuncs.com/output.mp4')
        with self.assertRaises(WanError):
            client.poll('job-123')
        response('job-123', 'http://localhost/unsafe')
        with self.assertRaises(WanError):
            client.poll('job-123')
        with self.assertRaises(ValueError):
            client.poll('../bad')
        with self.assertRaises(ValueError):
            WanClient('evil.example/', 'eu-central-1', 'test-key')
