"""Staff-only research preview; no public score, source approval, or writes."""
import json

from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect

from ecoiq_os.living_mizan import analyse, catalogue
from ecoiq_os.living_mizan_video import build_video_plan
from islamic_knowledge.contracts import SourceKind
from islamic_knowledge.models import KnowledgePassage
from islamic_knowledge.views import passage_json

MAX_BODY = 32000
MAX_PASSAGES_PER_REFERENCE = 12


def _published_passages(lead):
    """Use only currently published rights-bearing source records in range."""
    rows = KnowledgePassage.published().filter(
        kind__in=(SourceKind.QURAN.value, SourceKind.TRANSLATION.value, SourceKind.TAFSIR.value),
        surah=lead['surah'], ayah_start__gte=lead['ayah_start'], ayah_start__lte=lead['ayah_end'],
    ).filter(Q(ayah_end__isnull=True) | Q(ayah_end__lte=lead['ayah_end'])).defer('embedding')
    candidates = list(rows[:MAX_PASSAGES_PER_REFERENCE + 1])
    valid = [passage_json(row) for row in candidates[:MAX_PASSAGES_PER_REFERENCE]
             if row.source_digest() == row.digest]
    return {**lead, 'passages': valid, 'source_status': 'EDITORIALLY_REVIEWED_PASSAGES' if valid else 'NO_PUBLISHED_PASSAGE',
            'passages_truncated': len(candidates) > MAX_PASSAGES_PER_REFERENCE,
            'contextual_interpretation_approved': False}


@never_cache
@require_http_methods(['GET', 'POST'])
@csrf_protect
def living_mizan(request):
    if not (request.user.is_authenticated and request.user.is_active and request.user.is_staff):
        return JsonResponse({'error': 'Staff review permission required.'}, status=403)
    if request.method == 'GET':
        return JsonResponse(catalogue())
    try:
        if request.content_type != 'application/json':
            return JsonResponse({'error': 'JSON request required.'}, status=415)
        if int(request.META.get('CONTENT_LENGTH') or 0) > MAX_BODY or len(request.body) > MAX_BODY:
            return JsonResponse({'error': 'Request too large.'}, status=413)
        data = json.loads(request.body)
        if not isinstance(data, dict) or set(data) - {'domain_code', 'demo', 'observations', 'situation', 'period', 'video_formula'}:
            raise ValueError('Unknown preview request fields.')
        video_formula = data.pop('video_formula', None)
        result = analyse(**data)
        if video_formula is not None:
            result['video_plan'] = build_video_plan(result, video_formula)
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError):
        # Do not echo raw user data or identifiers back in validation errors.
        return JsonResponse({'error': 'Invalid preview input or unsupported domain.'}, status=400)
    result['quran_reference_leads'] = [_published_passages(lead) for lead in result['quran_reference_leads']]
    return JsonResponse(result)
