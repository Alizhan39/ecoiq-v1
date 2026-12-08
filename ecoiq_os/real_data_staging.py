"""Read-only staging of public reported facts, never automatic publication."""
import json
from pathlib import Path
from math import isfinite
from urllib.parse import urlsplit

DATA = Path(__file__).resolve().parents[1] / "content" / "real_data" / "initial_observations.json"
HOSTS = {"stat.gov.kz", "www.sk.kz", "www.planetaryhealthcheck.org"}
UNITS = {
    "stationary_source_air_pollutant_emissions": "thousand_tonnes",
    "population_total": "thousand_people",
    "population_urban": "thousand_people",
    "population_rural": "thousand_people",
    "consolidated_revenue_excluding_government_subsidies": "KZT_billion",
    "total_assets": "KZT_billion",
    "planetary_boundaries_transgressed_count": "count_of_9",
}


def load_staged_observations():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if data["schema_version"] != 1 or data["publication_authorized"] is not False or data["production_imported"] is not False:
        raise ValueError("Only unpublished staging data supported")
    seen = set()
    for row in data["observations"]:
        key = (row["indicator"], row["scope"], row["period"])
        value = row["value"]
        source = urlsplit(row["source_url"])
        if (key in seen or UNITS.get(row["indicator"]) != row["unit"]
                or any(not isinstance(x, str) or not x.strip() for x in key)
                or type(value) not in (int, float) or not isfinite(value) or value < 0
                or source.scheme != "https" or source.netloc not in HOSTS
                or not row["source_locator"].strip()
                or row["kind"] not in ("official_reported", "issuer_reported", "scientific_reported")
                or row["rights_review"] != "pending" or row["independent_review"] != "pending"):
            raise ValueError("Invalid staging observation")
        if row["unit"] == "count_of_9" and (type(value) is not int or not 0 <= value <= 9):
            raise ValueError("Invalid boundary count")
        seen.add(key)
    return data
