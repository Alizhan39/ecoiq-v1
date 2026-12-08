from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from core.recaptcha import verify


@override_settings(RECAPTCHA_WEB_AUTH_ENABLED=True, RECAPTCHA_SITE_KEY="public",
                   RECAPTCHA_SECRET_KEY="secret", RECAPTCHA_ALLOWED_HOSTNAMES=("ecoiq.uk",))
class VerificationTests(SimpleTestCase):
    @patch("core.recaptcha.requests.post")
    def test_missing_token(self, post):
        self.assertFalse(verify(None))
        post.assert_not_called()

    @patch("core.recaptcha.requests.post")
    def test_hostname_required(self, post):
        response = Mock(status_code=200)
        post.return_value = response
        for payload in ({"success": True}, {"success": True, "hostname": "other.example"},
                        {"success": False, "hostname": "ecoiq.uk"}, []):
            response.json.return_value = payload
            self.assertFalse(verify("token"))
        response.json.return_value = {"success": True, "hostname": "ecoiq.uk"}
        self.assertTrue(verify("token"))
        post.assert_called_with("https://www.google.com/recaptcha/api/siteverify",
            data={"secret": "secret", "response": "token"}, timeout=(2, 4), allow_redirects=False)

    @patch("core.recaptcha.requests.post")
    def test_network_failure(self, post):
        import requests
        post.side_effect = requests.Timeout()
        self.assertFalse(verify("token"))

    @override_settings(RECAPTCHA_SECRET_KEY="")
    def test_missing_configuration(self):
        self.assertFalse(verify("token"))

    @override_settings(RECAPTCHA_WEB_AUTH_ENABLED=False)
    def test_disabled(self):
        self.assertTrue(verify(None))


@override_settings(RECAPTCHA_WEB_AUTH_ENABLED=True, RECAPTCHA_SITE_KEY="public",
                   RECAPTCHA_SECRET_KEY="secret", RECAPTCHA_ALLOWED_HOSTNAMES=("ecoiq.uk",))
class WebAuthTests(TestCase):
    def test_registration_rejects_missing_token(self):
        result = self.client.post("/register/", {"username": "captcha-test",
            "password1": "StrongTestPassword123!", "password2": "StrongTestPassword123!"})
        self.assertEqual(result.status_code, 400)
        self.assertFalse(get_user_model().objects.filter(username="captcha-test").exists())

    def test_login_rejects_missing_token(self):
        get_user_model().objects.create_user(username="captcha-user", password="StrongTestPassword123!")
        result = self.client.post("/login/", {"username": "captcha-user", "password": "StrongTestPassword123!"})
        self.assertEqual(result.status_code, 400)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_public_key_only(self):
        result = self.client.get("/login/")
        self.assertContains(result, 'data-sitekey="public"')
        self.assertNotContains(result, 'data-sitekey="secret"')
