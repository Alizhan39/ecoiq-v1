"""Private historical candidate calculations, never independently verified KPIs."""
from dataclasses import asdict
from decimal import localcontext, Context, ROUND_HALF_EVEN
from hashlib import sha256
from pathlib import Path
from django.db import transaction
from django.http import Http404
from api.models import ProcessAnalysisRun, ProcessKPICalculationSnapshot
from api.process_kpi_measurement_reviews import _claim, fingerprint, review_status
from api.process_kpi_measurement_claims import _spec_digest
from ecoiq_os import formula_registry as registry
from ecoiq_os.research_contract import digest
from gold_intelligence import access

VERSION = "snapshot_v1"


def evaluator_hash():
    return sha256(Path(registry.__file__).read_bytes()).hexdigest()


def _calculate(spec, inputs):
    observations = {r["input"]: registry.Observation(
        value=r["value"], unit=r["unit"], period=r["period"],
        source_ref=f'claim:{r["claim_id"]}') for r in inputs}
    with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)):
        return registry.calculate_formula(spec, observations)


@transaction.atomic
def create_snapshot(*, user, project, run_id, formula_key, claim_ids, supersedes_id=None):
    access.require(user, project, access.ANALYSE)
    analysis = ProcessAnalysisRun.objects.select_for_update().filter(
        pk=run_id, project=project).first()
    if analysis is None:
        raise Http404
    spec = registry.FORMULAS_BY_KEY.get(formula_key)
    if (spec is None or not isinstance(claim_ids, (tuple,list))
            or len(claim_ids)!=len(spec.inputs)
            or any(type(i) is not int or i<=0 for i in claim_ids)
            or len(set(claim_ids))!=len(claim_ids)):
        raise ValueError("Exact unique formula input claims required")
    previous = None
    if supersedes_id is not None:
        previous = ProcessKPICalculationSnapshot.objects.select_for_update().filter(
            pk=supersedes_id,analysis=analysis).first()
        if previous is None:
            raise Http404
        _accessible(user,project,previous)
        if previous.payload["formula"]["key"]!=formula_key or hasattr(previous,"correction"):
            raise ValueError("Correction must supersede latest same formula snapshot")
    rows=[]
    for pk in sorted(claim_ids):
        claim=_claim(user,project,pk,access.ANALYSE,lock=True)
        if (claim.analysis_id!=analysis.pk or claim.formula_key!=formula_key
                or claim.formula_spec_sha256!=_spec_digest(spec)
                or claim.period!=analysis.period):
            raise ValueError("Claim does not match analysis and formula version")
        state=review_status(user=user,project=project,claim_id=pk)
        event=claim.measurement_review_events.first()
        rows.append({"claim_id":pk,"claim_sha256":fingerprint(claim),
            "input":claim.input_key,"value":format(claim.value_decimal,"f"),
            "unit":claim.unit,"period":claim.period,"source_id":claim.evidence_id,
            "source_sha256":claim.source_chunk_sha256,"review_status":state["status"],
            "review_event":None if event is None else {
                "id":event.pk,"actor_id":event.actor_id,"outcome":event.outcome,
                "claim_sha256":event.claim_sha256,"quote_sha256":event.quote_sha256,
                "created_at":event.created_at.isoformat(),"expires_at":event.expires_at.isoformat()}})
    if {r["input"] for r in rows}!={i.key for i in spec.inputs}:
        raise ValueError("Missing or duplicate canonical input")
    rows.sort(key=lambda r:r["input"])
    blockers=sorted({r["review_status"] for r in rows if r["review_status"]!="INDEPENDENTLY_VERIFIED"})
    # Candidate arithmetic only; do not calculate at all on unusable evidence.
    result=None if "BLOCKED" in blockers else _calculate(spec,rows)
    payload={"schema":VERSION,"analysis_id":analysis.pk,"project_id":project.pk,
             "actor_id":user.pk,"supersedes_id":supersedes_id,
             "formula":asdict(spec),"formula_sha256":_spec_digest(spec),
             "evaluator_sha256":evaluator_hash(),"decimal_context":"28_HALF_EVEN",
             "inputs":rows,"blockers":blockers,"result":result,
             "independently_verified":False,"publication_authorized":False,
             "implementation_authorized":False}
    # JSONField round trip normalizes tuples to lists; hash canonical JSON.
    return ProcessKPICalculationSnapshot.objects.create(
        analysis=analysis,actor=user,supersedes=previous,payload=payload,
        payload_sha256=digest(payload))


def _accessible(user,project,snapshot):
    access.require(user,project,access.READ)
    payload=snapshot.payload
    if (digest(payload)!=snapshot.payload_sha256 or payload["project_id"]!=project.pk
            or payload["analysis_id"]!=snapshot.analysis_id
            or payload["actor_id"]!=snapshot.actor_id
            or payload["supersedes_id"]!=snapshot.supersedes_id):
        raise ValueError("Snapshot integrity mismatch")
    for row in payload["inputs"]:
        claim=_claim(user,project,row["claim_id"],access.READ)
        if claim.analysis_id!=snapshot.analysis_id or fingerprint(claim)!=row["claim_sha256"]:
            raise ValueError("Historical claim integrity mismatch")
    return payload


def replay_snapshot(*, user, project, snapshot_id):
    access.require(user,project,access.READ)
    snapshot=ProcessKPICalculationSnapshot.objects.filter(
        pk=snapshot_id,analysis__project=project).first()
    if snapshot is None:
        raise Http404
    p=_accessible(user,project,snapshot)
    if p["schema"]!=VERSION or p["evaluator_sha256"]!=evaluator_hash():
        return {"status":"ARCHIVED_EVALUATOR_REQUIRED","matches":None}
    if p["result"] is None:
        return {"status":"ORIGINAL_CALCULATION_BLOCKED","matches":None}
    fields=dict(p["formula"])
    fields["inputs"]=tuple(registry.InputSpec(**i) for i in fields["inputs"])
    spec=registry.FormulaSpec(**fields)
    if _spec_digest(spec)!=p["formula_sha256"]:
        raise ValueError("Formula integrity mismatch")
    actual=_calculate(spec,p["inputs"])
    return {"status":"HISTORICAL_CANDIDATE_REPLAY","matches":actual==p["result"],
            "result":actual,"current_review_status":[review_status(
                user=user,project=project,claim_id=r["claim_id"]) for r in p["inputs"]],
            "independently_verified":False,"publication_authorized":False,
            "implementation_authorized":False}
