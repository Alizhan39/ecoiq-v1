"""Shared offline research contract. Trusted adapters must authenticate evidence."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date
from enum import Enum
from hashlib import sha256
import json
from math import isfinite
import re

from islamic_knowledge.contracts import KnowledgeBinding
from mizan.system_balance import MIZAN_DIMENSIONS, MizanConstraint
from ecoiq_os.kernel import EcoIQOSCase, evaluate_case, REPAIR_FLOW_GRAPH


def required(*items: str) -> None:
    if any(not isinstance(x, str) or not x.strip() for x in items):
        raise ValueError("Explicit nonempty metadata required")


def digest(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False,
                             separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


class DataKind(str, Enum):
    OBSERVED = "observed"
    ESTIMATED = "estimated"
    SIMULATED = "simulated"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Provenance:
    source_id: str
    version: str
    locator: str
    content_sha256: str
    collected_on: date
    geography: str
    methodology: str
    rights: str

    def __post_init__(self):
        required(self.source_id, self.version, self.locator, self.geography,
                 self.methodology, self.rights)
        if not re.fullmatch(r"[0-9a-f]{64}", self.content_sha256):
            raise ValueError("Source content digest required")
        if type(self.collected_on) is not date or self.collected_on > date.today():
            raise ValueError("Invalid collection date")
        if self.rights not in ("licensed", "owned", "public_domain"):
            raise ValueError("Usable source rights required")


@dataclass(frozen=True)
class Indicator:
    key: str
    dimension: str
    unit: str
    methodology: str
    nonnegative: bool = True

    def __post_init__(self):
        required(self.key, self.unit, self.methodology)
        if self.dimension not in MIZAN_DIMENSIONS or type(self.nonnegative) is not bool:
            raise ValueError("Invalid indicator definition")


# Initial contract definitions, not measured values or regulatory thresholds.
INDICATORS = (
    Indicator("water_withdrawal", "water", "m3", "Total withdrawal over stated period"),
    Indicator("water_consumption", "water", "m3", "Withdrawal less qualifying return flows"),
    Indicator("energy_use", "energy", "MWh", "Energy consumed over stated boundary and period"),
    Indicator("ghg_emissions", "environment", "tCO2e", "Explicit inventory scope and GWP basis required"),
    Indicator("waste_generated", "resource_efficiency", "t", "Waste generated over stated period"),
    Indicator("habitat_area", "environment", "ha", "Area of defined habitat within spatial boundary"),
    Indicator("injuries", "worker", "count", "Recorded injuries under stated reporting definition"),
    Indicator("clean_water_access", "human", "percent", "Share of defined population meeting access definition"),
)
INDICATOR_BY_KEY = {item.key: item for item in INDICATORS}


@dataclass(frozen=True)
class Observation:
    indicator_key: str
    value: float | None
    unit: str
    kind: DataKind
    scope: str
    period: str
    provenance: Provenance | None
    uncertainty: tuple[float, float] | None = None

    def __post_init__(self):
        required(self.scope, self.period)
        indicator = INDICATOR_BY_KEY.get(self.indicator_key)
        if indicator is None or self.unit != indicator.unit or not isinstance(self.kind, DataKind):
            raise ValueError("Unknown indicator, unit mismatch or invalid data kind")
        if self.kind == DataKind.UNAVAILABLE:
            if self.value is not None or self.uncertainty is not None:
                raise ValueError("Unavailable values must be null")
            return
        if not isinstance(self.provenance, Provenance):
            raise ValueError("Known observation requires provenance")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not isfinite(self.value):
            raise ValueError("Finite numeric observation required")
        if indicator.nonnegative and self.value < 0:
            raise ValueError("Negative observation")
        if self.unit == "percent" and self.value > 100:
            raise ValueError("Percentage outside range")
        if self.uncertainty is not None:
            if not isinstance(self.uncertainty, tuple) or len(self.uncertainty) != 2:
                raise ValueError("Expected immutable uncertainty bounds")
            lo, hi = self.uncertainty
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
                   for v in (lo, hi)) or not lo <= self.value <= hi:
                raise ValueError("Invalid uncertainty interval")
            if (indicator.nonnegative and lo < 0) or (self.unit == "percent" and hi > 100):
                raise ValueError("Uncertainty outside physical range")


@dataclass(frozen=True)
class EthicalLimit:
    key: str
    indicator_key: str
    scope: str
    period: str
    direction: str
    limit: float
    unit: str
    principle: KnowledgeBinding
    threshold_source: Provenance
    technical_reviewer: str
    approved_digest: str

    def payload(self):
        gate = self.principle.assess()
        return {"key": self.key, "indicator": self.indicator_key, "scope": self.scope,
                "period": self.period, "direction": self.direction, "limit": self.limit,
                "unit": self.unit, "principle_digest": gate.content_digest,
                "threshold_source": asdict(self.threshold_source) | {
                    "collected_on": self.threshold_source.collected_on.isoformat()}}

    def evaluate(self, observation: Observation) -> MizanConstraint | None:
        required(self.key, self.scope, self.period, self.technical_reviewer)
        if not self.principle.assess().ready:
            raise ValueError("Religious knowledge review gate blocked")
        indicator = INDICATOR_BY_KEY.get(self.indicator_key)
        if indicator is None or indicator.unit != self.unit or self.direction not in ("le", "ge"):
            raise ValueError("Invalid threshold definition")
        if isinstance(self.limit, bool) or not isinstance(self.limit, (float, int)) or not isfinite(self.limit):
            raise ValueError("Finite technical threshold required")
        if not isinstance(self.threshold_source, Provenance) or self.approved_digest != digest(self.payload()):
            raise ValueError("Technical review must bind exact threshold and source")
        if (observation.indicator_key, observation.scope, observation.period, observation.unit) != (
            self.indicator_key, self.scope, self.period, self.unit):
            raise ValueError("Observation does not match threshold scope")
        if observation.value is None:
            return None
        if observation.kind in (DataKind.ESTIMATED, DataKind.SIMULATED) and observation.uncertainty is None:
            return None
        lo, hi = observation.uncertainty or (observation.value, observation.value)
        # Conservative interval check, never average a breach away.
        breached = hi > self.limit if self.direction == "le" else lo < self.limit
        return MizanConstraint(self.key, breached, indicator.dimension,
                               "Reviewed technical limit; not a divine numerical threshold",
                               self.threshold_source.source_id)


@dataclass(frozen=True)
class Study:
    case: EcoIQOSCase
    study_id: str
    model_version: str
    code_sha256: str
    geography: str
    period: str
    methodology: str
    assumptions: tuple[str, ...]
    limitations: tuple[str, ...]
    sources: tuple[Provenance, ...]

    def validate(self):
        required(self.study_id, self.model_version, self.geography, self.period, self.methodology)
        if not re.fullmatch(r"[0-9a-f]{64}", self.code_sha256):
            raise ValueError("Code digest required")
        for group in (self.assumptions, self.limitations, self.sources):
            if not isinstance(group, tuple) or not group:
                raise ValueError("Immutable explicit assumptions, limitations and sources required")
        required(*self.assumptions, *self.limitations)
        if any(not isinstance(s, Provenance) for s in self.sources):
            raise ValueError("Validated source records required")
        if len({(s.source_id, s.version) for s in self.sources}) != len(self.sources):
            raise ValueError("Duplicate source version")
        if evaluate_case(self.case).next_stage == REPAIR_FLOW_GRAPH:
            raise ValueError("Invalid flow graph")
