"""Bounded local Ray CPU scenario batches, not a remote cluster controller."""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import version
from time import perf_counter

import numpy as np

from ecoiq_os.scientific_lab import ResearchContext, array


def _evaluate_batch(batch):
    """Fixed numerical workload; never accepts arbitrary executable callbacks."""
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        result=[]
        for index, point, linear, curvature in batch:
            x,c,q=map(np.asarray,(point,linear,curvature))
            value=float(c@x+0.5*x@q@x)
            if not np.isfinite(value):
                raise ValueError("Non-finite scenario")
            result.append((index,value))
        return result


def evaluate_scenarios(context: ResearchContext, *, points, linear, curvature,
                       output_unit, model_source, workers=2, batch_size=32,
                       timeout_seconds=120, backend="ray"):
    """Parallel quadratic scenario evaluation, ordered results and serial parity.

    Runs in a dedicated trusted offline process. Never attaches to external
    clusters, accepts arbitrary code or provisions cloud resources.
    """
    context.validate()
    x,c,q=array(points,2),array(linear,1),array(curvature,2)
    n,d=x.shape
    if not 1<=n<=4096 or not 1<=d<=32 or c.shape!=(d,) or q.shape!=(d,d):
        raise ValueError("Invalid scenario dimensions")
    if not np.allclose(q,q.T,rtol=1e-12,atol=1e-12):
        raise ValueError("Symmetric curvature required")
    if any(not isinstance(v,str) or not v.strip() for v in (output_unit,model_source)):
        raise ValueError("Explicit output unit and source required")
    for value,lo,hi in ((workers,1,4),(batch_size,8,128),(timeout_seconds,10,300)):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError("Invalid resource or timeout limit")
    if backend not in ("ray","serial"):
        raise ValueError("Unknown backend")
    if max(np.max(np.abs(x)),np.max(np.abs(c)),np.max(np.abs(q)))>1e12:
        raise ValueError("Numerical magnitude exceeds limit")
    rows=[(i,p,c.tolist(),q.tolist()) for i,p in enumerate(x.tolist())]
    batches=[rows[i:i+batch_size] for i in range(0,n,batch_size)]
    start=perf_counter()
    expected=[r for b in batches for r in _evaluate_batch(b)]
    serial_seconds=perf_counter()-start
    startup_seconds=None
    execution_seconds=None
    ray_version=None
    if backend=="ray":
        import ray
        if ray.is_initialized():
            raise RuntimeError("Dedicated process required; existing Ray runtime rejected")
        refs=[]
        try:
            start=perf_counter()
            ray.init(address="local",num_cpus=workers,num_gpus=0,
                     include_dashboard=False,log_to_driver=False,
                     object_store_memory=96*1024*1024)
            startup_seconds=perf_counter()-start
            remote=ray.remote(num_cpus=1,num_gpus=0,max_retries=0)(_evaluate_batch)
            start=perf_counter()
            # At most one wave of tasks is outstanding at any time.
            actual=[]
            deadline=start+timeout_seconds
            for i in range(0,len(batches),workers):
                remaining=deadline-perf_counter()
                if remaining<=0:
                    raise TimeoutError("Scenario deadline exceeded")
                refs=[remote.remote(b) for b in batches[i:i+workers]]
                actual.extend(r for result in ray.get(refs,timeout=remaining) for r in result)
                refs=[]
            execution_seconds=perf_counter()-start
            ray_version=version("ray")
        finally:
            for ref in refs:
                try:
                    ray.cancel(ref,force=True)
                except Exception:
                    pass
            ray.shutdown()
    else:
        actual=expected
        execution_seconds=serial_seconds
    actual=sorted(actual,key=lambda r:r[0])
    if [i for i,_ in actual]!=list(range(n)):
        raise ValueError("Missing or duplicate scenario result")
    values=np.asarray([v for _,v in actual])
    if not np.isfinite(values).all() or not np.allclose(values,[v for _,v in expected],rtol=1e-10,atol=1e-10):
        raise ValueError("Parallel numerical parity failed")
    inputs={"points":x.tolist(),"linear":c.tolist(),"curvature":q.tolist(),
            "output_unit":output_unit,"model_source":model_source}
    digest=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False,
                                     separators=(",",":")).encode()).hexdigest()
    return context.report("ray_quadratic_batch",{
        "status":"EXPERIMENTAL_SCENARIO_BATCH","input_sha256":digest,
        "values":values.tolist(),"output_unit":output_unit,"model_source":model_source,
        "scenario_count":n,"backend":backend,"workers":workers if backend=="ray" else 1,
        "batch_size":batch_size,"tasks":len(batches) if backend=="ray" else 0,
        "gpu_count":0,"ray_version":ray_version,
        "serial_seconds":serial_seconds,"startup_seconds":startup_seconds,
        "execution_seconds":execution_seconds,"serial_parity_verified":True,
        "limitations":["Local CPU Ray only","No remote cluster or GPU provisioning",
                       "Timeout covers submitted batch execution, not runtime startup",
                       "No model training or arbitrary distributed workload",
                       "Timing is workload-specific; no speedup guarantee"],
        "requires_candidate_mizan_review":True})
