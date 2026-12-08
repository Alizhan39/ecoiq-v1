# Advanced technology upgrade
Reuse existing Playwright, pgvector Evidence Memory, Sentry SDK, GeoPandas,
Shapely, Folium, Plotly and vendored Three.js where appropriate. Do not duplicate
search engines or silently enable third-party telemetry.
Phase A: read-only Python and PostgreSQL capability inventory; local bounded k6
health smoke script (k6 CLI must be installed separately). This is not a full
load test or evidence of production performance. Run with a local test server
on port 8731: k6 run scripts/performance/smoke.k6.js
Phase B: finish planetary PR 421/432 and deterministic SPA build before
introducing Three.js / React Three Fiber, React Bits, MapLibre or deck.gl.
Check React 18 peer compatibility, package licenses, map tiles and attribution;
lazy-load WebGL, offer reduced-motion and non-WebGL fallback. Do not invent GIS.
Phase C: verify database extension availability using the read-only inventory.
PostGIS migration needs supported hosting, spatial reference systems, backup
and restore rehearsal; pgvector already exists in requirements and evidence
memory. No CREATE EXTENSION executed here.
Phase D: OpenTelemetry and Sentry require explicit sampling, redaction,
approved exporters/DSN and privacy review; never transmit confidential
research text, Quran text, secrets or personal data by default.
No new runtime packages, external accounts, production deployment or paid
services. No external load traffic authorized by this script.
