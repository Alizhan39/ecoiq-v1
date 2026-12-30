# Civilization Studio — staff web preview

After deploying this change, an active staff user can sign in at `/login/` and open `/civilization-studio/`. The URL is intentionally not in public navigation. Anonymous, inactive and non-staff users are denied before computing the report.

The Django view renders the existing dependency-free interactive research UI from `run_demo()`, the same contract as `/api/v2/civilization/demo/`. It does not read a stale HTML snapshot. Responses are non-cacheable, noindex, and the executable script is hash-allowlisted by a restrictive CSP that prevents network requests and framing.

The panels show synthetic water scenarios, draft religious research questions, formula evaluation, suggested skills and storyboard frames. No real measurements, model execution, generated video, publication or intervention are asserted.

This is a server-owned staff preview, not a React SPA migration. The React route and committed bundle should be updated together in a full checkout with npm dependencies and the normal CI build.

```sh
python manage.py test core.tests_civilization_studio api.tests_v2_civilization ecoiq_os.test_civilization_demo
```
