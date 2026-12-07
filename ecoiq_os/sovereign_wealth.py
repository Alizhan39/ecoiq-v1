"""Offline public portfolio snapshot and capital scenario screening."""
from dataclasses import dataclass
from pathlib import Path
import json
from math import isfinite, fsum

from ecoiq_os.research_contract import Provenance, required

DATA = Path(__file__).resolve().parents[1] / "content" / "sovereign" / "samruk_kazyna_2025.json"
HORIZONS = (1, 5, 10, 25, 50, 100)


def portfolio_snapshot():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    rows = data["rows"]
    if data["schema_version"] != 1 or data["complete_portfolio"] is not False:
        raise ValueError("Partial snapshot required")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate company")
    for row in rows:
        required(row["id"], row["name"], row["sector"])
        if (type(row["ownership_pct"]) not in (int, float)
                or not 0 <= row["ownership_pct"] <= 100
                or type(row["headcount"]) is not int or row["headcount"] < 0):
            raise ValueError("Invalid portfolio facts")
    return data


@dataclass(frozen=True)
class CapitalCandidate:
    key: str
    cost_kzt: int
    horizon_years: int
    financial_npv_kzt: float | None
    jobs_supported: int | None
    water_m3: float | None
    ghg_tco2e: float | None
    safety_gate: bool | None
    legal_gate: bool | None
    environmental_gate: bool | None
    human_rights_gate: bool | None
    source: Provenance

    def __post_init__(self):
        required(self.key)
        if type(self.cost_kzt) is not int or not 0 <= self.cost_kzt <= 10**16:
            raise ValueError("Invalid capital cost")
        if type(self.horizon_years) is not int or self.horizon_years not in HORIZONS:
            raise ValueError("Explicit supported horizon required")
        if self.jobs_supported is not None and (type(self.jobs_supported) is not int or self.jobs_supported < 0):
            raise ValueError("Invalid jobs estimate")
        for value in (self.financial_npv_kzt, self.water_m3, self.ghg_tco2e):
            if value is not None and (type(value) not in (int, float) or not isfinite(value) or abs(value) > 1e16):
                raise ValueError("Invalid metric")
        if any(value is not None and value < 0 for value in (self.water_m3, self.ghg_tco2e)):
            raise ValueError("Invalid physical quantity")
        if any(gate is not None and type(gate) is not bool for gate in self.gates):
            raise ValueError("Explicit gate required")
        if not isinstance(self.source, Provenance):
            raise ValueError("Scenario source required")

    @property
    def gates(self):
        return (self.safety_gate, self.legal_gate, self.environmental_gate, self.human_rights_gate)


def screen_allocation(candidates, *, budget_kzt, horizon_years, water_limit_m3, ghg_limit_tco2e):
    """Screen a caller-selected portfolio; no recommendation or optimization."""
    if type(budget_kzt) is not int or not 0 <= budget_kzt <= 10**16:
        raise ValueError("Invalid budget")
    if type(horizon_years) is not int or horizon_years not in HORIZONS:
        raise ValueError("Invalid horizon")
    for v in (water_limit_m3, ghg_limit_tco2e):
        if type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1e16:
            raise ValueError("Explicit finite resource limit required")
    rows = tuple(candidates)
    if not 1 <= len(rows) <= 1000 or any(not isinstance(r, CapitalCandidate) or r.horizon_years != horizon_years for r in rows):
        raise ValueError("Comparable bounded scenario required")
    if len({r.key for r in rows}) != len(rows):
        raise ValueError("Duplicate candidate")
    blockers = []
    for row in rows:
        if False in row.gates:
            blockers.append(row.key + ":HARD_CONSTRAINT")
        if None in row.gates or any(v is None for v in (row.water_m3, row.ghg_tco2e)):
            blockers.append(row.key + ":INSUFFICIENT_DATA")
    cost = sum(r.cost_kzt for r in rows)
    if cost > budget_kzt:
        blockers.append("BUDGET")
    water = None if any(r.water_m3 is None for r in rows) else fsum(r.water_m3 for r in rows)
    ghg = None if any(r.ghg_tco2e is None for r in rows) else fsum(r.ghg_tco2e for r in rows)
    if water is not None and water > water_limit_m3:
        blockers.append("WATER")
    if ghg is not None and ghg > ghg_limit_tco2e:
        blockers.append("GHG")
    return {"cost_kzt": cost, "water_m3": water, "ghg_tco2e": ghg,
            "horizon_years": horizon_years, "blocked_by": blockers,
            "status": "BLOCKED" if blockers else "PASSES_DECLARED_SCREEN_ONLY",
            "source_hashes": [r.source.content_sha256 for r in rows],
            "requires_human_review": True, "implementation_authorized": False,
            "publication_authorized": False}
