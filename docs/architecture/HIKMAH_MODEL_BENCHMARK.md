# Hikmah model route benchmark v0

This CLI measures **structural adherence**, not truth, research novelty, scientific validity, religious competence or model superiority. It reuses the exact fixed synthetic prompt, validator and existing gateway policy.

Dry run (no catalogue lookup, model call or key required):
```sh
python manage.py benchmark_hikmah
```

For live evaluation, first use the approved staff model catalogue (/api/ai/models/) to obtain opaque model keys. NVIDIA preview must already be configured and allowlisted; no new provider credentials or paid models are enabled by this change. Replace the placeholder keys and staff ID with actual values.

```sh
python manage.py benchmark_hikmah --model-key APPROVED_KEY --trials 2
python manage.py benchmark_hikmah --model-key APPROVED_KEY --trials 2 --staff-id STAFF_ID --execute > hikmah-benchmark.json
```

Up to three unique keys and three trials per key. All routes resolve before first inference; gateway fallback may perform additional upstream attempts according to existing router policy. Staff-only pinning, active staff account, free-only enabled and paid models disabled are mandatory. Explicit execution can consume prototype quotas; never run it implicitly.

Report contains requested/served/pinned model keys and resolved model name if provided, fallback, elapsed gateway time, structural pass/reject, safe gateway errors and validated **unverified** draft text for independent human assessment. Rejected raw answers are withheld. Only successes and rejects with exact requested/pinned/served route and explicit no-fallback flag enter the per-route schema rate. Route-key equality alone is not equality of underlying models for router services. Unattributed responses and gateway failures are counted separately. Rates without a denominator are null.

Run tests:
```sh
python -m unittest ecoiq_os.test_hikmah_benchmark
python manage.py test ai_gateway.tests_hikmah_benchmark
```

No live calls were made while implementing this code. Next: live opt-in benchmark on available configured routes followed by manual rubric review of testability, dimensional consistency, falsifiability and ethical/source fidelity. Do not treat a schema rate as a quality score. Formula discovery needs separate empirical testing.
