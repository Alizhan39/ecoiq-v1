# Issue 389 acceptance matrix — incremental audit
Status: open, not approved for release. Scope: current main and first boundary-hardening PR.
| Original criterion | Evidence / status |
|---|---|
| Project-owned claims, canonical input, Decimal, unit, period, source digest | Existing api/process_kpi_measurement_claims.py and migration 0005; explicit supersession, source location/method/uncertainty and DB immutability outstanding |
| Same-project reads/writes, live source permissions | Existing policy plus listing recheck in this PR; regression added, CI pending |
| Human reviewer and exact passage | Existing migration 0006 and review service; numeric token regression added; semantic support, qualification and independence remain unverified |
| Reject stale, revoked, disputed or demo evidence | Existing source checks and tests; concurrency and reviewer identity adversarial coverage incomplete |
| Immutable formula snapshots and deterministic replay | Missing from main; earlier feature branches must be reconciled, not blindly copied |
| Distinct missing/invalid/unverified/blocked states | Candidate evaluator and readiness service distinguish states; no verified publication path |
| Duplicate claims and correction history | Existing append behavior; explicit supersession and idempotency outstanding |
| Exact Decimal replay | Fixed caller-independent context in this PR; historical runtime archive and formula version approval outstanding |
| No unsupported legal, religious or causal conclusions | Preserve existing false approval flags; no new public endpoints |
| Canonical 20 KPI registry | Existing ecoiq_os/formula_registry.py remains sole evaluator |
| End-to-end industrial water/energy workflow | Not demonstrated |
| Maintainer approval and CI | Pending; do not close issue automatically |
## Test evidence
New tests in api/test_process_kpi_measurement_claims.py,
api/test_process_kpi_measurement_reviews.py and ecoiq_os/test_formula_registry.py.
No test execution result available at authoring. Run normal Django CI and
formula-registry suite; review all callers of claims_for_process (now list).
No migration in this increment. Existing source digest covers indexed chunk,
not full document authenticity. No verified enterprise dataset supplied.
Remaining requested deliverables are not complete: architecture, measurement
integrity, formula governance, scientific validation, reproducibility and
security reports must incorporate actual test results and reviewed implementation.
Standards mapping requires separate source review; no certification claimed.
