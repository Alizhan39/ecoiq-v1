# Hikmah Lab — governed AI research drafts (v0)

- GET /api/v2/civilization/hikmah/ previews the fixed synthetic water case, no inference.
- POST the same endpoint with JSON `{"case_id":"synthetic-water-v1","execute":true}`, active staff session and CSRF token, to explicitly request a draft. The existing free-only AI Gateway and throttles apply. No model or provider override from client input.
- The provider is selected by the current gateway registry; NVIDIA NIM is eligible only if its existing development configuration and reviewed allowlist permit it. Other approved models may be selected. No claim of NVIDIA usage until actual routing metadata confirms it.
- Only fixed research questions and synthetic case metadata go to the model. It may return one or two hypotheses tied to known draft ethical question IDs, supported candidate families, necessary measurements, an experiment and a falsifier. No arbitrary formula evaluation; no raw rejected model response is returned.
- Output validation is structural, not scientific or religious review. Even a valid draft is UNTESTED and requires human review. No publication, implementation, scoring, real observations, or persistent records.

Tests:
```sh
python -m unittest ecoiq_os.test_hikmah_lab
python manage.py test api.tests_v2_hikmah
```

Next: run a controlled live gateway evaluation with a configured NVIDIA preview model, record actual routing and test success/rejection rates; separately build validated datasets, reviewed source graph and real formula testing. No GPU server is necessary for this hosted inference path.
