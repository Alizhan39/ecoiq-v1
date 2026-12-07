"""Optional Google reCAPTCHA v2 for Django web authentication."""
from django.conf import settings
from django.contrib.auth.views import LoginView
import requests


def enabled():
    return bool(settings.RECAPTCHA_WEB_AUTH_ENABLED)


def public_key():
    return settings.RECAPTCHA_SITE_KEY if enabled() else ""


def verify(token):
    """Fail closed when enabled; never log secrets, tokens or credentials."""
    if not enabled():
        return True
    if not settings.RECAPTCHA_SITE_KEY or not settings.RECAPTCHA_SECRET_KEY:
        return False
    if not isinstance(token, str) or not token or len(token) > 4096:
        return False
    try:
        response = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={"secret": settings.RECAPTCHA_SECRET_KEY, "response": token},
            timeout=(2, 4), allow_redirects=False,
        )
        if response.status_code != 200:
            return False
        payload = response.json()
    except (requests.RequestException, ValueError):
        return False
    return (
        isinstance(payload, dict)
        and payload.get("success") is True
        and payload.get("hostname") in settings.RECAPTCHA_ALLOWED_HOSTNAMES
    )


class CaptchaLoginView(LoginView):
    def get_context_data(self, **kwargs):
        return super().get_context_data(recaptcha_site_key=public_key(), **kwargs)

    def post(self, request, *args, **kwargs):
        if not verify(request.POST.get("g-recaptcha-response")):
            return self.render_to_response(self.get_context_data(
                form=self.get_form_class()(),
                captcha_error="Please complete the security check and try again.",
            ), status=400)
        return super().post(request, *args, **kwargs)
