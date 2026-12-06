# Phase 10: MLflow scientific memory

Trusted local research adapter with a SQLite tracking/registry backend and
private local artifact directory. Stores algorithm version, code/data/evaluation
digests, seed, explicit metric units, scalar parameters, evidence references,
assumptions and the supplied experimental report. Optional numeric weights
are stored as inert JSON manifests and registered as candidate versions;
they are not loadable MLflow model flavors or deployable models.

Comparison filters by case, dataset and evaluation digest, metric name and
unit and verifies manifest bytes and metric values before sorting. No automatic
selection or promotion, production alias, execution or publication.
The existing ResearchContext simulation gate remains mandatory. Causal
research at UNTESTED cannot yet use this adapter without a separate
research-only gate. Reports are supplied by trusted callers; their truth
and source lineage are not independently verified by this adapter.

Run on an isolated private worker with Python 3.11:
    pip install -r requirements-mlflow-lab.txt sqlalchemy alembic
    python -m unittest ecoiq_os.test_experiment_registry_lab -v

Use record_experiment(context, root=..., experiment=..., algorithm=...,
algorithm_version=..., dataset_sha256=..., evaluation_sha256=...,
code_sha256=..., seed=..., metrics=..., metric_units=..., parameters=...,
report=..., model_parameters=...). Use compare_runs for comparable metrics.
Never put credentials, personal records or confidential observations into
parameters or reports. Root must be administered by a trusted operator and
kept private. SQLite and local artifact storage are not multi-tenant security
boundaries. Do not expose an MLflow server to the internet.

Future work: adapters for all nine labs, observation-level verified lineage,
transactional/idempotent writes, authenticated tenant-scoped registry,
immutable audit records, encrypted storage and backups, drift evaluation,
independent promotion review and deployment integration.
No production API, server, actual Samruk-Kazyna data or deployed model.
