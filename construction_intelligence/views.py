"""Session-authenticated project-control preview. No write to operational systems."""
from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, parser_classes, permission_classes, throttle_classes,
)
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from construction_intelligence.control import FORMULA_SHA, MAX_BYTES, digest, inspect
from construction_intelligence.models import ControlSnapshot, ControlReviewEvent
from gold_intelligence import access


class ConstructionThrottle(SimpleRateThrottle):
    scope = "construction_control_write"
    rate = "20/hour"

    def get_cache_key(self, request, view):
        if request.method != "POST" or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


def private(payload, status=200):
    response = Response(payload, status=status)
    response["Cache-Control"] = "private, no-store, max-age=0"
    response["Pragma"] = "no-cache"
    return response


def project_for(request, slug, permission):
    if not getattr(settings, "CONSTRUCTION_CONTROL_ENABLED", False):
        raise Http404
    return get_object_or_404(access.projects_for(request.user, permission), slug=slug)


def content_hash(payload, report):
    return digest({"payload": payload, "report": report})


def intact(snapshot):
    return (
        snapshot.content_sha256 == content_hash(snapshot.payload, snapshot.report)
        and snapshot.source_sha256 == snapshot.payload.get("source_sha256")
        and snapshot.formula_sha256 == snapshot.report.get("formula_sha256")
        and snapshot.report.get("snapshot_sha256") == digest(snapshot.payload)
    )


def review_state(snapshot):
    if not intact(snapshot):
        return "BLOCKED_INTEGRITY"
    if snapshot.formula_sha256 != FORMULA_SHA:
        return "BLOCKED_FORMULA_CHANGED"
    event = snapshot.review_events.first()
    if event is None:
        return "REPORTED_NOT_VERIFIED"
    if (event.content_sha256 != snapshot.content_sha256
            or not access.can(event.actor, snapshot.project, access.APPROVE)
            or event.actor_id == snapshot.created_by_id):
        return "BLOCKED_REVIEW"
    return {"attested": "INTERNAL_ATTESTED_NOT_INDEPENDENT", "rejected": "REJECTED",
            "revoked": "REVOKED"}.get(event.outcome, "BLOCKED_REVIEW")


def view_snapshot(snapshot, detail=False):
    state = review_state(snapshot)
    result = {"id": snapshot.pk, "created_at": snapshot.created_at.isoformat(),
              "source_sha256": snapshot.source_sha256, "formula_sha256": snapshot.formula_sha256,
              "content_sha256": snapshot.content_sha256, "review_state": state,
              "source_authentication": "NOT_VERIFIED", "publication_authorized": False,
              "execution_authorized": False, "independently_verified": False}
    if state.startswith("BLOCKED_INTEGRITY"):
        return result
    result["report"] = snapshot.report
    if detail:
        result["snapshot"] = snapshot.payload
    return result


@api_view(["GET", "POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
@throttle_classes([ConstructionThrottle])
def snapshots(request, project_slug):
    project = project_for(request, project_slug, access.ANALYSE if request.method == "POST" else access.READ)
    if request.method == "GET":
        try:
            page = int(request.query_params.get("page", "1"))
        except (ValueError, TypeError):
            return private({"detail": "Invalid page."}, 400)
        if not 1 <= page <= 200:
            return private({"detail": "Page must be between 1 and 200."}, 400)
        rows = ControlSnapshot.objects.filter(project=project).select_related("project")
        start = (page - 1) * 20
        selected = list(rows[start:start + 21])
        # History is bounded; full rows are only returned by detail.
        return private({"page": page, "results": [view_snapshot(row) for row in selected[:20]],
                        "has_more": len(selected) > 20})

    try:
        declared = int(request.META.get("CONTENT_LENGTH") or 0)
    except (ValueError, TypeError):
        return private({"detail": "Invalid content length."}, 400)
    if declared > MAX_BYTES + 8192:
        return private({"detail": "Request exceeds size limit."}, 413)
    if set(request.data.keys()) != {"file"} or len(request.FILES) != 1 or len(request.FILES.getlist("file")) != 1:
        return private({"detail": "Upload exactly one CSV field named file."}, 400)
    upload = request.FILES.get("file")
    if upload is None or upload.size > MAX_BYTES:
        return private({"detail": "File missing or exceeds size limit."}, 400)
    try:
        payload, report = inspect(upload.read(MAX_BYTES + 1))
    except ValueError as exc:
        return private({"detail": str(exc)}, 400)

    if not access.can(request.user, project, access.ANALYSE):
        raise Http404
    with transaction.atomic():
        row, created = ControlSnapshot.objects.get_or_create(
            project=project, source_sha256=payload["source_sha256"], formula_sha256=FORMULA_SHA,
            defaults={"created_by": request.user, "payload": payload, "report": report,
                      "content_sha256": content_hash(payload, report)},
        )
    return private({"created": created, "snapshot": view_snapshot(row, detail=True)}, 201 if created else 200)


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def snapshot_detail(request, project_slug, snapshot_id):
    project = project_for(request, project_slug, access.READ)
    row = get_object_or_404(ControlSnapshot.objects.select_related("project"), pk=snapshot_id, project=project)
    return private({"snapshot": view_snapshot(row, detail=True)})


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@parser_classes([JSONParser])
@throttle_classes([ConstructionThrottle])
def snapshot_review(request, project_slug, snapshot_id):
    project = project_for(request, project_slug, access.APPROVE)
    # Keep the contract narrow and bound the entire request before parsing.
    try:
        declared = int(request.META.get("CONTENT_LENGTH") or 0)
    except (ValueError, TypeError):
        return private({"detail": "Invalid content length."}, 400)
    if declared > 8192:
        return private({"detail": "Request exceeds size limit."}, 413)
    if not isinstance(request.data, dict) or set(request.data) != {"outcome", "reason"}:
        return private({"detail": "Exactly outcome and reason required."}, 400)
    outcome, reason = request.data["outcome"], request.data["reason"]
    if not isinstance(outcome, str) or outcome not in ("attested", "rejected", "revoked"):
        return private({"detail": "Invalid review outcome."}, 400)
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        return private({"detail": "Review reason required (max 500 characters)."}, 400)

    with transaction.atomic():
        row = get_object_or_404(ControlSnapshot.objects.select_for_update(), pk=snapshot_id, project=project)
        if not access.can(request.user, project, access.APPROVE):
            raise Http404
        if request.user.pk == row.created_by_id:
            return private({"detail": "Submitter cannot review own snapshot."}, 403)
        if not intact(row) or row.formula_sha256 != FORMULA_SHA:
            return private({"detail": "Snapshot integrity or formula version is not current."}, 409)
        event = ControlReviewEvent.objects.create(snapshot=row, actor=request.user, outcome=outcome,
                                                  reason=reason.strip(), content_sha256=row.content_sha256)
    return private({"review_id": event.pk, "snapshot": view_snapshot(row)}, 201)
