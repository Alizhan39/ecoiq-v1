"""Bounded, append-only public WDI ingestion. No publication or DB writes."""
import argparse
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
import tempfile
from urllib.request import Request, build_opener, HTTPRedirectHandler

SERIES = {
    "SP.POP.TOTL": ("population", "people", 0, 10**10),
    "SP.URB.TOTL.IN.ZS": ("urban_population", "percent", 0, 100),
    "EG.ELC.ACCS.ZS": ("electricity_access", "percent", 0, 100),
    "SH.H2O.BASW.ZS": ("basic_drinking_water_access", "percent", 0, 100),
    "SH.STA.BASS.ZS": ("basic_sanitation_access", "percent", 0, 100),
    "SL.UEM.TOTL.ZS": ("unemployment_modelled_ilo", "percent", 0, 100),
    "SP.DYN.LE00.IN": ("life_expectancy", "years", 0, 150),
    "AG.LND.FRST.ZS": ("forest_area", "percent_land_area", 0, 100),
    "AG.LND.AGRI.ZS": ("agricultural_land", "percent_land_area", 0, 100),
    "NY.GDP.MKTP.CD": ("gdp_current", "USD", 0, 10**16),
}
MAX_BYTES = 2_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Redirect refused")


def endpoint(code):
    if code not in SERIES:
        raise ValueError("Unknown series")
    return ("https://api.worldbank.org/v2/country/KAZ/indicator/" + code
            + "?format=json&source=2&date=2000:2030&per_page=100")


def fetch(code):
    with build_opener(NoRedirect()).open(
        Request(endpoint(code), headers={"Accept": "application/json",
                "User-Agent": "EcoIQ-public-research-ingestion/1.0"}), timeout=20
    ) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Response too large")
    return raw


def parse(code, raw):
    name, unit, lo, hi = SERIES[code]
    if len(raw) > MAX_BYTES:
        raise ValueError("Response too large")
    data = json.loads(raw)
    if not isinstance(data, list) or len(data) != 2:
        raise ValueError("Unexpected WDI envelope")
    meta, rows = data
    if (not isinstance(meta, dict) or not isinstance(rows, list)
            or str(meta.get("page")) != "1" or str(meta.get("pages")) != "1"
            or str(meta.get("total")) != str(len(rows)) or not 1 <= len(rows) <= 100):
        raise ValueError("Incomplete or invalid response")
    out, seen = [], set()
    for row in rows:
        year = row["date"]
        value = row["value"]
        if (row["indicator"]["id"] != code or row["countryiso3code"] != "KAZ"
                or not isinstance(year, str) or len(year) != 4 or not year.isascii()
                or not year.isdigit() or not 2000 <= int(year) <= 2030 or year in seen):
            raise ValueError("Unexpected series, country or period")
        if value is not None and (type(value) not in (int, float)
                or not math.isfinite(value) or not lo <= value <= hi):
            raise ValueError("Invalid observation")
        seen.add(year)
        out.append({"indicator": name, "source_indicator": code, "country": "KAZ",
                    "period": year, "unit": unit, "value": value,
                    "status": "missing" if value is None else "provider_reported",
                    "provider_obs_status": row.get("obs_status", "")})
    return {"provider_last_updated": meta.get("lastupdated"), "observations": out}


def store_once(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
            try:
                os.link(name, path)
            except FileExistsError:
                if path.read_bytes() != content:
                    raise ValueError("Immutable snapshot collision")
        finally:
            os.unlink(name)


def ingest(root, code, raw):
    parsed = parse(code, raw)
    sha = hashlib.sha256(raw).hexdigest()
    envelope = {"schema_version": 1, "source": endpoint(code), "sha256": sha,
                "rights_review": "pending", "independent_review": "pending",
                "publication_authorized": False, "production_imported": False, **parsed}
    directory = root / "world_bank" / code / sha
    store_once(directory / "raw.json", raw)
    store_once(directory / "observations.json", json.dumps(
        envelope, ensure_ascii=False, sort_keys=True, allow_nan=False).encode())
    return {"series": code, "sha256": sha, "rows": len(parsed["observations"]),
            "retrieved_at": datetime.now(timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipts = [ingest(args.output, code, fetch(code)) for code in SERIES]
    print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    main()
