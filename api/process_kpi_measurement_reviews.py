"""Internal reviewer attestations. No automatic independent verification."""
from hashlib import sha256
import re
from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from api.models import ProcessKPIMeasurementClaim, ProcessKPIMeasurementReviewEvent
from api.process_kpi_measurement_claims import _spec_digest
from ecoiq_os.formula_registry import FORMULAS_BY_KEY
from ecoiq_os.research_contract import digest
from evidence_memory.services.retrieval_policy import is_disputed, is_record_accessible
from gold_intelligence import access


def _claim(user, project, claim_id, permission, *, lock=False):
    access.require(user, project, permission)
    qs = ProcessKPIMeasurementClaim.objects.filter(pk=claim_id, project=project,
        analysis__project=project, evidence__project=project)
    if lock:
        qs = qs.select_for_update()
    row = qs.first()
    if row is None or not is_record_accessible(row.evidence, project, user):
        raise Http404
    return row


def fingerprint(claim):
    return digest({"claim":claim.pk,"project":claim.project_id,"analysis":claim.analysis_id,
        "source":claim.evidence_id,"actor":claim.created_by_id,
        "formula":claim.formula_key,"input":claim.input_key,
        "value":format(claim.value_decimal,"f"),"unit":claim.unit,"period":claim.period,
        "source_sha256":claim.source_chunk_sha256,"formula_sha256":claim.formula_spec_sha256})


def _source_current(claim):
    source = claim.evidence
    spec = FORMULAS_BY_KEY.get(claim.formula_key)
    return bool(spec and _spec_digest(spec)==claim.formula_spec_sha256
        and claim.analysis.period==claim.period
        and any(i.key==claim.input_key and i.unit==claim.unit for i in spec.inputs)
        and not source.is_demo and not source.is_expired and not is_disputed(source)
        and source.verification_status=="verified" and source.review_tier=="independently_verified"
        and source.reviewer_id is not None
        and (source.source_reference.strip() or source.source_url.strip())
        and source.integrity_reference==claim.source_chunk_sha256
        and sha256(source.text_chunk.encode("utf-8")).hexdigest()==claim.source_chunk_sha256)


@transaction.atomic
def record_review(*, user, project, claim_id, outcome, qualification_reference,
                  conflict_disclosure, expires_at, quote_start=None, quote_end=None,
                  quoted_value=None, quoted_unit=None, quoted_period=None):
    claim = _claim(user,project,claim_id,access.APPROVE,lock=True)
    if user.pk==claim.created_by_id:
        raise PermissionDenied("Submitter cannot review own claim")
    if outcome not in ("attested","rejected","revoked"):
        raise ValueError("Unknown review outcome")
    for value,cap in ((qualification_reference,200),(conflict_disclosure,500)):
        if not isinstance(value,str) or not value.strip() or len(value)>cap:
            raise ValueError("Qualification and conflict disclosure required")
    now=timezone.now()
    if not timezone.is_aware(expires_at) or not now<expires_at<=now+timedelta(days=365):
        raise ValueError("Explicit bounded review expiry required")
    quote_hash=""
    if outcome=="attested":
        if not _source_current(claim):
            raise ValueError("Source or formula no longer current")
        if (type(quote_start) is not int or type(quote_end) is not int
                or not 0<=quote_start<quote_end<=len(claim.evidence.text_chunk)
                or quote_end-quote_start>2000):
            raise ValueError("Exact bounded source passage required")
        passage=claim.evidence.text_chunk[quote_start:quote_end]
        if (not isinstance(quoted_value,str) or len(quoted_value)>80
                or not quoted_value or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", quoted_value)
                or not re.search(r"(?<![\w.,+\-])" + re.escape(quoted_value) + r"(?![\w.,+\-])", passage)
                or quoted_unit!=claim.unit
                or quoted_period!=claim.period
                or not re.search(r"(?<!\w)" + re.escape(quoted_unit) + r"(?!\w)", passage)
                or not re.search(r"(?<![\w-])" + re.escape(quoted_period) + r"(?![\w-])", passage)):
            raise ValueError("Exact value, unit and period passage required")
        from ecoiq_os.formula_registry import Observation
        obs=Observation(value=quoted_value,unit=quoted_unit,period=quoted_period,
                        source_ref="review")
        if Decimal(obs.value)!=claim.value_decimal:
            raise ValueError("Reported and quoted values differ")
        quote_hash=sha256(passage.encode("utf-8")).hexdigest()
    elif quote_start is not None or quote_end is not None:
        raise ValueError("No quote required for rejection or revocation")
    return ProcessKPIMeasurementReviewEvent.objects.create(claim=claim,actor=user,
        outcome=outcome,claim_sha256=fingerprint(claim),quote_sha256=quote_hash,
        quote_start=quote_start,quote_end=quote_end,qualification_reference=qualification_reference,
        conflict_disclosure=conflict_disclosure,expires_at=expires_at)


def review_status(*, user, project, claim_id):
    claim=_claim(user,project,claim_id,access.READ)
    event=claim.measurement_review_events.first()
    status="REPORTED_NOT_VERIFIED"
    if not _source_current(claim):
        status="BLOCKED"
    elif event is not None:
        if (event.outcome!="attested" or event.expires_at<=timezone.now()
                or event.claim_sha256!=fingerprint(claim)
                or not access.can(event.actor,project,access.APPROVE)
                or not is_record_accessible(claim.evidence,project,event.actor)):
            status="BLOCKED"
        else:
            status="HUMAN_ATTESTED_PENDING_INDEPENDENCE"
    return {"claim_id":claim.pk,"status":status,"independently_verified":False,
            "publication_authorized":False,"calculation_authorized":False}
