# Scientific Decision Intelligence API Platform

Status: proposed incremental architecture. This change implements only internal
candidate discovery and definition identity. It does not expose a new HTTP
route, certify formulas or make external execution/replay available.

## Decision

EcoIQ remains one OS with its deterministic decision kernel. Do not create a
microservice or duplicate expression per formula. Build on
`ecoiq_os/formula_registry.py` (20 provisional KPI formulas, bounded AST,
Decimal, unit checks) and `ecoiq_os/foundation_catalog.py` (33 candidate KPI
questions). Existing project preview endpoints in `api/v2_formula_flow.py`
and `api/v2_process_formula_review.py` remain protected and unchanged.
Django REST Framework and Pydantic are already dependencies; no framework
migration is needed. The existing `ecoiq_os/domains.py` defines industry
sectors, a separate axis from scientific formula categories.

## Phase 1 — inventory and read-only contracts

- Derive a candidate catalogue from the existing registry, grouped by its
  canonical categories: financial, resource, environmental, social, justice,
  accountability.
- Identify each definition by key, registry version and SHA-256 canonical
  definition digest; include input/output units and interpretation limits.
  The digest is not a signature, evaluator identity, review or run receipt.
- Inventory other actual calculators across the repo with owners, paths,
  consumers, provenance and tests; distinguish registered, unregistered,
  candidate, deprecated and approved. Do not invent formula counts.
- New API contracts must be additive; preserve existing session and project
  authorization, status vocabulary and null semantics.

## Phase 2 — immutable versions and reproducible runs

- Create append-only FormulaRevision records keyed by stable namespaced ID and
  version, binding full canonical formula definition, units, assumptions,
  calibration/benchmark references, schema version, implementation and
  dependency/build artifact digests. Never silently overwrite a revision.
- Existing calculators register through vetted adapters, no client-provided
  executable expressions. Separate deterministic, statistical, simulation
  and ML capabilities; document accuracy, uncertainty and limits.
- Persist CalculationRun receipts: revision, immutable input snapshots and
  evidence row IDs, exact period/unit, engine/runtime and dataset versions,
  output, algorithm/seed (if relevant), tolerance, actor, tenant, timestamps
  and lineage. Store confidential inputs with governed access, not in public
  catalogue. Separate request idempotency from scientific reproducibility.
- Replays must use original revisions and artifacts; compare outputs against
  documented tolerance. Missing artifacts make replay unavailable, not
  successful. A content hash alone is not reproducibility.
- Bind independent review receipts to an exact revision digest; changing
  definition or evidence invalidates prior approval. Preserve existing
  evidence/publication semantics; a calculated number is not a verified fact.

## Phase 3 — private scientific API pilot (proposed paths, not live)

- GET /api/v3/science/domains/
- GET /api/v3/science/{domain}/formulas/
- GET /api/v3/science/{domain}/formulas/{id}/versions/{version}/
- POST /api/v3/science/{domain}/calculations/ (explicit pinned version)
- GET /api/v3/science/calculations/{run_id}/
- POST /api/v3/science/calculations/{run_id}/replay/

Keep the proposed v3 namespace independent of existing v1/v2 routes; decide
final routing after inventory. Start private/opt-in only. External machine
credentials require tenant-scoped least privilege, secure rotation/revocation,
per-object authorization, rate/compute quotas, auditing, no shared cache for
private results. Do not expose candidate execution to service accounts.
Hide confidential evidence, unlicensed text and unreviewed sacred-source
mappings from public responses. Use consistent OpenAPI contracts and
bounded inputs, fail closed on unknown units, missing data or authorization.
Heavy computations use existing Celery and later measured scaling; do not
introduce separate infrastructure until workload tests justify it.

## Phase 4 — enterprise and government publication

Only independently reviewed, approved revisions with valid domain-specific
evidence and tested authorization can be published. A calculation is not
authorization to implement a consequential decision. Gate release on:

1. Full calculator inventory and explicit ownership; all live entry points
   account for exact revision and evidence lineage.
2. Golden cases, dimensional/boundary/missing-input tests, independent
   scientific review and documented uncertainty; cross-run replay fixtures.
3. PostgreSQL concurrency and immutability, tenant isolation/IDOR, credential
   revocation, no regressions in existing API routes and publication gates.
4. OpenAPI schema linting, generated contract tests, consumer compatibility,
   latency/capacity budgets, access logs and rollback rehearsal.
5. Developer sandbox and SDK against approved non-sensitive examples only.

Do not mark components PRODUCTION before passing the existing code-owned
maturity rules. No status promotion is part of this first change.
