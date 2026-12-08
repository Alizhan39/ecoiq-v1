"""Offline demographic calibration and explicit national source coverage."""
from math import fsum, exp, log, sqrt
from ecoiq_os.universal_research import series_manifest
from ecoiq_os.research_contract import digest

BASINS = ("aral_syrdarya","balkhash_alakol","ertis","esil","zhaiyk_caspian",
          "nura_sarysu","tobol_torgai","shu_talas")
SOURCES = {
    "population": "https://data.worldbank.org/indicator/SP.POP.TOTL?locations=KZ",
    "basins": "https://www.gov.kz/org/kroivr-water/documents/details/744463",
    "electricity": "https://ar2025.kegoc.kz/en/electricity-balance.html",
    "regional_economy": "https://stat.gov.kz/en/industries/eco-nomy/national-accounts/publications/513538/",
    "state_assets": "https://www.sk.kz/",
}


def calibrate_population(raw, *, years, training_end):
    """Fit constant geometric growth on training endpoints; recursive holdout.
    Provider-reported observations, not independently authenticated.
    """
    if (not isinstance(years, tuple) or len(years)<10
            or any(type(y) is not int for y in years)
            or any(b!=a+1 for a,b in zip(years,years[1:]))
            or type(training_end) is not int or training_end not in years):
        raise ValueError("Contiguous years and explicit split required")
    split=years.index(training_end)+1
    if split<6 or len(years)-split<4:
        raise ValueError("At least six training and four validation years required")
    dataset=series_manifest("SP.POP.TOTL",raw,years=years)
    values=[r["value"] for r in dataset["rows"]]
    if any(not 1<=v<=1e9 for v in values):
        raise ValueError("Positive bounded population required")
    growth=exp(log(values[split-1]/values[0])/(split-1))-1
    if not -.2<=growth<=.2:
        raise ValueError("Outside twin parameter domain")
    start=values[split-1]
    rows=[]
    for i,actual in enumerate(values[split:],1):
        estimate=start*(1+growth)**i
        rows.append({"year":training_end+i,"observed":actual,"modelled":estimate,
                     "persistence":start,"error":estimate-actual})
    def metrics(errors):
        return {"mae_people":fsum(abs(x) for x in errors)/len(errors),
                "rmse_people":sqrt(fsum(x*x for x in errors)/len(errors))}
    fit=metrics([r["error"] for r in rows])
    baseline=metrics([r["persistence"]-r["observed"] for r in rows])
    payload={"dataset_sha256":dataset["dataset_sha256"],"raw_sha256":dataset["raw_sha256"],
             "source_version":dataset["source_version"],"training_end":training_end,
             "training_start":years[0],"annual_growth_fraction":growth,
             "holdout":rows,"model_errors":fit,"persistence_errors":baseline,
             "beats_persistence_rmse":fit["rmse_people"]<baseline["rmse_people"],
             "uncertainty_interval":None,"status":"EXPERIMENTAL_BACKTEST",
             "independently_verified":False,"national_twin_calibrated":False,
             "publication_authorized":False,"implementation_authorized":False}
    return payload | {"report_sha256":digest(payload)}


def coverage():
    return {"basins":[{"key":k,"geometry_imported":False,"observations_imported":False}
                      for k in BASINS],
            "sources":SOURCES.copy(),"population_adapter_available":True,
            "water_calibrated":False,"energy_calibrated":False,
            "industry_calibrated":False,"regional_economy_calibrated":False,
            "state_assets_calibrated":False}
