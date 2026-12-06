# Phase 9: Ray distributed research

The initial implementation is a trusted, isolated, local CPU Ray process for
fixed quadratic scenario batches. It deliberately does not replace the existing
Dask distributed training implementation or Celery orchestration. It does not
accept arbitrary callbacks, external cluster addresses or GPU allocation.
A dedicated process starts and shuts down its own Ray runtime, caps concurrent
tasks, limits BLAS threads, disables the dashboard, cancels outstanding work on
failure and checks results against sequential numerical evaluation. Timeouts
cover batch execution after startup; the CI job enforces an outer time limit.
Ray resource reservations are scheduling limits, not OS security boundaries.
Run only in a trusted isolated environment, never directly in a web request.
No speedup is assumed: timing includes separate startup and execution fields.

Install and test:
    pip install -r requirements-ray-lab.txt
    python -m unittest ecoiq_os.test_distributed_lab -v

Call evaluate_scenarios(context, points=..., linear=..., curvature=...,
output_unit=..., model_source=..., workers=2, batch_size=32).
The ResearchContext gate runs before computation. Source verification,
model validation, candidate Mizan review and project access remain mandatory.
No actual Samruk-Kazyna data, remote cluster, GPU, Ray Train/Tune, API,
persistent experiment registry or production deployment is included.
Future work: benchmark workloads, secure cluster transport and identity,
resource quotas, worker isolation, retry/idempotency, and adapter integration
for simulations and training. Avoid creating competing job authorities.
