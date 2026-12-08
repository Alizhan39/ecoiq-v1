"""Local MLflow experiment and candidate registry; no deployment authority."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from ecoiq_os.scientific_lab import ResearchContext

_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,79}")
_DIGEST = re.compile(r"[0-9a-f]{64}")


def _canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False,
                      separators=(",", ":"), ensure_ascii=False)


def _name(value):
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise ValueError("Invalid registry identifier")
    return value


def _digest(value):
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        raise ValueError("Explicit SHA-256 required")
    return value


def _client(root):
    """Trusted administrator-provided private directory; never accept a remote URI."""
    from mlflow.tracking import MlflowClient
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Private existing registry directory required")
    db = root / "tracking.sqlite"
    artifacts = root / "artifacts"
    if db.is_symlink() or artifacts.is_symlink():
        raise ValueError("Registry paths must not be symlinks")
    artifacts.mkdir(mode=0o700, exist_ok=True)
    uri = "sqlite:///" + str(db)
    return MlflowClient(tracking_uri=uri, registry_uri=uri), artifacts.as_uri()


def record_experiment(context: ResearchContext, *, root, experiment, algorithm,
                      algorithm_version, dataset_sha256, evaluation_sha256,
                      code_sha256, seed, metrics, metric_units, parameters,
                      report, model_parameters=None):
    """Record bounded numerical research metadata and optional inert JSON weights.

    This adapter does not verify source lineage, code digests or metric accuracy.
    Trusted caller must perform project access checks and remove private data.
    No pickled objects, executable artifacts, external URI or production alias.
    """
    context.validate()
    experiment, algorithm = _name(experiment), _name(algorithm)
    for d in (dataset_sha256, evaluation_sha256, code_sha256):
        _digest(d)
    if not isinstance(algorithm_version, str) or not 1 <= len(algorithm_version) <= 120:
        raise ValueError("Explicit algorithm version required")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Invalid seed")
    if not isinstance(metrics, dict) or not 1 <= len(metrics) <= 32 or set(metrics) != set(metric_units):
        raise ValueError("Metrics and units must match")
    clean = {}
    for key, val in metrics.items():
        _name(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
            raise ValueError("Metrics must be finite numbers")
        if not isinstance(metric_units[key], str) or not 1 <= len(metric_units[key]) <= 120:
            raise ValueError("Explicit metric unit required")
        clean[key] = float(val)
    if not isinstance(parameters, dict) or len(parameters) > 64:
        raise ValueError("Invalid parameters")
    for key, val in parameters.items():
        _name(key)
        if type(val) not in (str, int, float, bool) or len(str(val)) > 200 or (type(val) is float and not math.isfinite(val)):
            raise ValueError("Bounded scalar parameters only")
    if not isinstance(report, dict) or report.get("case_id") != context.case.case_id:
        raise ValueError("Research report must match case")
    if report.get("publication_authorized") is not False or report.get("implementation_authorized") is not False:
        raise ValueError("Only unapproved experimental reports allowed")
    if report.get("requires_human_review") is not True:
        raise ValueError("Human review must remain mandatory")
    if model_parameters is not None:
        if not isinstance(model_parameters, dict) or not 1 <= len(model_parameters) <= 64:
            raise ValueError("Expected named numeric parameter arrays")
        from ecoiq_os.scientific_lab import array
        model_parameters = {_name(k): array(v).tolist() for k,v in model_parameters.items()}
    manifest = {
        "schema_version":1,"case_id":context.case.case_id,"experiment":experiment,
        "algorithm":algorithm,"algorithm_version":algorithm_version,
        "dataset_sha256":dataset_sha256,"evaluation_sha256":evaluation_sha256,
        "code_sha256":code_sha256,"seed":seed,"metrics":clean,
        "metric_units":metric_units,"parameters":parameters,"report":report,
        "model_parameters":model_parameters,"evidence_refs":list(context.evidence_refs),
        "assumptions":list(context.assumptions),"publication_authorized":False,
        "implementation_authorized":False,"requires_human_review":True}
    encoded = _canonical(manifest).encode("utf-8")
    if len(encoded)>2_000_000:
        raise ValueError("Manifest exceeds bounded storage size")
    fingerprint=hashlib.sha256(encoded).hexdigest()
    client, artifacts = _client(root)
    exp=client.get_experiment_by_name(experiment)
    eid=exp.experiment_id if exp else client.create_experiment(experiment, artifact_location=artifacts+"/"+experiment)
    run=client.create_run(eid,tags={
        "ecoiq.status":"EXPERIMENTAL_ONLY","ecoiq.case_id":str(context.case.case_id),
        "ecoiq.dataset":dataset_sha256,"ecoiq.evaluation":evaluation_sha256,
        "ecoiq.code":code_sha256,"ecoiq.algorithm":algorithm,
        "ecoiq.manifest_sha256":fingerprint})
    rid=run.info.run_id
    try:
        for key,value in clean.items():
            client.log_metric(rid,key,value)
        client.log_param(rid,"ecoiq.seed",seed)
        client.log_param(rid,"ecoiq.algorithm_version",algorithm_version)
        for key,value in parameters.items():
            client.log_param(rid,"input."+key,str(value))
        client.log_text(rid,encoded.decode("utf-8"),"research/manifest.json")
        candidate=None
        if model_parameters is not None:
            registry_name=experiment+"."+algorithm
            if not any(m.name==registry_name for m in client.search_registered_models(filter_string="name = '"+registry_name+"'")):
                client.create_registered_model(registry_name)
            mv=client.create_model_version(registry_name,
                source=run.info.artifact_uri+"/research/manifest.json",run_id=rid,
                tags={"ecoiq.status":"EXPERIMENTAL_ONLY","ecoiq.format":"inert_json_manifest"})
            candidate={"name":registry_name,"version":str(mv.version),"format":"inert_json_manifest"}
        client.set_terminated(rid,status="FINISHED")
    except Exception:
        client.set_terminated(rid,status="FAILED")
        raise
    return {"run_id":rid,"manifest_sha256":fingerprint,"candidate":candidate,
            "status":"EXPERIMENTAL_ONLY","publication_authorized":False,
            "implementation_authorized":False,"requires_human_review":True}


def compare_runs(context: ResearchContext, *, root, experiment, dataset_sha256,
                 evaluation_sha256, metric, unit, direction, limit=100):
    """Comparable finite metrics only; does not select or promote a model."""
    context.validate()
    experiment,metric=_name(experiment),_name(metric)
    _digest(dataset_sha256)
    _digest(evaluation_sha256)
    if direction not in ("min","max") or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid comparison settings")
    if not isinstance(unit,str) or not unit.strip():
        raise ValueError("Explicit metric unit required")
    client,_=_client(root)
    exp=client.get_experiment_by_name(experiment)
    if not exp:
        return {"runs":[],"selected_model":None,"truncated":False}
    runs=client.search_runs([exp.experiment_id],max_results=limit+1,
        filter_string="attributes.status = 'FINISHED' AND tags.`ecoiq.dataset` = '"+dataset_sha256+
        "' AND tags.`ecoiq.evaluation` = '"+evaluation_sha256+"'")
    rows=[]
    # MLflow artifact download is restricted to the private local registry.
    import tempfile
    for run in runs[:limit]:
        if run.data.tags.get("ecoiq.case_id")!=str(context.case.case_id):
            continue
        if run.data.tags.get("ecoiq.status")!="EXPERIMENTAL_ONLY":
            continue
        if metric not in run.data.metrics:
            continue
        with tempfile.TemporaryDirectory() as dest:
            p=Path(client.download_artifacts(run.info.run_id,"research/manifest.json",dest))
            if p.stat().st_size>2_000_000:
                raise ValueError("Oversized manifest")
            raw=p.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=run.data.tags.get("ecoiq.manifest_sha256"):
                raise ValueError("Manifest integrity mismatch")
            manifest=json.loads(raw)
        if manifest["metric_units"].get(metric)!=unit:
            continue
        value=run.data.metrics[metric]
        if not math.isfinite(value) or manifest["metrics"].get(metric)!=value:
            raise ValueError("Metric integrity mismatch")
        rows.append({"run_id":run.info.run_id,"algorithm":manifest["algorithm"],
                     "algorithm_version":manifest["algorithm_version"],"value":value})
    rows.sort(key=lambda row:row["value"],reverse=direction=="max")
    return {"runs":rows,"metric":metric,"unit":unit,"direction":direction,
            "truncated":len(runs)>limit,"selected_model":None,
            "publication_authorized":False,"implementation_authorized":False,
            "requires_human_review":True}
