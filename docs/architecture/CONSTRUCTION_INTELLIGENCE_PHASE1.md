# EcoIQ Construction Intelligence — Phase 1 discovery & architecture

Status: targeted repository audit and proposed implementation baseline; not a
certification, production rollout, or claim that Phase 1–12 are completed.
Baseline: main commit e54c0e3fa0007d1429426d3168ec50d379f1714f (PR #451).
Audit date: 2026-12-18.

## 1. Evidence and limits of this audit

The recursive Git tree at the baseline was enumerated: 3,842 entries, 3,267
blobs; API reported no truncation. Relevant authoritative documents, migrations,
domain services, API, frontend contracts, deployment and test files were
retrieved at the pinned SHA. This is a source-level targeted audit, NOT a
line-by-line security audit of all 3,267 files or a full-repository test run.
The execution environment cannot clone/install the full estate from GitHub
through its network boundary; the connected GitHub API can read and write
source. The Obsidian vault is unavailable. Local tests in this change cover the
new deterministic core; Django integration/CI must be checked before merge.
Baseline push workflow results: Django CI success (49912353503), secret scan
success (49912353527), Mobile/Desktop CI failure (49912353436). This is historical
CI evidence, not a new test run or a statement that all checks pass.

| Area | Observed authority | Reuse or gap |
|---|---|---|
| Runtime | README.md; ecoiq/settings.py; requirements.txt; render.yaml | Django 5.2 / DRF, PostgreSQL; React TypeScript Vite same-origin SPA. Do NOT introduce Flask/FastAPI or SQLAlchemy/Alembic. Django migrations are authoritative. |
| Shared OS | ecoiq_os/domains.py, flow.py, kernel.py, evidence.py; docs/architecture/ECOIQ_OS.md | Construction domain profile already exists. Domain-specific measurements adapt to shared OS; kernel currently partial, no autonomous implementation. |
| Existing construction intake | PR #359 merged; ecoiq_os/process_csv.py and process_diagnostic.py; api/v2_process_analyses.py | Strict single-process resource/loss CSV and scoped persisted summary already exist. Not an EVM work-package importer; retain it unchanged. |
| Evidence | companies/provenance.py, evidence.py, confidence.py, analyst.py; evidence_memory/models.py | Separate origin, coverage, confidence, review. Company score provenance is company-scoped, not a generic building claim table. No copy/paste scoring system. |
| Measurement reviews | api/models.py (ProcessKPIMeasurementClaim, ProcessKPIMeasurementReviewEvent); api/process_kpi_measurement_claims.py, process_kpi_measurement_reviews.py | Reported claim and reviewer event, source digest, exact quote, expiry/revocation. Current review status remains HUMAN_ATTESTED_PENDING_INDEPENDENCE, calculation/publication not authorized. Never equate reviewer attestation with engineering acceptance. |
| Formula registry | ecoiq_os/formula_registry.py, review_registry.py; ethics/models.py | Safe bounded AST, decimal, unit dimensions, draft specifications. Existing SAFE_UNIT_SYMBOLS do not include KZT or general m2; domain extension/engineering review needed before registering construction formulas. MVP formula contract is versioned and explicitly provisional. |
| Project access | gold_intelligence/access.py, models.py; docs/architecture/PROJECT_ACCESS.md; api/v2_process_analyses.py | Generic capital project identity (legacy GoldProject) with project memberships; active staff have inherited cross-project access. Not full enterprise tenant isolation. Reuse project grants for first internal slice; design verified organisation/tenant migration before external pilot. |
| Digital twin | digital_twin/models.py and service inventory; ecoiq_os/twin_calibration.py | Industrial asset/process twin exists. Not IFC/BIM geometry, 4D or 5D model; add construction adapter and asset relationships rather than replacing industrial twin. |
| Mizan/Amanah | mizan/system_balance.py, ecoiq_os/risk_amanah.py, ecoiq_os/kernel.py, islamic_knowledge/ | Hard constraints, system balance and review contract. Severity/engineering facts stay separate; no religious score or inferred guilt. No unsupported claim of independent Maqasid production engine. |
| Scientific labs | ecoiq_os/pareto_mizan_lab.py, process_simulation_lab.py, causal_lab.py, sensitivity_lab.py; requirement lab files | Research paths, not construction-calibrated prediction. Reuse adapters after real validation; do not force all dependencies into web deployment. |
| AI | platform_registry/architecture.py, agents.py; ai_gateway and LangGraph paths | AI capability is subordinate to OS; registry says no production-evaluated LLM agents. No live agent integration is claimed here. |
| Storage / async | core/storage.py, evidence_memory, settings; render.yaml | Private R2 option; DB source of record; Celery/Redis packages/code present but worker not deployed according to current architecture/docs. Validate actual deployment before using. PostGIS not established for core models. |
| UI | frontend/web/src/app/routes.tsx, api/client.ts, design-system; CLAUDE.md and quality docs | Reuse canonical API, routes, session/CSRF, and design tokens. Standalone EcoIQ Construct site is a demonstration, not production data integration. Existing SPA build artifact must match CI rebuild when frontend changes. |
| Quality | pyproject.toml, .github/workflows/django.yml, tests; platform_registry | Ruff, typed surface, Django checks, migration checks, suite, frontend, secret scan. No change to deployment or existing endpoints. |

## 2. Architecture and domain boundaries

```mermaid
flowchart LR
 UI["React / TypeScript: construction workspace"] --> API["Django REST API v2 (project-scoped)"]
 API --> ACCESS["Existing project membership + CSRF"]
 ACCESS --> HUB["Construction Data Hub: intake, validate, canonicalize"]
 HUB --> SNAP["Versioned snapshots and source manifest"]
 SNAP --> CONTROL["Schedule / BoQ / EVM calculation adapters"]
 SNAP --> BIM["BIM / Reality adapter (later)"]
 CONTROL --> OS["EcoIQ OS: flow / evidence / Mizan / Islah"]
 BIM --> OS
 OS --> SCEN["Scenarios, sensitivity, constrained optimization"]
 SCEN --> REV["Human review + independently verified claim receipts"]
 REV --> ACTION["Approved external execution (future; explicit permission)"]
 ACTION --> MRV["Measured outcomes / monitoring"]
 MRV --> SNAP
 HUB --> STORE["Private R2 / PostgreSQL (later object custody)"]
```

Implementation is a modular Django application, not a separate microservice.
The current construction slice stores normalized CSV rows + upload SHA-256, not
the authenticated original file. No source authenticity or tamper-proof
storage is inferred from a hash. The source document and immutable object
versions must be connected to EvidenceMemory in a later controlled release.
The existing permission authority is consulted before every request and write.
Import and review are explicit commands. Results are read-only; no edit,
payment, inspection acceptance or operational execution endpoints.

## 3. Target ERD (proposal, not all implemented)

```mermaid
erDiagram
 ORGANISATION ||--o{ PROJECT : contains
 PROJECT ||--o{ PROJECT_MEMBERSHIP : grants
 PROJECT ||--o{ BUILDING : contains
 BUILDING ||--o{ FLOOR : levels
 FLOOR ||--o{ ZONE : zones
 ZONE ||--o{ BIM_ELEMENT : represents
 PROJECT ||--o{ WORK_PACKAGE : decomposes
 WORK_PACKAGE ||--o{ SCHEDULE_ACTIVITY : schedules
 WORK_PACKAGE ||--o{ COST_ITEM : estimates
 WORK_PACKAGE ||--o{ ELEMENT_LINK : maps
 BIM_ELEMENT ||--o{ ELEMENT_LINK : maps
 PROJECT ||--o{ CONTRACT : binds
 CONTRACT ||--o{ INVOICE : bills
 INVOICE ||--o{ PAYMENT : settles
 PROJECT ||--o{ PURCHASE_ORDER : buys
 PURCHASE_ORDER ||--o{ DELIVERY : receives
 WORK_PACKAGE ||--o{ OBSERVATION : reports
 PROJECT ||--o{ SOURCE_VERSION : uploads
 SOURCE_VERSION ||--o{ MEASUREMENT_CLAIM : supports
 OBSERVATION ||--o{ MEASUREMENT_CLAIM : states
 MEASUREMENT_CLAIM ||--o{ REVIEW_EVENT : reviews
 PROJECT ||--o{ CONTROL_SNAPSHOT : computes
 CONTROL_SNAPSHOT ||--o{ FORECAST : explores
 CONTROL_SNAPSHOT ||--o{ RISK : flags
 RISK ||--o{ SCENARIO : explores
 SCENARIO ||--o{ DECISION : proposes
 DECISION ||--o{ APPROVAL : gates
 WORK_PACKAGE ||--o{ INSPECTION : requires
 INSPECTION ||--o{ DEFECT : identifies
```

All tenant-owned entities require a checked tenant/project context; immutable
version IDs, explicit unit/currency/as-of date, source versions and claim
receipts. Historical revisions never silently alter results. In this first
slice only existing generic Project/Membership, ControlSnapshot and
ControlReviewEvent are persisted. Normalized work-package rows live inside
the versioned snapshot; later relational migrations preserve IDs and history.
Project membership is not a substitute for tenant isolation: organisation
schemas, staff bypass review, cross-tenant tests and private storage are
blocking gates before external customer data.

## 4. First MVP contract

- One approved reporting period and one currency per CSV, exact canonical
  fields: work_id,name,unit,total_quantity,planned_quantity,reported_quantity,
  budget,actual_cost,currency,period,source_ref. Plan, reported completion and
  cost are cumulative at the same cutoff. A row is a non-overlapping work
  package. Each known value needs source_ref (unverified identifier).
- CSV UTF-8, exact schema; strict limits, duplicates and mixed currency/period
  rejected. Blank numbers = null, not zero; reported/plan quantity cannot
  exceed total. No unreliable PDF/BIM inference.
- PV = sum(BAC_i × planned_quantity_i / total_quantity_i).
  EV_reported = sum(BAC_i × reported_quantity_i / total_quantity_i).
  AC = sum(actual_cost_i); BAC = sum(budget_i).
  SPI = EV/PV; CPI = EV/AC; CV = EV−AC; SV = EV−PV.
  EAC = BAC/CPI (conditional extrapolation only, assumes cost efficiency
  continues); ETC = EAC−AC; VAC = BAC−EAC. Null for undefined ratios and
  incomplete aggregate inputs. Separate physical progress from cost-weighted
  progress. A zero budget, denominator, or missing input does not become an
  invented score. No date probability without historical distribution and
  network/resource inputs. No accepted earned value claimed.
- Decimal strings retain precision; formula manifest and version hash are
  pinned in each snapshot. Results are preliminary calculations from
  self-reported data. Validation is not verification, human attestation is not
  independent verification, and no recommendation is executable.
- Risk rule for behind-plan / cost inefficiency suggests checking underlying
  work and cost evidence; it does not establish a cause or authorize schedule
  acceleration. Safety, mandatory checks and engineering requirements are
  non-tradeable; missing safety evidence means no operational action.
- API endpoints (opt-in CONSTRUCTION_CONTROL_ENABLED=true, disabled by default; session authentication, CSRF, project-scoped READ/ANALYSE/
  APPROVE; private no-store):
  - GET/POST /api/v2/projects/{project_slug}/construction/snapshots/
    GET bounded project history; POST multipart single file. Identical bytes
    and formula version are idempotent per project. No client actor/role/status.
  - GET /api/v2/projects/{project_slug}/construction/snapshots/{id}/
    returns the report, reported-data status, hash, version and review state.
  - POST /api/v2/projects/{project_slug}/construction/snapshots/{id}/reviews/
    outcome, reason. Separate reviewer, grant rechecked; only internal review
    attested/rejected/revoked; no technical acceptance or authority to execute.
- All data in this route remains private. No public score or portfolio
  comparison. No marketing registry readiness label until evaluated.

## 5. Incremental roadmap and acceptance gates

| Phase | Deliverable / gate |
|---|---|
| 1 | Pinned source audit, dependency inventory, model/API boundaries, test plan; review draft PR. Full reproducible checkout/CI needed to complete audit and code acceptance. |
| 2 | Strict CSV slice, then XLSX, private versioned original files, source manifest and typed work/BoQ mappings. Invalid/duplicate imports produce zero partial writes; parser limits and malware scan, consent, retention. |
| 3 | Same-origin React workspace, source drawer, plan/fact per period and approved baselines. Browser/a11y, stale build and cross-project checks. |
| 4 | Relational BoQ, variation orders, approved earned value, cost and cash flow. Reconcile against accounting and qualified QS; currency/unit/date semantics. |
| 5 | IFC import, stable GUIDs, element mappings; tests on multiple building models, geometry and unit/coordinate integrity. |
| 6 | 360 capture -> observations; compare to independently labeled visible work; separate AI output from verified quantities. Privacy/retention constraints. |
| 7 | CPM/PERT (validated DAG and calendars), Monte Carlo with calibrated distributions, resource-constrained OR, Mizan Pareto options; test constraints and feasibility with engineers. |
| 8 | Procurement and warehouse, delivery dependencies, QA/ITP, defects, H&S; accepted evidence signed by qualified human. |
| 9 | Bounded agents on existing runtime, structured outputs, tool least privilege, red-team/evaluation. No payment / safety / engineering authority. |
| 10 | Real organisation tenancy, permission segregation, immutable source/receipt/version chain, audit/retention, independent and expiring review; fail-closed tests. Security is a cross-cutting prerequisite from phase 2. |
| 11 | One anonymised real project; scope/permission agreements, independent baseline from QS and site engineer, chronological/site-separated validation. |
| 12 | Production review, PostgreSQL concurrency/load, monitoring, backup/restore drills, rollback, incident runbook; measured results, no synthetic efficacy claim. |

### Priority backlog
P0: CS-01 strict bounded import; CS-02 cost-weighted plan/fact EVM; CS-03
project-scope durable versioned result; CS-04 internal human review and
audit; CS-05 local and real CI integration tests; CS-06 private-source custody
and explicit measurements; CS-07 organisation/tenant isolation; CS-08
real submission/acceptance protocol reviewed by QS/engineers.
P1: CSV/XLSX field mappings, design/RFI revisions, schedule WBS/dependency
schema and CPM, React UI linked to reports, procurement/revision linkage.
P2: IFC/4D/5D, reality capture, resource optimization/uncertainty, model
evaluation, agents; no external provider until credentials/permissions and
data protection approved.

## 6. Scientific and acceptance criteria

Compare reported and accepted quantities against independently measured QS and
engineer records. EVM reconciliation at same baseline and reporting cutoff;
holdout by project and time, not random image frames. CV precision/recall,
quantity MAE, schedule/cost error and calibration with stated sample sizes.
Record model/corpus version, provenance, uncertainty, and adverse effects.
Track reporting time, rework, resource use and delay versus baseline; use
causal claims only after identification and sensitivity checks. Require zero
unauthorized cross-project access in tested paths, no silent unknown values,
no automated acceptance and reproducibility by snapshot/contract hash.
Any demonstrated efficacy requires real pilot data and independent review.

### Test and release checklist
Local deterministic tests: 10 unit tests passed; Python syntax compilation passed. Django migration consistency and integration tests
on complete checkout; PostgreSQL concurrent import and role revocation tests;
full CI (including existing mobile baseline failure triage); source privacy
review; no main merge or production migration without review. The first
calculation slice is an internal prototype, not production readiness.
