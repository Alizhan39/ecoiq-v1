"""Staff-only opt-in research draft over the existing free-only AI service."""
from django.conf import settings
from django.views.decorators.cache import never_cache
from django.views.decorators.vary import vary_on_cookie
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from ai_gateway.exceptions import AIGatewayError
from ai_gateway.service import service
from ai_gateway.throttles import AIChatIPThrottle, AIChatUserThrottle
from ecoiq_os.civilization_demo import CASE_ID, run_demo
from ecoiq_os.hikmah_lab import build_prompt, draft_result, preview


class ActiveResearchStaff(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user.is_authenticated and user.is_active and user.is_staff)


@never_cache
@vary_on_cookie
@api_view(["GET", "POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([ActiveResearchStaff])
@throttle_classes([AIChatIPThrottle, AIChatUserThrottle])
def hikmah_lab(request):
    if request.method == "GET":
        return Response(preview(run_demo()))
    if (not isinstance(request.data, dict) or set(request.data) != {"case_id", "execute"}
            or request.data["case_id"] != CASE_ID or request.data["execute"] is not True):
        return Response({"error": "Explicit fixed-case execution required."}, status=400)
    if not getattr(settings, "AI_FREE_ONLY", False) or getattr(settings, "AI_ALLOW_PAID_MODELS", True):
        return Response({"error": "Free-only gateway policy required."}, status=503)
    report = run_demo()
    try:
        response = service.chat(
            user=request.user, message=build_prompt(report), language="en",
            context={"module": "civilization_hikmah"}, mode="deep",
        )
        return Response(draft_result(report, response))
    except AIGatewayError as exc:
        return Response(exc.to_payload(), status=exc.http_status)
    except ValueError:
        return Response({"error": "Model draft did not satisfy the research contract."}, status=502)
