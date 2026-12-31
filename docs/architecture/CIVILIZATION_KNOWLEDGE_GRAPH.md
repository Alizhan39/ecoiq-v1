# Civilization Knowledge Graph v0

GET `/api/v2/civilization/graph/` is active-staff-only and non-cacheable. It projects the fixed synthetic report into a deterministic, versioned JSON nodes/edges graph for a later React Flow, 3D graph or other client. No graph database, external provider, AI or write is required.

- Research case → draft ethical question → Quran/hadith locator → current editorial record, when available.
- Research case → candidate formula → synthetic scenario → storyboard.
- Research case → proposed profession → proposed competency.
- Every edge is descriptive, **not approval**. No source is claimed to mathematically derive a formula. A source record does not validate the interpretation, hadith authenticity or experimental result.
- Shared lookup with Living Mizan checks rights, review digest, revocation and content digest. Quran ranges include only records contained in the requested range; hadith matching requires exact source URL. No text or reviewer identity in graph payload. At most 12 records per locator; truncation is explicit. Missing results do not prove absence of a source.
- No new religious source imports or approvals, and no labor-market validation. No AI draft is persisted or interpreted as a graph fact.

Run:
```sh
python manage.py test ecoiq_os.test_civilization_graph api.tests_v2_civilization_graph api.tests_v2_living_mizan
```

Next: add interactive graph to Studio, show provenance and missing-evidence filters, and link validated Hikmah drafts only through a separately reviewed artifact contract.
