"""Strict project-control CSV and provisional Decimal EVM, no execution authority."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from decimal import Decimal, ROUND_HALF_EVEN, localcontext, Context
from io import StringIO

MAX_BYTES = 512 * 1024
MAX_ROWS = 1000
FIELDS = (
    "work_id", "name", "unit", "total_quantity", "planned_quantity",
    "reported_quantity", "budget", "actual_cost", "currency", "period", "source_ref",
)
NUMERIC = ("total_quantity", "planned_quantity", "reported_quantity", "budget", "actual_cost")
CURRENCIES = {"KZT", "GBP", "USD", "EUR"}
UNITS = {"m", "m2", "m3", "kg", "t", "unit", "hour", "count"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}\Z")
PERIOD = re.compile(r"[0-9]{4}-(?:0[1-9]|1[0-2])\Z")
QUANTITY = re.compile(r"(?:0|[1-9][0-9]{0,13})(?:\.[0-9]{1,6})?\Z")
FORMULA_CONTRACT = {
    "version": "construction-control-v1",
    "status": "PROVISIONAL_REPORTED_DATA",
    "formulas": {
        "bac": "sum(budget_i)",
        "pv": "sum(budget_i * planned_quantity_i / total_quantity_i)",
        "ev_reported": "sum(budget_i * reported_quantity_i / total_quantity_i)",
        "ac": "sum(actual_cost_i)",
        "spi": "ev_reported / pv",
        "cpi": "ev_reported / ac",
        "sv": "ev_reported - pv",
        "cv": "ev_reported - ac",
        "eac_conditional": "bac / cpi",
        "etc_conditional": "eac_conditional - ac",
        "vac_conditional": "bac - eac_conditional",
    },
    "assumptions": [
        "Non-overlapping work packages and cumulative plan, report and cost for one cutoff.",
        "Reported physical completion earns proportional budget, not accepted engineering work.",
        "EAC extrapolates observed cost efficiency; no calibrated forecast or causal inference.",
        "Unknown inputs remain null; incomplete totals are not partial project claims.",
    ],
    "currency_policy": "One declared currency per snapshot; no FX or currency aggregation.",
    "arithmetic": "Decimal precision 40 ROUND_HALF_EVEN, six fractional places (tiny nonzero values preserved); values over 1e24 withheld.",
}


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


FORMULA_SHA = digest(FORMULA_CONTRACT)


def _text(raw: str, field: str, line: int, maximum: int = 150) -> str:
    value = raw.strip()
    if not value or len(value) > maximum or any(ord(c) < 32 for c in value):
        raise ValueError(f"Invalid {field} on row {line}.")
    return value


def _number(raw: str, field: str, line: int) -> Decimal | None:
    raw = raw.strip()
    if not raw:
        return None
    if not QUANTITY.fullmatch(raw):
        raise ValueError(f"Invalid {field} on row {line}: use a non-negative decimal.")
    return Decimal(raw)


def _out(d: Decimal | None) -> str | None:
    if d is None or abs(d) > Decimal("1e24"):
        return None
    if Decimal(0) < abs(d) < Decimal("0.000001"):
        return format(d.normalize(), "f")
    return format(d.quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN), "f")


def parse_csv(raw: bytes) -> dict:
    """Bounded, strict input snapshot; errors never echo raw customer data."""
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("CSV file exceeds byte limit or is not bytes.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("CSV must be UTF-8.") from None
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    rows, seen, context = [], set(), None
    try:
        header = next(reader, [])
        if len(header) != len(FIELDS) or set(header) != set(FIELDS):
            raise ValueError("CSV columns must match the documented schema exactly.")
        for line, cells in enumerate(reader, start=2):
            if not cells:
                continue
            if len(rows) >= MAX_ROWS:
                raise ValueError("CSV exceeds row limit.")
            if len(cells) != len(FIELDS):
                raise ValueError(f"Wrong number of columns on row {line}.")
            raw_row = dict(zip(header, cells, strict=True))
            row = {key: _text(raw_row[key], key, line) for key in
                   ("work_id", "name", "unit", "currency", "period")}
            if not ID.fullmatch(row["work_id"]) or row["work_id"] in seen:
                raise ValueError(f"Invalid or duplicate work_id on row {line}.")
            seen.add(row["work_id"])
            if row["unit"] not in UNITS:
                raise ValueError(f"Unsupported unit on row {line}.")
            if row["currency"] not in CURRENCIES or not PERIOD.fullmatch(row["period"]):
                raise ValueError(f"Invalid currency or period on row {line}.")
            scope = (row["currency"], row["period"])
            if context is not None and scope != context:
                raise ValueError(f"Mixed currencies or periods on row {line}.")
            context = scope
            amounts = {key: _number(raw_row[key], key, line) for key in NUMERIC}
            total = amounts["total_quantity"]
            if total is not None and total <= 0:
                raise ValueError(f"Known total_quantity must be positive on row {line}.")
            if total is not None and any(amounts[k] is not None and amounts[k] > total
                                         for k in ("planned_quantity", "reported_quantity")):
                raise ValueError(f"Quantity exceeds total on row {line}.")
            ref = raw_row["source_ref"].strip()
            if (ref and not ID.fullmatch(ref)) or (any(v is not None for v in amounts.values()) and not ref):
                raise ValueError(f"Known measurements require a bounded source_ref on row {line}.")
            row["source_ref"] = ref or None
            row.update({k: format(v, "f") if v is not None else None for k, v in amounts.items()})
            rows.append(row)
    except csv.Error:
        raise ValueError("Malformed CSV quoting or record structure.") from None
    if not rows or context is None:
        raise ValueError("CSV has no work packages.")
    return {"schema_version": "construction_csv_v1", "currency": context[0],
            "period": context[1], "source_authentication": "NOT_VERIFIED",
            "source_sha256": hashlib.sha256(raw).hexdigest(), "rows": rows}


def calculate(snapshot: dict) -> dict:
    """Calculates only from a validated snapshot, never an LLM."""
    rows = snapshot["rows"]
    with localcontext(Context(prec=40, rounding=ROUND_HALF_EVEN)):
        def quantity(row, key):
            return Decimal(row[key]) if row[key] is not None else None

        def weighted(row, key):
            b, v, total = (quantity(row, x) for x in ("budget", key, "total_quantity"))
            return b * v / total if all(x is not None for x in (b, v, total)) and total > 0 else None

        def aggregate(values):
            values = list(values)
            return sum(values, Decimal(0)) if values and all(x is not None for x in values) else None

        def divide(n, d):
            return n / d if n is not None and d is not None and d > 0 else None

        def subtract(a, b):
            return a - b if a is not None and b is not None else None

        pv = aggregate(weighted(r, "planned_quantity") for r in rows)
        ev = aggregate(weighted(r, "reported_quantity") for r in rows)
        ac = aggregate(quantity(r, "actual_cost") for r in rows)
        bac = aggregate(quantity(r, "budget") for r in rows)
        cpi, spi = divide(ev, ac), divide(ev, pv)
        eac = divide(bac, cpi)
        metrics = {"bac": bac, "pv": pv, "ev_reported": ev, "ac": ac, "spi": spi,
                   "cpi": cpi, "sv": subtract(ev, pv), "cv": subtract(ev, ac),
                   "eac_conditional": eac, "etc_conditional": subtract(eac, ac),
                   "vac_conditional": subtract(bac, eac)}
        signals = []
        if spi is not None and spi < 1:
            signals.append({"code": "BEHIND_REPORTED_PLAN", "basis": "SPI < 1",
                            "recommendation": "Review the reported quantities, baseline and dependencies with the planner."})
        if cpi is not None and cpi < 1:
            signals.append({"code": "REPORTED_COST_INEFFICIENCY", "basis": "CPI < 1",
                            "recommendation": "Reconcile cumulative cost, quantities and change orders with the quantity surveyor."})
        if any(v is None for v in (pv, ev, ac, bac)):
            signals.append({"code": "MISSING_INPUTS", "basis": "Incomplete mandatory input coverage",
                            "recommendation": "Collect missing measurements and source documents before using the report."})
        if any(v is not None and abs(v) > Decimal("1e24") for v in metrics.values()):
            signals.append({"code": "OUTSIDE_REPORTABLE_RANGE", "basis": "Derived value exceeds 1e24",
                            "recommendation": "Review extreme ratios and baseline assumptions; extrapolation withheld."})
        return {
            "formula_version": FORMULA_CONTRACT["version"], "formula_sha256": FORMULA_SHA,
            "formula_contract": FORMULA_CONTRACT, "status": "REPORTED_NOT_VERIFIED",
            "currency": snapshot["currency"], "period": snapshot["period"],
            "snapshot_sha256": digest(snapshot),
            "metrics": {k: _out(v) for k, v in metrics.items()},
            "coverage": {k: {"known": sum(r[k] is not None for r in rows), "required": len(rows)}
                         for k in NUMERIC},
            "signals": signals, "completion_probability": None, "completion_date_forecast": None,
            "causal_status": "UNTESTED", "safety_status": "UNKNOWN",
            "requires_human_review": True, "independently_verified": False,
            "publication_authorized": False, "execution_authorized": False,
        }


def inspect(raw: bytes) -> tuple[dict, dict]:
    snapshot = parse_csv(raw)
    return snapshot, calculate(snapshot)
