import unittest
from dataclasses import replace

from islamic_knowledge.catalog import QuranReference
from islamic_knowledge.contracts import SourceRecord, SourceKind, Rights, content_hash
from islamic_knowledge.coverage_pro import (
    verse_index, corpus_coverage, MorphologyRecord, discovery_candidates, knowledge_graph,
)


def fixture():
    # Synthetic string, explicitly not a Quran quotation.
    passage = "fixture"
    return SourceRecord("fixture", SourceKind.QURAN, "synthetic test only", "1:1",
                        "fixture", "1", passage, content_hash(passage), "ar",
                        Rights.OWNED, "synthetic", "verified", QuranReference(1, 1))


class CoverageProTests(unittest.TestCase):
    def test_index(self):
        self.assertEqual(len(verse_index()), 6236)

    def test_empty_and_partial_coverage(self):
        self.assertEqual(corpus_coverage([], edition="fixture", version="1")["imported_verses"], 0)
        row = fixture()
        report = corpus_coverage([row], edition="fixture", version="1")
        self.assertEqual(report["imported_verses"], 1)
        self.assertEqual(report["declared_verified_verses"], 1)
        self.assertFalse(report["source_authentication_independently_verified"])
        self.assertEqual(corpus_coverage([replace(row, rights=Rights.PERMISSION_PENDING)],
                         edition="fixture", version="1")["declared_verified_verses"], 0)
        with self.assertRaises(ValueError):
            corpus_coverage([row, row], edition="fixture", version="1")

    def test_exact_offsets(self):
        row = fixture()
        annotation = replace(row, id="annotation", kind=SourceKind.SCHOLARLY_POSITION)
        record = MorphologyRecord(row.id, row.digest, 0, 7, "fixture", "fixture",
                                  None, "synthetic", annotation)
        record.validate(row)
        with self.assertRaises(ValueError):
            replace(record, end=6).validate(row)

    def test_candidate_review_gate(self):
        row = fixture()
        candidates = list(discovery_candidates([row], {"test": ("fixture",)}))
        self.assertEqual(len(candidates), 1)
        graph = knowledge_graph([row], candidates)
        self.assertEqual(graph["nodes"][1]["status"], "AWAITING_SCHOLAR_REVIEW")
        self.assertFalse(graph["implementation_authorized"])
        self.assertFalse(graph["causal_evidence_promoted"])
        self.assertEqual(list(discovery_candidates([replace(row, revoked=True)],
                         {"test": ("fixture",)})), [])
        with self.assertRaises(ValueError):
            knowledge_graph([], candidates)
