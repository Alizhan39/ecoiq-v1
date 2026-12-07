# Web authentication CAPTCHA

Register a Google reCAPTCHA v2 checkbox key for ecoiq.uk and www.ecoiq.uk.
Set RECAPTCHA_SITE_KEY and RECAPTCHA_SECRET_KEY in Render environment (never
GitHub), then RECAPTCHA_WEB_AUTH_ENABLED=true. Default false permits a staged
rollout. RECAPTCHA_ALLOWED_HOSTNAMES defaults to ecoiq.uk,www.ecoiq.uk.
Verify both login and registration on staging before enabling production.
Missing keys, missing/invalid/expired/replayed tokens, wrong hostname or
provider outage reject protected POSTs. Google handles token single use.
Existing rate limits and CSRF remain. Existing Turnstile contact and lead
forms remain unchanged. This does not cover SPA JSON authentication, mobile,
admin, newsletter or general API traffic. Do not claim global protection.
Review privacy notice and Google terms before enabling. Roll back via flag
only if necessary; existing rate limits remain active. No keys or live
deployment are supplied by this PR.
