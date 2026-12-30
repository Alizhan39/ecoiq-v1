"""Offline, deterministic formula-discovery experiment.

Fits a small allowlist of one-variable candidate families using training rows
only; evaluates the selected candidate and constant baseline on a later holdout.
This is not symbolic regression, a causal test, scholar approval or OS permission.
No arbitrary expression execution, external calls, database writes or GPU.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite, sqrt
import json
from statistics import fmean

from ecoiq_os.evidence import UNTESTED


_MAX_ROWS = 10_000
_MAX_MAGNITUDE = 1e12


def _number(value: object) -> float:
    if type(value) not in (int, float) or abs(value) > _MAX_MAGNITUDE or not isfinite(value):
        raise ValueError("Measurements must be finite numeric values within the v0 magnitude limit.")
    return float(value)


@dataclass(frozen=True)
class Observation:
    period: int
    x: float | None
    y: float | None
    source_ref: str

    def __post_init__(self) -> None:
        if type(self.period) is not int or not 1 <= self.period <= 9999:
            raise ValueError("Period must be an integer calendar year.")
        if not isinstance(self.source_ref, str) or not self.source_ref.strip():
            raise ValueError("An attributable source reference is required.")
        for value in (self.x, self.y):
            if value is not None:
                _number(value)


@dataclass(frozen=True)
class Formula:
    family: str
    intercept: float
    slope: float

    def __post_init__(self) -> None:
        if self.family not in ("constant", "proportional", "affine"):
            raise ValueError("Unsupported formula family.")
        if any(type(v) not in (int, float) or abs(v) > 1e308 or not isfinite(v) for v in (self.intercept, self.slope)):
            raise ValueError("Coefficients must be finite.")
        if self.family == "constant" and self.slope != 0:
            raise ValueError("A constant formula cannot have a slope.")
        if self.family == "proportional" and self.intercept != 0:
            raise ValueError("A proportional formula cannot have an intercept.")

    def predict(self, x: float) -> float:
        value = self.intercept + self.slope * _number(x)
        if not isfinite(value):
            raise ValueError("Non-finite prediction.")
        return value

    @property
    def expression(self) -> str:
        return f"y = {self.intercept:.12g} + ({self.slope:.12g}) * x"


@dataclass(frozen=True)
class DiscoveryResult:
    dataset_id: str
    dataset_sha256: str
    dataset_kind: str
    input_unit: str
    output_unit: str
    training_periods: tuple[int, ...]
    holdout_periods: tuple[int, ...]
    training_input_range: tuple[float, float]
    selected: Formula
    baseline: Formula
    training_rmse: float
    holdout_rmse: float
    baseline_holdout_rmse: float
    holdout_outside_training_range: bool

    @property
    def evidence_status(self) -> str:
        # Evaluation metrics alone must never upgrade the shared causal gate.
        return UNTESTED

    @property
    def requires_review(self) -> bool:
        return True


def _rmse(formula: Formula, rows: tuple[tuple[float, float], ...]) -> float:
    errors = [(formula.predict(x) - y) for x, y in rows]
    value = sqrt(fmean(e * e for e in errors))
    if not isfinite(value):
        raise ValueError("Non-finite benchmark result.")
    return value


def discover(
    observations: tuple[Observation, ...],
    *,
    dataset_id: str,
    dataset_kind: str,
    input_unit: str,
    output_unit: str,
    holdout_start: int,
) -> DiscoveryResult:
    """Compare constant, proportional and affine candidates on training only.

    The later holdout never chooses or fits the model. It is a diagnostic, not
    permission to deploy. Units are declared metadata, not a dimensional proof;
    the intercept is in output units and slope in output/input units.
    """
    if dataset_kind not in ("synthetic", "observed"):
        raise ValueError("Dataset kind must be synthetic or observed.")
    if any(not isinstance(v, str) or not v.strip() for v in (dataset_id, input_unit, output_unit)):
        raise ValueError("Dataset identifier and both measurement units are required.")
    if type(holdout_start) is not int or not 1 <= holdout_start <= 9999:
        raise ValueError("Holdout start must be an integer calendar year.")
    if not isinstance(observations, tuple) or not 5 <= len(observations) <= _MAX_ROWS:
        raise ValueError("Use an immutable tuple of 5 to 10,000 observations.")
    if any(not isinstance(row, Observation) for row in observations):
        raise ValueError("Use validated observation records.")
    rows = tuple(sorted(observations, key=lambda row: row.period))
    if len({row.period for row in rows}) != len(rows):
        raise ValueError("Each calendar year must occur only once in v0.")
    if any(row.x is None or row.y is None for row in rows):
        raise ValueError("Unknown measurements remain unknown; no fit is possible with incomplete rows.")
    train = tuple(row for row in rows if row.period < holdout_start)
    test = tuple(row for row in rows if row.period >= holdout_start)
    if len(train) < 3 or len(test) < 2:
        raise ValueError("Require at least three earlier training years and two later holdout years.")
    tr = tuple((_number(row.x), _number(row.y)) for row in train)
    te = tuple((_number(row.x), _number(row.y)) for row in test)
    mx, my = fmean(x for x, _ in tr), fmean(y for _, y in tr)
    low, high = min(x for x, _ in tr), max(x for x, _ in tr)
    baseline = Formula("constant", my, 0.0)
    candidates = [baseline]
    # Bound conditioning: a near-constant input cannot reliably identify slope.
    if high - low > max(1.0, abs(mx)) * 1e-10:
        denom = fmean(x * x for x, _ in tr)
        if denom > 0:
            candidates.append(Formula("proportional", 0.0, fmean(x * y for x, y in tr) / denom))
        var = fmean((x - mx) ** 2 for x, _ in tr)
        slope = fmean((x - mx) * (y - my) for x, y in tr) / var
        candidates.append(Formula("affine", my - slope * mx, slope))
    # A fixed tie tolerance favours the earlier, simpler family. Holdout not read.
    selected = baseline
    error = _rmse(baseline, tr)
    for candidate in candidates[1:]:
        candidate_error = _rmse(candidate, tr)
        if candidate_error < error - max(1e-12, error * 1e-9):
            selected, error = candidate, candidate_error
    identity = {
        "dataset_id": dataset_id,
        "dataset_kind": dataset_kind,
        "input_unit": input_unit,
        "output_unit": output_unit,
        "holdout_start": holdout_start,
        "rows": [(row.period, row.x, row.y, row.source_ref) for row in rows],
    }
    digest = sha256(json.dumps(identity, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return DiscoveryResult(
        dataset_id=dataset_id,
        dataset_sha256=digest,
        dataset_kind=dataset_kind,
        input_unit=input_unit,
        output_unit=output_unit,
        training_periods=tuple(row.period for row in train),
        holdout_periods=tuple(row.period for row in test),
        training_input_range=(low, high),
        selected=selected,
        baseline=baseline,
        training_rmse=error,
        holdout_rmse=_rmse(selected, te),
        baseline_holdout_rmse=_rmse(baseline, te),
        holdout_outside_training_range=any(x < low or x > high for x, _ in te),
    )
