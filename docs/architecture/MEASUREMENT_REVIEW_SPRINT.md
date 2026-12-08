# Issue 389 — measurement review first increment
Reuse ProcessKPIMeasurementClaim, EvidenceMemory, canonical formula registry
and existing project permissions. New append-only-by-service event and
migration 0006; internal service only. Exact passage offsets and hash, human
attested value/unit/period, claim fingerprint, qualification reference,
conflict disclosure, review expiry and live grant/source checks.
Passage substring checks and numeric equality are NOT semantic proof:
a qualified human must determine whether the passage actually supports
the claim. No authentication of qualifications or independence, no automatic
verification, no calculation approval. Privileged database writes could
alter events; no database-level immutability or concurrent revocation
guarantee. No public endpoint or raw passage export.
Next increment: independently authorized review policy, immutable formula
snapshots and versioned replay, supersession and retention controls.
Migration is additive; rehearse backup/restore before applying. Reverse
migration drops review events, so preserve audit history rather than
reversing after real use. No production migration executed.
Target tests: python manage.py test api.test_process_kpi_measurement_reviews
Normal Django CI must pass. Issue 389 remains open.
