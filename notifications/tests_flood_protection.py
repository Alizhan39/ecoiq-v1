"""Regression checks for notification floods and CAPTCHA validation."""
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings

from notifications.antispam import ratelimit, turnstile
from notifications.models import AdminNotification


@override_settings(TURNSTILE_SITE_KEY="public", TURNSTILE_SECRET_KEY="secret")
class StrictTurnstileTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @patch("requests.post")
    def test_missing_or_wrong_binding(self, post):
        response = Mock(status_code=200)
        post.return_value = response
        for payload in (
            {"success": True},
            {"success": True, "hostname": "ecoiq.uk"},
            {"success": True, "action": "contact", "hostname": "other.example"},
            {"success": True, "action": "other", "hostname": "ecoiq.uk"},
            {"success": "true", "action": "contact", "hostname": "ecoiq.uk"},
            [],
        ):
            response.json.return_value = payload
            self.assertFalse(turnstile.verify("token", expected_action="contact",
                                              expected_hostname="ecoiq.uk").ok)

    @patch("requests.post")
    def test_valid_token_and_replay(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {
            "success": True, "action": "contact", "hostname": "ecoiq.uk"}
        self.assertTrue(turnstile.verify("token", expected_action="contact",
                                         expected_hostname="ecoiq.uk").ok)
        self.assertFalse(turnstile.verify("token").ok)
        post.assert_called_once()

    @patch("requests.post")
    def test_oversized_token(self, post):
        self.assertFalse(turnstile.verify("x" * 2049).ok)
        post.assert_not_called()

    @patch("requests.post")
    def test_http_error(self, post):
        post.return_value = Mock(status_code=503)
        self.assertFalse(turnstile.verify("token").ok)


class FloodTests(SimpleTestCase):
    @override_settings(IS_PRODUCTION=True)
    @patch("notifications.antispam.ratelimit.cache.add", side_effect=RuntimeError)
    def test_cache_failure_blocks_production(self, add):
        self.assertTrue(ratelimit._hit("test", 30, 3600)[0])

    @override_settings(ANTISPAM_LIMITS={"global": (30, 3600)})
    def test_distributed_flood_ceiling(self):
        cache.clear()
        self.addCleanup(cache.clear)
        for i in range(1000):
            result = ratelimit.check(ip=f"192.0.2.{i % 250 + 1}",
                                     email=f"test{i}@example.com",
                                     message=f"message {i}", form="contact")
            self.assertEqual("global" in result, i >= 30)


class InboxTests(TestCase):
    def test_quarantine_not_counted_as_unread(self):
        for state in ("accepted", "legitimate", "review", "rejected", "archived"):
            AdminNotification.objects.create(title=state, spam_status=state)
        self.assertEqual(AdminNotification.unread_count(), 2)
