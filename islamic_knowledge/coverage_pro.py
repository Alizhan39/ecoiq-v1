"""Coverage and discovery of candidate interpretations, not religious authority."""
from dataclasses import dataclass
from hashlib import sha256

from islamic_knowledge.catalog import QuranReference, surahs
from islamic_knowledge.contracts import KnowledgeBinding, SourceRecord, SourceKind, Rights, content_hash

# Analytical categories: classical commonly cited five and proposed application domains.
MAQASID_CLASSICAL = ("religion", "life", "intellect", "lineage", "wealth")
MAQASID_EXTENSIONS = ("water", "environment", "biodiversity", "justice",
                      "human_dignity", "intergenerational_welfare", "public_health",
                      "resource_security", "peace", "knowledge")


def verse_index():
    return frozenset(QuranReference(n, a).locator for n, s in surahs().items()
                     for a in range(1, s.ayah_count + 1))


def eligible(source):
    return (isinstance(source, SourceRecord) and source.authentication == "verified"
            and not source.revoked and source.rights != Rights.PERMISSION_PENDING)


def corpus_coverage(sources, *, edition, version):
    """Exact single-verse coverage for one declared Arabic edition/version."""
    if not edition or not version:
        raise ValueError("Explicit edition and version required")
    expected = verse_index()
    found = {}
    for s in sources:
        if not isinstance(s, SourceRecord):
            raise ValueError("SourceRecord required")
        if (s.kind != SourceKind.QURAN or s.language != "ar"
                or s.edition != edition or s.version != version):
            continue
        if s.locator not in expected or s.locator in found:
            raise ValueError("Duplicate or non-single-verse Arabic source")
        found[s.locator] = s
    verified = {key for key, s in found.items() if eligible(s)}
    manifest = "\n".join(f"{key}:{found[key].digest}" for key in sorted(found))
    return {"expected_verses": len(expected), "indexed_surahs": len(surahs()),
            "imported_verses": len(found), "declared_verified_verses": len(verified),
            "missing_verses": sorted(expected - found.keys()),
            "manifest_sha256": sha256(manifest.encode()).hexdigest(),
            "edition": edition, "version": version,
            "source_authentication_independently_verified": False,
            "interpretation_coverage": None, "publication_authorized": False}


@dataclass(frozen=True)
class MorphologyRecord:
    source_id: str
    verse_digest: str
    start: int
    end: int
    surface: str
    lemma: str
    root: str | None
    part_of_speech: str
    annotation_source: SourceRecord

    def validate(self, verse):
        if not eligible(verse) or verse.kind != SourceKind.QURAN or verse.language != "ar":
            raise ValueError("Verified Arabic verse required")
        if (self.source_id, self.verse_digest) != (verse.id, verse.digest):
            raise ValueError("Annotation must match exact verse version")
        if (type(self.start) is not int or type(self.end) is not int
                or not 0 <= self.start < self.end <= len(verse.passage)
                or verse.passage[self.start:self.end] != self.surface):
            raise ValueError("Annotation must preserve original text offsets")
        if any(not isinstance(x, str) or not x.strip() for x in
               (self.surface, self.lemma, self.part_of_speech)):
            raise ValueError("Explicit morphology annotation required")
        if self.root is not None and (not isinstance(self.root, str) or not self.root.strip()):
            raise ValueError("Unknown root must be null")
        if not eligible(self.annotation_source) or self.annotation_source.kind == SourceKind.AI_INFERENCE:
            raise ValueError("Licensed authenticated annotation source required")


@dataclass(frozen=True)
class DiscoveryCandidate:
    candidate_id: str
    statement: str
    source_ids: tuple[str, ...]
    maqasid: tuple[str, ...]
    methodology: str

    def __post_init__(self):
        if any(not isinstance(x, str) or not x.strip()
               for x in (self.candidate_id, self.statement, self.methodology)):
            raise ValueError("Explicit candidate metadata required")
        if not isinstance(self.source_ids, tuple) or not self.source_ids or len(set(self.source_ids)) != len(self.source_ids):
            raise ValueError("Unique source IDs required")
        if not isinstance(self.maqasid, tuple) or any(
                x not in MAQASID_CLASSICAL + MAQASID_EXTENSIONS for x in self.maqasid):
            raise ValueError("Unknown analytical category")


def discovery_candidates(verses, themes):
    """Literal substring retrieval, not automated tafsir or semantic inference."""
    for theme, terms in themes.items():
        if not isinstance(theme, str) or not theme.strip() or not terms or any(
                not isinstance(t, str) or not t.strip() for t in terms):
            raise ValueError("Explicit search terms required")
    for verse in verses:
        if not eligible(verse) or verse.kind != SourceKind.QURAN or verse.language != "ar":
            continue
        for theme, terms in themes.items():
            if any(term in verse.passage for term in terms):
                identifier = content_hash(theme + ":" + verse.id + ":" + verse.digest)
                yield DiscoveryCandidate(identifier, "Investigate theme: " + theme,
                                         (verse.id,), (), "literal substring retrieval")


def knowledge_graph(sources, candidates, bindings=()):
    """Typed graph of cited relationships, never automatic approval."""
    nodes, edges = {}, []
    for s in sources:
        if not isinstance(s, SourceRecord) or ("source", s.id) in nodes:
            raise ValueError("Unique source records required")
        nodes[("source", s.id)] = {"kind": "source", "id": s.id,
                                    "digest": s.digest, "eligible": eligible(s)}
    for c in candidates:
        key = ("candidate", c.candidate_id)
        if key in nodes or any(("source", i) not in nodes for i in c.source_ids):
            raise ValueError("Duplicate candidate or missing source")
        nodes[key] = {"kind": "candidate", "id": c.candidate_id,
                      "statement": c.statement, "status": "AWAITING_SCHOLAR_REVIEW"}
        edges.extend({"from": key, "to": ("source", i), "relation": "cites"}
                     for i in c.source_ids)
    for binding in bindings:
        if not isinstance(binding, KnowledgeBinding):
            raise ValueError("Existing KnowledgeBinding required")
        gate = binding.assess()
        key = ("principle", binding.definition.id + ":" + binding.definition.version)
        if key in nodes or any(("source", s.id) not in nodes or
                               nodes[("source", s.id)]["digest"] != s.digest
                               for s in binding.sources):
            raise ValueError("Duplicate principle or unresolved source version")
        nodes[key] = {"kind": "principle", "id": key[1],
                      "declared_review_gate_ready": gate.ready, "reasons": gate.reasons}
        edges.extend({"from": key, "to": ("source", s.id), "relation": "cites"}
                     for s in binding.sources)
    return {"nodes": list(nodes.values()), "edges": edges,
            "reviewer_identity_verified": False, "publication_authorized": False,
            "implementation_authorized": False, "causal_evidence_promoted": False}
