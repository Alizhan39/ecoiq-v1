# Civilization Studio — API v2 research preview

The merged offline research pipeline is now available through the existing Django session boundary.

- GET `/api/v2/civilization/demo/`: active staff session only; JSON matches `run_demo()` exactly.
- Anonymous, inactive and non-staff sessions receive 403. Modifying methods are not allowed.
- No query parameters change the report. No external calls, case persistence, policy approval, publication or video generation.
- Responses are private and non-cacheable; the report retains nulls, synthetic data labels and review gates.

The next React Studio can consume this endpoint using the existing same-origin session authentication. Do not present this report as a real-country assessment or link it in public navigation. Real case execution, input schemas, source review, model gateway integration and media production require separate review.

Test after installing the repository dependencies:

```sh
python manage.py test api.tests_v2_civilization ecoiq_os.test_civilization_demo
```

This is a fixed research preview, not an unrestricted API for accepting arbitrary data or running external tools.
