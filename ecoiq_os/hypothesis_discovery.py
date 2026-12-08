"""Bounded offline hypothesis screening; no causal or implementation authority."""
from datetime import date
from math import fsum, isfinite, sqrt
from ecoiq_os.research_contract import digest, required
from ecoiq_os.universal_research import series_manifest


def correlation(x, y):
    if len(x) != len(y) or len(x) < 4:
        raise ValueError("At least four paired observations required")
    a, b = fsum(x)/len(x), fsum(y)/len(y)
    u, v = [z-a for z in x], [z-b for z in y]
    xx, yy = fsum(z*z for z in u), fsum(z*z for z in v)
    if xx == 0 or yy == 0:
        return None
    return max(-1.0, min(1.0, fsum(i*j for i,j in zip(u,v))/sqrt(xx*yy)))


def wdi_panel(sources, *, years, discovery_end):
    """Reparse exact source bytes; no arbitrary series or imputation."""
    if not isinstance(sources, dict) or not 2 <= len(sources) <= 10:
        raise ValueError("Two to ten WDI series required")
    if (not isinstance(years, tuple) or len(years) < 12
            or any(type(y) is not int for y in years)
            or any(b != a+1 for a,b in zip(years,years[1:]))
            or type(discovery_end) is not int or discovery_end not in years):
        raise ValueError("Contiguous annual periods and explicit split required")
    split = years.index(discovery_end)+1
    if split < 6 or len(years)-split < 6:
        raise ValueError("At least six annual levels in each partition required")
    manifests = {code: series_manifest(code, raw, years=years)
                 for code,raw in sorted(sources.items())}
    payload = {"years": list(years), "discovery_end": discovery_end,
               "series": manifests, "method": "separate_within_partition_first_differences"}
    return payload | {"panel_sha256": digest(payload)}


def _authorize(panel, review, authenticate_review):
    required(review.get("reviewer"), review.get("receipt_id"))
    if (review.get("panel_sha256") != panel["panel_sha256"]
            or review.get("method") != "temporal_exploratory_association"
            or review.get("rights") not in ("licensed","owned","public_domain")
            or review.get("outcome") != "approved_for_research"
            or not date.fromisoformat(review["reviewed_on"]) <= date.today() <= date.fromisoformat(review["expires_on"])
            or not callable(authenticate_review) or authenticate_review(dict(review)) is not True):
        raise ValueError("Authenticated panel and method review required")


def discovery_plan(sources, *, years, discovery_end, review, authenticate_review,
                   min_abs_r=0.6):
    """Rank all pairs on discovery segment only; freeze the candidate family."""
    if type(min_abs_r) not in (int,float) or not isfinite(min_abs_r) or not 0 < min_abs_r <= 1:
        raise ValueError("Explicit screening threshold required")
    panel = wdi_panel(sources, years=years, discovery_end=discovery_end)
    _authorize(panel, review, authenticate_review)
    split = years.index(discovery_end)+1
    def changes(code):
        x = [r["value"] for r in panel["series"][code]["rows"][:split]]
        return [b-a for a,b in zip(x,x[1:])]
    codes = list(panel["series"])
    candidates = []
    for i, a in enumerate(codes):
        for b in codes[i+1:]:
            r = correlation(changes(a), changes(b))
            if r is not None and abs(r) >= min_abs_r:
                candidates.append({"a":a,"b":b,"discovery_r":r,
                                   "expected_direction":"positive" if r>0 else "negative"})
    payload = {"panel_sha256":panel["panel_sha256"], "min_abs_r":min_abs_r,
               "pairs_screened":len(codes)*(len(codes)-1)//2,
               "candidates":candidates,"review_sha256":digest(review)}
    return payload | {"plan_sha256":digest(payload)}


def temporal_validation(sources, *, years, discovery_end, review, authenticate_review,
                        frozen_plan, authenticate_plan):
    """External trusted freeze receipt is required; not blinded holdout custody."""
    if not callable(authenticate_plan) or authenticate_plan(dict(frozen_plan)) is not True:
        raise ValueError("Authenticated precommitted plan required")
    expected = discovery_plan(sources, years=years, discovery_end=discovery_end,
                              review=review, authenticate_review=authenticate_review,
                              min_abs_r=frozen_plan["min_abs_r"])
    if expected != frozen_plan:
        raise ValueError("Plan mismatch")
    panel = wdi_panel(sources, years=years, discovery_end=discovery_end)
    split = years.index(discovery_end)+1
    def changes(code):
        x = [r["value"] for r in panel["series"][code]["rows"][split:]]
        return [b-a for a,b in zip(x,x[1:])]
    results = []
    for row in expected["candidates"]:
        r = correlation(changes(row["a"]), changes(row["b"]))
        consistent = r is not None and abs(r) >= expected["min_abs_r"] and (
            (r > 0) == (row["expected_direction"] == "positive"))
        results.append(row | {"holdout_r":r,"direction_and_threshold_repeated":consistent,
                              "p_value":None,"confidence_interval":None,
                              "status":"DESCRIPTIVE_REPEAT" if consistent else "NOT_REPEATED"})
    payload = {"plan_sha256":expected["plan_sha256"],"panel_sha256":panel["panel_sha256"],
               "results":results,"holdout_pairs":len(years)-split-1,
               "statistical_significance_established":False,"causal_effect":None,
               "uncertainty_interval":None,"publication_authorized":False,
               "implementation_authorized":False,"requires_human_review":True}
    return payload | {"report_sha256":digest(payload)}


def holm_adjust(p_values):
    """Holm family-wise adjustment for valid p-values from a fixed test family.
    Not applied to autocorrelated annual WDI correlations.
    """
    if not isinstance(p_values, (tuple,list)) or not 1 <= len(p_values) <= 45:
        raise ValueError("Bounded complete family required")
    if any(type(p) not in (int,float) or not isfinite(p) or not 0<=p<=1 for p in p_values):
        raise ValueError("Valid p-values required")
    order = sorted(range(len(p_values)), key=lambda i:p_values[i])
    adjusted = [0.0]*len(order)
    running = 0.0
    for rank,i in enumerate(order):
        running = max(running,min(1.0,(len(order)-rank)*p_values[i]))
        adjusted[i] = running
    return adjusted
