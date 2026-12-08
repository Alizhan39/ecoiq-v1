"""Experimental multi-objective Mizan scenarios with explicit hard constraints."""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import version

import numpy as np

from ecoiq_os.scientific_lab import ResearchContext, array, pareto_front
from mizan.system_balance import MIZAN_DIMENSIONS


def optimize_mizan(context: ResearchContext, *, variable_names, lower, upper,
                   objectives, constraints, population=80, generations=100, seed=42):
    """NSGA-II for affine objectives and explicit affine inequalities.

    Each objective has coefficients, offset, direction, dimension and unit.
    Each constraint has coefficients, offset, limit, direction, source and unit.
    Coefficients must already represent compatible units. Caller verifies
    provenance and ensures the supplied bounds cover all relevant hard limits.
    """
    context.validate()
    lo,hi=array(lower,1),array(upper,1)
    n=len(lo)
    if not 1<=n<=32 or hi.shape!=lo.shape or np.any(lo>=hi):
        raise ValueError("Invalid decision variable bounds")
    if len(variable_names)!=n or any(not isinstance(v,str) or not v.strip() for v in variable_names) or len(set(variable_names))!=n:
        raise ValueError("Unique variable names required")
    if type(seed) is not int or not 0<=seed<2**32 or type(population) is not int or not 20<=population<=200 or type(generations) is not int or not 10<=generations<=300:
        raise ValueError("Invalid bounded search settings")
    if not 2<=len(objectives)<=8 or not 1<=len(constraints)<=32:
        raise ValueError("Explicit objectives and constraints required")

    def parse(item, directions):
        for key in ("name","unit","source"):
            if not isinstance(item.get(key),str) or not item[key].strip():
                raise ValueError("Explicit name, unit and source required")
        if item.get("dimension") not in MIZAN_DIMENSIONS or item.get("direction") not in directions:
            raise ValueError("Unknown dimension or direction")
        c=array(item["coefficients"],1)
        offset=float(array([item["offset"]],1)[0])
        if c.shape!=lo.shape:
            raise ValueError("Coefficient dimension mismatch")
        return c,offset

    oc,oo=[],[]
    for obj in objectives:
        c,o=parse(obj,("min","max"))
        oc.append(c)
        oo.append(o)
    gc,go,limits=[],[],[]
    for con in constraints:
        c,o=parse(con,("le","ge"))
        gc.append(c)
        go.append(o)
        limits.append(float(array([con["limit"]],1)[0]))
    if len({o["name"] for o in objectives})!=len(objectives) or len({c["name"] for c in constraints})!=len(constraints):
        raise ValueError("Duplicate objective or constraint")
    # A currently known Mizan constraint must not disappear from the scenario.
    required={c.key for c in context.case.mizan.constraints}
    supplied={c["name"] for c in constraints}
    if not required.issubset(supplied):
        raise ValueError("Missing existing Mizan constraint")
    for c in context.case.mizan.constraints:
        if next(item["source"] for item in constraints if item["name"]==c.key)!=c.source:
            raise ValueError("Existing Mizan constraint source mismatch")

    oc,oo,gc,go,limits=map(np.asarray,(oc,oo,gc,go,limits))
    osign=np.array([1 if o["direction"]=="min" else -1 for o in objectives])
    gsign=np.array([1 if c["direction"]=="le" else -1 for c in constraints])

    def values(x):
        return x@oc.T+oo
    def violations(x):
        return (x@gc.T+go-limits)*gsign

    from pymoo.core.problem import Problem
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.optimize import minimize

    class ScenarioProblem(Problem):
        def __init__(self):
            super().__init__(n_var=n,n_obj=len(objectives),n_ieq_constr=len(constraints),xl=lo,xu=hi)
        def _evaluate(self,x,out,*args,**kwargs):
            out["F"]=values(x)*osign
            out["G"]=violations(x)
            if not np.isfinite(out["F"]).all() or not np.isfinite(out["G"]).all():
                raise ValueError("Non-finite scenario")

    result=minimize(ScenarioProblem(),NSGA2(pop_size=population,eliminate_duplicates=True),
                    ("n_gen",generations),seed=seed,verbose=False)
    candidates=[]
    if result.X is not None:
        x=np.atleast_2d(np.asarray(result.X,dtype=float))
        f,g=values(x),violations(x)
        # Strict re-evaluation in original units; no soft penalty or tolerance
        # may make a violated hard constraint eligible.
        keep=np.isfinite(x).all(axis=1)&np.isfinite(f).all(axis=1)&np.isfinite(g).all(axis=1)
        keep&=(x>=lo).all(axis=1)&(x<=hi).all(axis=1)&(g<=0).all(axis=1)
        x,f,g=x[keep],f[keep],g[keep]
        if len(x):
            for i in pareto_front((f*osign).tolist()):
                candidates.append({"variables":dict(zip(variable_names,x[i].tolist())),
                    "objectives":dict(zip([o["name"] for o in objectives],f[i].tolist())),
                    "constraint_slack":dict(zip([c["name"] for c in constraints],(-g[i]).tolist())),
                    "requires_candidate_mizan_review":True})
    inputs={"variable_names":list(variable_names),"lower":lo.tolist(),"upper":hi.tolist(),
            "objectives":objectives,"constraints":constraints,"population":population,
            "generations":generations,"seed":seed}
    digest=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    return context.report("pymoo_nsga2",{
        "status":"FEASIBLE_APPROXIMATE_FRONT" if candidates else "NO_VERIFIED_FEASIBLE_CANDIDATE",
        "candidates":candidates,"candidate_count":len(candidates),
        "objective_definitions":objectives,"constraint_definitions":constraints,
        "input_sha256":digest,"seed":seed,"population":population,"generations":generations,
        "pymoo_version":version("pymoo"),"global_optimality_proven":False,
        "single_mizan_score":None,"selected_candidate":None,
        "limitations":["Affine scenario model only","Search is approximate",
                       "No infeasibility proof when no candidate is found",
                       "Caller must independently verify constraints and source lineage"]})
