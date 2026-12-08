# Unified data lake — first WDI adapter
Depends on PR 437. Public-provider data only; not a tenant/private document
store. Reuse existing R2-compatible boto3 client and PostgreSQL connection
via explicit offline operator invocation. No connection or credentials
configured here. SQL is operator-provisioned, not a Django migration.
Use a private bucket and dedicated least-privilege database roles (grant
SELECT/INSERT only, no UPDATE/DELETE to ingestion role; owner separate).
Validate conditional PutObject support in installed boto3 and R2; fail
closed on unsupported operation. Read back exact bytes. A failed DB write
may leave an orphan R2 object; retry is idempotent for rows, retrieval
receipts record each successful attempt. No cross-store atomicity or
automatic garbage collection. No actual R2 or PostgreSQL test performed.
Version ID binds source URL, raw hash, parser version. Identical bytes
deduplicate; metadata-only raw changes create versions too. No semantic
revision classification or automatic latest selection. Bump parser version
for parser changes. SQL count check is not a full tamper audit.
Graph links observations to exact source versions only. Existing Evidence
Memory remains authoritative for text and retrieval authorization; no
indexing/public sharing added. Ten scientific modules recognized by existing
dispatcher; each is blocked until rights, independent review and module
specific data mapping. No real-data execution or automatic policy decisions.
Next: real PostgreSQL integration tests and migration, private R2 readback,
role permissions and audit, reconciliation, durable scheduled collector,
approved methodology/rights, reviewed mappings to each scientific lab.
No new infrastructure, dependencies or charges introduced.
