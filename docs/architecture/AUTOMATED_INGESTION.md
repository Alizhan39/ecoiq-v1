# Automated ingestion first adapter
World Bank WDI API v2, ten fixed series, Kazakhstan, 2000–2030.
https://datahelpdesk.worldbank.org/knowledgebase/articles/898581
Read-only HTTPS requests, no redirects, bounded response sizes, schema and
range checks, missing values preserved, exact raw SHA256, immutable local
snapshots and receipt timestamps. No user-supplied URLs. Source revisions
produce distinct raw hashes; no automatic latest-version promotion.
No retries, cross-run persistent storage, database writes, API publication
or independent authentication. Series-level rights and methodology require
review; provider-reported does not mean independently verified.
Run python -m ecoiq_os.automated_ingestion --output /trusted/staging
on a trusted Linux machine. GitHub workflow tests on PR, manual collection
and weekly Monday 05:17 UTC schedule once present on default branch.
Artifacts expire after 30 days; durable archival and cross-run comparison
require separate approved storage. No production server or migration.
Next adapters require actual source contracts: Kazakhstan statistics,
Samruk-Kazyna/KASE, Tanzil, morphology, tafsir, GIS, planetary boundaries,
industrial flows and expert-reviewed graph. No synthetic missing data.
