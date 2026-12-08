# Phase 5 — Quranic wisdom coverage
Reuse the existing Hafs reference index, SourceRecord, KnowledgeBinding and
content-bound scholar receipts. All 6236 verse locators are enumerated from
the existing 114-surah metadata; this is not an import of Arabic text.
Track one edition and version independently, exact verse hashes, missing
locators and declared authenticated/licensed records. No text is synthesized.
Quran.kz is a potential source only after permission, edition and access terms
are verified. No scraping, corpus import or claim of full interpretation.

Morphology records validate exact Unicode offsets against the original text,
with separately attributed annotations. No Arabic parser or morphological
corpus is included. Search yields unlimited-in-count candidate records by
literal matching supplied terms; not semantic discovery, tafsir or rulings.
Classical Maqasid categories are distinguished from proposed analytical
extensions, which require scholarly and technical review. Graph edges encode
citations, not proof. Existing KnowledgeBinding assesses declared receipts;
reviewer identity and source authentication require a trusted external store.
No automatic approval, causal promotion, database, API or production changes.
Tests use synthetic strings only, never fabricated Quran verses in a corpus.
Depends on PR 425. Run python -m unittest islamic_knowledge.test_coverage_pro -v.
