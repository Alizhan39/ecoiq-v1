"""Private connected research graph backed by current editorial source records."""
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_cookie

from api.v2_civilization import _can_review
from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.civilization_graph import build_graph
from islamic_knowledge.catalog import QuranReference
from islamic_knowledge.reference_lookup import published_hadith_rows, published_quran_rows


def _metadata(row):
    # No quotation or reviewer identity. Editorial status is not authenticity.
    return {"id": row.pk, "work": row.work, "source_kind": row.kind, "source_url": row.source_url,
            "edition": row.edition, "source_version": row.source_version, "language": row.language,
            "provider": row.provider, "rights": row.rights, "source_digest": row.digest,
            "review_status": "editorially_reviewed", "interpretation_approved": False}


def _lookup(report):
    result = {}
    for question in report["ethics"]:
        for locator in question["quran_locators"]:
            key = ("quran", locator)
            if key in result:
                continue
            surah, verses = locator.split(":")
            start, _, end = verses.partition("-")
            ref = QuranReference(int(surah), int(start), int(end) if end else None)
            rows, truncated = published_quran_rows(ref.surah, ref.ayah_start, ref.ayah_end or ref.ayah_start)
            result[key] = {"records": [_metadata(row) for row in rows], "truncated": truncated}
        locator = question["hadith_review_locator"]
        if locator and ("hadith", locator) not in result:
            rows, truncated = published_hadith_rows(locator)
            result[("hadith", locator)] = {"records": [_metadata(row) for row in rows], "truncated": truncated}
    return result


def research_graph(report):
    """Shared live graph projection for JSON and the protected Studio."""
    return build_graph(report, _lookup(report))


@never_cache
@vary_on_cookie
@require_GET
def civilization_graph(request):
    if not _can_review(request.user):
        return JsonResponse({"error": "Staff review permission required."}, status=403)
    report = run_demo()
    return JsonResponse(research_graph(report), json_dumps_params={"allow_nan": False})
