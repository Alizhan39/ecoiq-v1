# Independent scientific trust — final Issue 389 contract increment
Depends on PR 447, 446 and 445. Trusted offline expert registry snapshot
binds reviewer ID, project scope, role, qualification reference and expiry,
independence assessment, public key, key validity and revocation.
Ed25519 review receipt binds subject, report digest, project, submitter,
reviewer, role, outcome and validity. Reject self review, conflicts,
revoked keys, expired credentials, wrong subject/project and invalid
signatures. A separately trusted timestamp verifier must authenticate the
token and exact message-plus-signature hash. No timestamp provider or key
enrollment implementation. No real expert identities or keys enrolled.
Registry trust anchor must come from independently controlled configuration,
not the caller or receipt. Trusted registry creation, storage, versioning,
freshness, identity proofing, conflict investigation and key recovery are
operational prerequisites. Current revocation conservatively blocks even
historical receipts; historical verification needs archived status history.
Four roles: scientific, scholarly, archive audit, replay. Presence of roles
does not prove independence between reviewers or scientific correctness.
Summary accepts trusted verifier outputs only; never expose as public API.
No automatic formula approval, religious verdict or production authorization.
Test fixtures and timestamp callbacks are synthetic, not real attestations.
CI uses a pinned cryptography package in isolated test environment only;
runtime dependency availability and security review still required.
Integration priority: merge 445 then 446 then 447 then trust PR (retarget
each to main); validate migrations and PostgreSQL cleanup/restore behavior,
confirm R2 locks and restricted DB roles, verify source snapshots and actual
replay, provision expert governance and trusted timestamping, then test
production smoke and rollback. No production deployment or issue closure.
