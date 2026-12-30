"""Session-gated, read-only Civilization Studio research report.

The fixed synthetic case is intentionally not a general case execution or
publication API. No client observations, model execution, or database writes.
"""
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_cookie

from ecoiq_os.civilization_demo import run_demo


@never_cache
@vary_on_cookie
@require_GET
def civilization_demo(request):
    """Expose the same versioned report consumed by the offline Studio."""
    if not (request.user.is_authenticated and request.user.is_active and request.user.is_staff):
        return JsonResponse({"error": "Staff review permission required."}, status=403)
    return JsonResponse(run_demo(), json_dumps_params={"allow_nan": False})
