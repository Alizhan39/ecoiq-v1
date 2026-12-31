"""Shared bounded lookup for rights-bearing, digest-checked source records."""
from django.db.models import Q

from islamic_knowledge.contracts import SourceKind
from islamic_knowledge.models import KnowledgePassage

MAX_PASSAGES_PER_REFERENCE = 12


def _checked(rows, limit):
    candidates = list(rows.defer("embedding")[:limit + 1])
    return ([row for row in candidates[:limit] if row.source_digest() == row.digest],
            len(candidates) > limit)


def published_quran_rows(surah, start, end, limit=MAX_PASSAGES_PER_REFERENCE):
    rows = KnowledgePassage.published().filter(
        kind__in=(SourceKind.QURAN.value, SourceKind.TRANSLATION.value, SourceKind.TAFSIR.value),
        surah=surah, ayah_start__gte=start, ayah_start__lte=end,
    ).filter(Q(ayah_end__isnull=True) | Q(ayah_end__lte=end))
    return _checked(rows, limit)


def published_hadith_rows(locator):
    # Exact URL only: never infer collection/number from an unrelated text.
    rows = KnowledgePassage.published().filter(kind=SourceKind.HADITH.value, source_url=locator)
    return _checked(rows, MAX_PASSAGES_PER_REFERENCE)
