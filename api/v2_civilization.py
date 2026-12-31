"""Session-gated, read-only Civilization Studio research report.

The fixed synthetic case is intentionally not a general case execution or
publication API. No client observations, model execution, or database writes.
"""
from base64 import b64encode
from hashlib import sha256

from django.http import HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_safe
from django.views.decorators.vary import vary_on_cookie

from ecoiq_os.civilization_demo import run_demo
from ecoiq_os.civilization_report import render_html


def _can_review(user):
    return user.is_authenticated and user.is_active and user.is_staff


@never_cache
@vary_on_cookie
@require_GET
def civilization_demo(request):
    """Expose the same versioned report consumed by the offline Studio."""
    if not _can_review(request.user):
        return JsonResponse({"error": "Staff review permission required."}, status=403)
    return JsonResponse(run_demo(), json_dumps_params={"allow_nan": False})


@never_cache
@vary_on_cookie
@require_safe
def civilization_studio(request):
    """Render the existing interactive report; the same staff gate as API v2."""
    if not _can_review(request.user):
        response = HttpResponse(
            "Staff review permission required. Sign in via /login/.",
            content_type="text/plain; charset=utf-8", status=403,
        )
    else:
        # Local import avoids a cycle: the graph endpoint shares our staff gate.
        from api.v2_civilization_graph import research_graph

        report = run_demo()
        html = render_html(report, research_graph(report))
        # Only the known renderer's executable script is allowed. Embedded
        # JSON is inert and escaped by render_html. No network or framing.
        script = html.rsplit("<script>", 1)[1].split("</script>", 1)[0]
        digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
        response = HttpResponse(html, content_type="text/html; charset=utf-8")
        response["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'sha256-" + digest + "'; "
            "style-src 'unsafe-inline'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'none'"
        )
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
