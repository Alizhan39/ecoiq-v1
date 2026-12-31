"""CLI benchmark authority, opt-in and attribution checks."""
from io import StringIO
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from ai_gateway.exceptions import FreeModelsUnavailable

CMD = "ai_gateway.management.commands.benchmark_hikmah"


@override_settings(AI_FREE_ONLY=True, AI_ALLOW_PAID_MODELS=False, AI_STAFF_MODEL_OVERRIDE_ENABLED=True)
class HikmahBenchmarkCommandTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("benchmark-staff", is_staff=True)

    def run_command(self, **kwargs):
        out = StringIO()
        call_command("benchmark_hikmah", stdout=out, **kwargs)
        return json.loads(out.getvalue())

    @patch(CMD + ".registry.resolve")
    @patch(CMD + ".service.chat")
    def test_dry_run_never_calls_registry_or_provider(self, chat, resolve):
        result = self.run_command(model_key=["a"], trials=2)
        self.assertFalse(result["live_execution_requested"])
        self.assertEqual(result["planned_gateway_requests"], 2)
        chat.assert_not_called()
        resolve.assert_not_called()

    @patch(CMD + ".service.chat")
    def test_requires_active_staff(self, chat):
        with self.assertRaises(CommandError):
            self.run_command(model_key=["a"], execute=True)
        member = get_user_model().objects.create_user("benchmark-member")
        with self.assertRaises(CommandError):
            self.run_command(model_key=["a"], execute=True, staff_id=member.pk)
        chat.assert_not_called()

    @override_settings(AI_FREE_ONLY=False)
    @patch(CMD + ".service.chat")
    def test_paid_policy_refused(self, chat):
        with self.assertRaises(CommandError):
            self.run_command(model_key=["a"], execute=True, staff_id=self.staff.pk)
        chat.assert_not_called()

    @patch(CMD + ".registry.resolve")
    @patch(CMD + ".service.chat")
    def test_gateway_error_retained_without_raw_text(self, chat, resolve):
        chat.side_effect = FreeModelsUnavailable()
        result = self.run_command(model_key=["a"], execute=True, staff_id=self.staff.pk)
        resolve.assert_called_once_with("a", self.staff)
        self.assertEqual(chat.call_args.kwargs["model_key"], "a")
        self.assertEqual(result["results"][0]["status"], "GATEWAY_ERROR")
        self.assertIsNone(result["summaries"][0]["exact_route_schema_rate"])
        self.assertFalse(result["publication_allowed"])
