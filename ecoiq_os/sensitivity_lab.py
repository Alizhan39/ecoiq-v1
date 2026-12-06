"""Global sensitivity of explicit scenario models; not causal identification."""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import version

import numpy as np
from ecoiq_os.scientific_lab import ResearchContext, array


def analyze_sensitivity(context: ResearchContext, *, parameters, linear, quadratic,
                        offset, output_unit, model_source, method="sobol",
                        samples=512, seed=42):
    """Independent uniform inputs; affine/quadratic response in original units.

    f(x) = offset + linear @ x + 0.5 * x @ quadratic @ x.
    No arbitrary executable expression or external callback is accepted.
    Morris samples is the trajectory count; Sobol samples is base N.
    """
    context.validate()
    if method not in ("sobol","morris"):
        raise ValueError("Unknown sensitivity method")
    if type(seed) is not int or not 0<=seed<2**32:
        raise ValueError("Explicit bounded seed required")
    if type(samples) is not int or not 32<=samples<=2048:
        raise ValueError("Invalid sample size")
    if method=="sobol" and samples & (samples-1):
        raise ValueError("Sobol base sample count must be a power of two")
    if not 2<=len(parameters)<=16:
        raise ValueError("Expected 2 to 16 parameters")
    if any(not isinstance(v,str) or not v.strip() for v in (output_unit,model_source)):
        raise ValueError("Output unit and model source required")
    names,bounds=[],[]
    for item in parameters:
        for k in ("name","unit","source"):
            if not isinstance(item.get(k),str) or not item[k].strip():
                raise ValueError("Parameter name, unit and source required")
        lo,hi=array([item["lower"],item["upper"]],1)
        if not lo<hi:
            raise ValueError("Invalid independent uniform parameter bounds")
        names.append(item["name"])
        bounds.append([float(lo),float(hi)])
    if len(set(names))!=len(names):
        raise ValueError("Duplicate parameter")
    d=len(names)
    c,q=array(linear,1),array(quadratic,2)
    o=float(array([offset],1)[0])
    if c.shape!=(d,) or q.shape!=(d,d) or not np.allclose(q,q.T,rtol=1e-12,atol=1e-12):
        raise ValueError("Invalid response coefficients")
    if np.max(np.abs(bounds))>1e12 or np.max(np.abs(c))>1e12 or np.max(np.abs(q))>1e12 or abs(o)>1e12:
        raise ValueError("Numerical magnitude exceeds limit")
    problem={"num_vars":d,"names":names,"bounds":bounds}
    if method=="sobol":
        from SALib.sample import sobol as sampler
        from SALib.analyze import sobol as analyzer
        x=sampler.sample(problem,samples,calc_second_order=False,seed=seed)
    else:
        from SALib.sample import morris as sampler
        from SALib.analyze import morris as analyzer
        x=sampler.sample(problem,samples,num_levels=4,seed=seed)
    y=o+x@c+0.5*np.einsum("bi,ij,bj->b",x,q,x)
    if not np.isfinite(y).all():
        raise ValueError("Non-finite model response")
    if float(np.ptp(y))==0:
        return context.report("salib_"+method,{"status":"CONSTANT_OUTPUT",
            "indices":None,"evaluations":len(y),"output_unit":output_unit,
            "evidence_promotion_authorized":False})
    if method=="sobol":
        # SALib 1.x treats seed=0 as false; use an explicit nonzero bootstrap seed.
        stats=analyzer.analyze(problem,y,calc_second_order=False,num_resamples=100,
                               conf_level=.95,seed=seed or 1,print_to_console=False)
        keys=("S1","ST","S1_conf","ST_conf")
    else:
        stats=analyzer.analyze(problem,x,y,num_levels=4,num_resamples=100,
                               conf_level=.95,seed=seed,print_to_console=False)
        keys=("mu","mu_star","sigma","mu_star_conf")
    # Non-finite estimates remain unknown rather than silently becoming zero.
    def clean(v):
        return float(v) if np.isfinite(v) else None
    rows=[{"parameter":name,**{k:clean(stats[k][i]) for k in keys}}
          for i,name in enumerate(names)]
    inputs={"parameters":parameters,"linear":c.tolist(),"quadratic":q.tolist(),
            "offset":o,"output_unit":output_unit,"model_source":model_source,
            "method":method,"samples":samples,"seed":seed}
    digest=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False,
                                      separators=(",",":")).encode()).hexdigest()
    return context.report("salib_"+method,{
        "status":"EXPERIMENTAL_MODEL_SENSITIVITY","indices":rows,
        "input_sha256":digest,"inputs":inputs,"salib_version":version("SALib"),
        "evaluations":len(y),"output_mean":float(np.mean(y)),
        "output_quantiles":np.quantile(y,[.05,.5,.95]).tolist(),
        "confidence_level":.95,"bootstrap_resamples":100,
        "distribution":"independent_uniform","second_order_indices":False,
        "evidence_promotion_authorized":False,
        "limitations":["Sensitivity is conditional on model and ranges",
                       "Correlated inputs not supported","Not a causal estimate",
                       "Output quantiles are not confidence intervals",
                       "No automatic Mizan assessment or implementation"]})
