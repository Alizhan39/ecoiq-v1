# Scientific preservation — Issue 389 increment
Depends on PR 446 and 445. PostgreSQL migration 0008 rejects UPDATE, DELETE
and TRUNCATE on three audit tables. SQLite intentionally has no guard.
Triggers do not protect against table owners/superusers, DDL, trigger
disablement, or compromised INSERT authority. Use distinct migration owner
and restricted runtime role. TRUNCATE guards can prevent Django flush and
administrative deletion; do not apply on production before rehearsal and
retention/privacy approval. Reverse removes guards only, not records.
Offline archive manifest checks five artifacts by SHA256 and byte length;
snapshot file must match trusted canonical snapshot payload hash.
No automatic export, source-document capture, runtime packaging, archival
upload, backup or restore execution. Byte verification is not replay.
Trusted offline directory required; no concurrent untrusted filesystem
writers. Individual file size limited to 1 GiB. Signature verifier uses
cryptography Ed25519; dependency availability must be checked. No signer
identity, enrollment, revocation, timestamp or independent approval.
Use dedicated private R2 archive bucket/prefix with Bucket Locks:
https://developers.cloudflare.com/r2/buckets/bucket-locks/
Separate rule administrator from writer; locks are mutable by authorized
administrators and do not guarantee regulatory WORM. Verify configuration
and overwrite/delete refusal on disposable test objects before use.
No bucket settings changed. Do not lock personal data indefinitely:
retention, erasure, lawful basis, legal holds and cost approval required.
5/10/25/50/100-year targets are planning horizons, not guarantees.
Archive exact source bytes, evaluator, OCI image digest AND image bytes,
dependency wheels/lock, OS/architecture, review receipts and trusted
manifest hash in independent backup. Exercise restore in isolated
environment, compare exact Decimal result, revalidate signatures and
revocation history, record RPO/RTO. Repeat periodically and migrate formats
and cryptography before obsolescence. No actual backups or external review.
Issue 389 remains open. No new paid infrastructure or deployment.
