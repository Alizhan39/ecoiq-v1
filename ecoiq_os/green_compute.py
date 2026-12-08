"""Offline research resource accounting; no sandbox or measured energy claim."""
from dataclasses import dataclass
from math import isfinite
from time import perf_counter, process_time
import os
import resource

from ecoiq_os.research_contract import Provenance, required, digest

HEAVY_MODULES = frozenset(("neural","jax","rl","distributed"))
RESOURCE_DOMAINS = ("python","numpy","pytorch","jax","redis","celery","ray",
                    "postgresql","cache","frontend","storage","network","security")


def finite(value, low, high):
    if type(value) not in (int,float) or not isfinite(value) or not low<=value<=high:
        raise ValueError("Finite bounded resource value required")
    return float(value)


@dataclass(frozen=True)
class ResourceBudget:
    max_wall_seconds: float
    max_cpu_seconds: float
    max_process_peak_rss_mib: float
    max_input_items: int

    def __post_init__(self):
        finite(self.max_wall_seconds,.001,86400)
        finite(self.max_cpu_seconds,.001,864000)
        finite(self.max_process_peak_rss_mib,1,1048576)
        if type(self.max_input_items) is not int or not 1<=self.max_input_items<=1000000:
            raise ValueError("Bounded input count required")


def admit_research(module, *, execution_profile, input_items, budget):
    from ecoiq_os.scientific_dispatch import MODULES
    if module not in MODULES or execution_profile not in ("web","offline") or not isinstance(budget,ResourceBudget):
        raise ValueError("Explicit allowlisted research profile required")
    if type(input_items) is not int or input_items<0:
        raise ValueError("Explicit input count required")
    reasons=[]
    if execution_profile=="web":
        reasons.append("RESEARCH_REQUIRES_OFFLINE_WORKER")
    if input_items>budget.max_input_items:
        reasons.append("INPUT_BUDGET")
    return {"admitted":not reasons,"blocked_by":reasons,
            "execution_authorized":False,"sandbox_enforced":False}


@dataclass(frozen=True)
class EnergyAssumption:
    average_watts: float
    grid_gco2e_per_kwh: float
    source: Provenance

    def __post_init__(self):
        finite(self.average_watts,0,1000000)
        finite(self.grid_gco2e_per_kwh,0,10000)
        if not isinstance(self.source,Provenance):
            raise ValueError("Assumption source required")


def estimate_energy(wall_seconds, assumption):
    seconds=finite(wall_seconds,0,8640000)
    if assumption is None:
        return {"estimated_kwh":None,"estimated_gco2e":None,"measured":False}
    if not isinstance(assumption,EnergyAssumption):
        raise ValueError("Validated energy assumption required")
    kwh=seconds*assumption.average_watts/3600000
    return {"estimated_kwh":kwh,"estimated_gco2e":kwh*assumption.grid_gco2e_per_kwh,
            "source_sha256":assumption.source.content_sha256,"measured":False}


def observed_usage(*, wall_seconds,cpu_seconds,peak_rss_mib,budget,energy_assumption=None):
    if not isinstance(budget,ResourceBudget):
        raise ValueError("Budget required")
    wall=finite(wall_seconds,0,8640000)
    cpu=finite(cpu_seconds,0,86400000)
    rss=finite(peak_rss_mib,0,1048576)
    exceeded=[name for name,value,cap in (
        ("WALL",wall,budget.max_wall_seconds),("CPU",cpu,budget.max_cpu_seconds),
        ("PROCESS_PEAK_RSS",rss,budget.max_process_peak_rss_mib)) if value>cap]
    return {"wall_seconds":wall,"process_cpu_seconds":cpu,"process_peak_rss_mib":rss,
            "exceeded":exceeded,"status":"BUDGET_EXCEEDED" if exceeded else "WITHIN_DECLARED_BUDGET",
            "hard_limits_enforced":False,"energy":estimate_energy(wall,energy_assumption),
            "child_worker_usage_included":False,"publication_authorized":False}


def measure_offline(fn, *, budget, energy_assumption=None):
    """Trusted Linux offline callable. Observes, does NOT interrupt or isolate."""
    if os.uname().sysname!="Linux" or not callable(fn):
        raise ValueError("Linux offline execution required")
    if not isinstance(budget,ResourceBudget):
        raise ValueError("Budget required")
    if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024>budget.max_process_peak_rss_mib:
        raise ValueError("Process already exceeds RSS budget")
    wall,cpu=perf_counter(),process_time()
    result=fn()
    usage=observed_usage(wall_seconds=perf_counter()-wall,cpu_seconds=process_time()-cpu,
                         peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                         budget=budget,energy_assumption=energy_assumption)
    return {"result":result if not usage["exceeded"] else None,"usage":usage,
            "implementation_authorized":False}


def cache_identity(*, tenant_scope, authorization_scope, module, model_version,
                   code_sha256, source_hashes, input_sha256, policy_version):
    """Identity only; caller authenticates scope and enforces cache authorization."""
    required(tenant_scope,authorization_scope,module,model_version,policy_version)
    if not isinstance(source_hashes,tuple) or not source_hashes:
        raise ValueError("Immutable source hashes required")
    for h in (code_sha256,input_sha256,*source_hashes):
        if not isinstance(h,str) or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("SHA256 identity required")
    return "research:v1:"+digest({"tenant":tenant_scope,"authorization":authorization_scope,
        "module":module,"model":model_version,"code":code_sha256,"sources":sorted(source_hashes),
        "input":input_sha256,"policy":policy_version})
