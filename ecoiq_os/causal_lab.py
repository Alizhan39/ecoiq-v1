"""Exploratory causal estimates. No automatic evidence promotion or policy writes."""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import version

import networkx as nx
import numpy as np

from ecoiq_os.scientific_lab import ResearchContext, array
from ecoiq_os.evidence import UNTESTED


def estimate_effect(context: ResearchContext, *, treatment, outcome, controls,
                    control_names, edges, outcome_unit, population, period,
                    seed=42, placebo_repeats=20):
    """Binary treatment ATE under a user-specified observed-confounder DAG.

    Only independent rows are supported. The caller must establish temporal
    ordering, no interference, exchangeability, consistency and sampling design.
    This is a restricted backdoor design, not automatic causal discovery.
    """
    # Causal research must be possible before the intervention gate opens.
    # Never use ResearchContext.report(), which requires causal support already.
    from ecoiq_os.kernel import evaluate_case, REPAIR_FLOW_GRAPH
    decision = evaluate_case(context.case)
    if decision.next_stage == REPAIR_FLOW_GRAPH:
        raise ValueError("Invalid case graph")
    if not context.evidence_refs or not context.assumptions or any(
        not isinstance(v,str) or not v.strip()
        for v in context.evidence_refs + context.assumptions
    ):
        raise ValueError("Evidence references and assumptions required")
    if any(not isinstance(v,str) or not v.strip() for v in (outcome_unit,population,period)):
        raise ValueError("Outcome unit, population and period required")
    if type(seed) is not int or not 0<=seed<2**32 or type(placebo_repeats) is not int or not 10<=placebo_repeats<=100:
        raise ValueError("Invalid reproducibility settings")
    t,y,z=array(treatment,1),array(outcome,1),array(controls,2)
    n,d=z.shape
    if not 100<=n<=5000 or not 1<=d<=12 or len(t)!=n or len(y)!=n:
        raise ValueError("Invalid bounded sample")
    if not np.isin(t,[0,1]).all() or min(np.sum(t==0),np.sum(t==1))<30:
        raise ValueError("Binary treatment requires at least 30 rows per arm")
    if len(control_names)!=d or any(not isinstance(s,str) or not s.isidentifier() or not s.isascii() for s in control_names):
        raise ValueError("Valid unique ASCII control names required")
    names=list(control_names)
    if len(set(names))!=d or {"T","Y"} & set(names):
        raise ValueError("Reserved or duplicate control name")
    # Intentionally restricted to direct, pre-treatment common causes.
    expected={("T","Y")} | {(s,target) for s in names for target in ("T","Y")}
    graph=nx.DiGraph()
    graph.add_nodes_from(["T","Y",*names])
    graph.add_edges_from(edges)
    if set(graph.nodes)!=set(["T","Y",*names]) or not nx.is_directed_acyclic_graph(graph) or set(graph.edges)!=expected:
        raise ValueError("Only explicit direct common-cause backdoor DAG supported")
    if np.max(np.abs(y))>1e12 or np.max(np.abs(z))>1e12:
        raise ValueError("Numerical magnitude exceeds bounds")
    scale=z.std(axis=0)
    if np.any(scale<1e-12):
        raise ValueError("Constant control")
    zn=(z-z.mean(axis=0))/scale
    design=np.column_stack([np.ones(n),t,zn])
    if np.linalg.matrix_rank(design)!=d+2:
        raise ValueError("Rank deficient design")

    import pandas as pd
    from dowhy import CausalModel
    from econml.dml import LinearDML
    from sklearn.linear_model import LogisticRegression, LinearRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict

    ti=t.astype(int)
    folds=list(StratifiedKFold(n_splits=3,shuffle=True,random_state=seed).split(zn,ti))
    propensity=cross_val_predict(LogisticRegression(max_iter=500),zn,ti,
                                 cv=folds,method="predict_proba")[:,1]
    overlap=float(np.mean((propensity>=.05)&(propensity<=.95)))
    if overlap<.95:
        raise ValueError("Insufficient estimated propensity overlap")
    frame=pd.DataFrame(zn,columns=names)
    frame["T"],frame["Y"]=ti,y
    dot="digraph { "+" ".join(f'"{a}" -> "{b}";' for a,b in sorted(expected))+" }"
    model=CausalModel(data=frame,treatment="T",outcome="Y",graph=dot)
    estimand=model.identify_effect(proceed_when_unidentifiable=False)
    estimate=model.estimate_effect(estimand,method_name="backdoor.linear_regression",
                                   control_value=0,treatment_value=1,target_units="ate")
    if estimate.value is None:
        raise ValueError("No identified estimate")
    ate=float(estimate.value)
    dml=LinearDML(model_y=LinearRegression(),
                  model_t=LogisticRegression(max_iter=500),
                  discrete_treatment=True,cv=folds,random_state=seed)
    dml.fit(y,ti,W=zn,inference="auto")
    dml_ate=float(np.asarray(dml.ate()).item())
    lo,hi=(float(np.asarray(v).item()) for v in dml.ate_interval(alpha=.05))
    # Permutation placebo: diagnostic only, not a valid observational p-value.
    rng=np.random.default_rng(seed)
    placebo=[]
    for _ in range(placebo_repeats):
        fake=np.column_stack([np.ones(n),rng.permutation(t),zn])
        placebo.append(float(np.linalg.lstsq(fake,y,rcond=None)[0][1]))
    if not np.isfinite([ate,dml_ate,lo,hi,*placebo]).all():
        raise ValueError("Non-finite estimate")
    digest=hashlib.sha256(json.dumps(
        {"t":t.tolist(),"y":y.tolist(),"z":z.tolist(),"names":names,
         "edges":sorted(expected),"population":population,"period":period,"unit":outcome_unit},
        sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    return {"case_id":context.case.case_id,"method":"dowhy_econml_backdoor",
            "status":"EXPERIMENTAL_ESTIMATE_UNDER_ASSUMPTIONS",
            "evidence_status":UNTESTED,"evidence_promotion_authorized":False,
            "implementation_authorized":False,"publication_authorized":False,
            "requires_human_review":True,"kernel_stage":decision.next_stage,
            "evidence_refs":list(context.evidence_refs),"assumptions":list(context.assumptions),
            "population":population,"period":period,"outcome_unit":outcome_unit,
            "n":n,"treated":int(t.sum()),"seed":seed,"dataset_sha256":digest,
            "dag_edges":[list(e) for e in sorted(expected)],
            "dowhy_ate":ate,"econml_ate":dml_ate,"econml_ci95":[lo,hi],
            "estimate_difference":abs(ate-dml_ate),
            "propensity_overlap_fraction":overlap,
            "placebo_quantiles":np.quantile(placebo,[.05,.5,.95]).tolist(),
            "placebo_repeats":placebo_repeats,
            "placebo_is_causal_test":False,
            "limitations":["Unmeasured confounding not ruled out","Independent rows assumed",
                           "No causal discovery or replication","No automatic Mizan approval"],
            "versions":{name:version(name) for name in ("dowhy","econml","scikit-learn")}}
