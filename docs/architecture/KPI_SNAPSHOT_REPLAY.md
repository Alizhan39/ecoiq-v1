# Issue 389 — private KPI calculation snapshot increment
Depends on measurement review PR 445. Uses existing canonical formula registry
and project permission checks. Additive migration 0007. Store exact Decimal
strings, input claim and source hashes, formula metadata, evaluator file hash,
review event references/status, actor and supersession links. Candidate
arithmetic uses explicit Decimal context (28 digits, half even).
Missing/duplicate inputs rejected; blocked evidence yields no result.
Reported or human-attested inputs may yield an explicitly unverified candidate
calculation, never approved for publication, implementation or verified use.
Replay verifies current project/source access, snapshot and claim integrity,
and evaluator file hash; reconstructs stored formula, not floating registry
entry. On evaluator change, fail closed and require the archived evaluator.
Historical arithmetic replay is not current evidence approval.
Corrections append a linked record; single successor constraint. No updates
or deletes through service; privileged ORM/database writes remain possible.
No WORM archive, independent signatures, archived evaluator/runtime storage,
retention guarantee, migration execution or actual 25-year replay guarantee.
Existing Git history alone does not guarantee runnable historical environments.
Next: database-level immutability, archived runtime/source retention policy,
independent review authorization, full security and zero-denominator tests.
Do not reverse migration after real audit records without retention review.
Issue 389 remains open; no public API or production deployment.
