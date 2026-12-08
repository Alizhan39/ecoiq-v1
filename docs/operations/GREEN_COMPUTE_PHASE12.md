# Phase 12 — Green AI, cybersecurity and performance foundation

Offline-only research admission contract, input-count budgets, elapsed wall
and process CPU time, Linux process lifetime peak RSS, explicit energy and
carbon assumptions and authorization-scoped cache identity. No hardware
metering, child-worker/GPU measurement, calibrated carbon footprint or
runtime enforcement. The callable is trusted, not a sandbox. Exceptions
propagate; no hard timeouts, memory isolation or rollback. An over-budget
result is withheld but work and side effects already occurred.
These contracts are not wired into scientific_dispatch, HTTP or Celery.

Production priorities before integration:
- Python/NumPy: benchmark vectorization, BLAS thread limits, bounded arrays;
  avoid unmeasured blanket optimizations.
- PyTorch/JAX/Ray: isolated offline jobs, explicit CPU/GPU and memory quotas,
  bounded batches and compilation, worker shutdown, checkpoint and retry caps.
- Celery: reject heavy tasks in eager web mode, isolated queues, time limits,
  idempotency, cancellation, bounded retries; verify actual broker topology.
- Redis: scoped cache keys, authorization recheck on read, TTL, quotas,
  eviction and stampede control; never cache secrets or private data blindly.
- PostgreSQL: EXPLAIN plans on nonproduction data, index/query budgets,
  pooling, backup and restore testing. No schema change here.
- Frontend: resolve PR 421 lockfile and PR 432 build, measure bundle sizes,
  reduced-motion and visibility-aware animation; test mobile accessibility.
- Security: dependency and secret scans, authorization tests, CSRF,
  rate limits, secure cookies, audit redaction, backup and recovery drills.
  No claims of penetration testing or certification.
- Measure baselines before/after under identical workload and hardware;
  report p50/p95 latency, throughput, CPU, process/worker/GPU memory,
  cache hits, bytes transferred and estimated versus metered energy separately.
  Do not reduce safety checks, backups or necessary redundancy to save compute.

Existing Render blueprint targets 512 MiB free web service, one Gunicorn
worker and four threads, eager Celery. Actual deployment is unverified.
No new production dependency, service, migration or infrastructure change.
Six synthetic tests. Depends on PR 431; frontend PR 432 is separate.
