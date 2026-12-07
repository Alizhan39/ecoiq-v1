"""Offline GIS foundation: public layers, geodesic screening and bounded allocation.

Coordinates use WGS84 longitude/latitude. This is not a calibrated national twin.
Source identity, access permissions and geospatial accuracy must be verified by
trusted ingestion adapters before use. No remote fetches or production writes.
"""
from dataclasses import dataclass
from math import atan2, cos, isfinite, radians, sin, sqrt

from ecoiq_os.research_contract import DataKind, Provenance, required

LAYERS = (
    "settlements", "population", "rivers", "lakes", "reservoirs",
    "groundwater", "agricultural_land", "pastures", "forests", "mountains",
    "deserts", "industrial_facilities", "oil_gas_fields", "mineral_deposits",
    "power_plants", "electricity_grid", "pipelines", "railways", "roads",
    "protected_areas", "wildlife_corridors", "pollution_sources",
    "water_infrastructure", "renewable_energy",
)
# Sensitive details cannot be exported through this public-point adapter.
PUBLIC_POINT_LAYERS = frozenset(("settlements", "lakes", "mountains"))
EARTH_RADIUS_KM = 6371.0088


def finite_number(value, lower, upper):
    if (type(value) not in (int, float) or not isfinite(value)
            or not lower <= value <= upper):
        raise ValueError("Invalid bounded numerical value")
    return float(value)


@dataclass(frozen=True)
class Location:
    longitude: float
    latitude: float

    def __post_init__(self):
        finite_number(self.longitude, -180, 180)
        finite_number(self.latitude, -90, 90)


def distance_km(a: Location, b: Location) -> float:
    """Spherical great-circle distance, not network distance or travel time."""
    if not isinstance(a, Location) or not isinstance(b, Location):
        raise ValueError("WGS84 points required")
    p, q = radians(a.latitude), radians(b.latitude)
    dlat = q - p
    dlon = radians(b.longitude - a.longitude)
    h = sin(dlat / 2)**2 + cos(p)*cos(q)*sin(dlon / 2)**2
    h = min(1.0, max(0.0, h))
    return 2 * EARTH_RADIUS_KM * atan2(sqrt(h), sqrt(1-h))


@dataclass(frozen=True)
class GeoAsset:
    key: str
    name: str
    layer: str
    location: Location
    provenance: Provenance
    kind: DataKind
    publicly_releasable: bool = False

    def __post_init__(self):
        required(self.key, self.name)
        if self.layer not in LAYERS or not isinstance(self.location, Location):
            raise ValueError("Unknown layer or invalid geometry")
        if not isinstance(self.provenance, Provenance):
            raise ValueError("Provenance required")
        if self.kind not in (DataKind.OBSERVED, DataKind.ESTIMATED, DataKind.SIMULATED):
            raise ValueError("Known geometry data kind required")
        if type(self.publicly_releasable) is not bool:
            raise ValueError("Explicit disclosure flag required")


def public_geojson(assets):
    """Serialize only explicitly public low-sensitivity point layers."""
    features, seen = [], set()
    for index, asset in enumerate(assets):
        if index >= 10000:
            raise ValueError("Bounded export required")
        if not isinstance(asset, GeoAsset) or asset.key in seen:
            raise ValueError("Unique validated asset required")
        seen.add(asset.key)
        if (not asset.publicly_releasable or asset.layer not in PUBLIC_POINT_LAYERS
                or asset.kind != DataKind.OBSERVED):
            continue
        features.append({"type": "Feature", "id": asset.key,
                         "geometry": {"type": "Point",
                                      "coordinates": [asset.location.longitude, asset.location.latitude]},
                         "properties": {"name": asset.name, "layer": asset.layer,
                                        "source_id": asset.provenance.source_id,
                                        "source_version": asset.provenance.version,
                                        "source_sha256": asset.provenance.content_sha256,
                                        "data_kind": asset.kind.value}})
    return {"type": "FeatureCollection", "features": features}


@dataclass(frozen=True)
class DemandPoint:
    key: str
    location: Location
    demand: float | None
    provenance: Provenance

    def __post_init__(self):
        required(self.key)
        if not isinstance(self.location, Location) or not isinstance(self.provenance, Provenance):
            raise ValueError("Location and source required")
        if self.demand is not None:
            finite_number(self.demand, 0, 1e12)


@dataclass(frozen=True)
class SupplyPoint:
    key: str
    location: Location
    capacity: float | None
    ecological_reserve: float | None
    permitted: bool | None
    provenance: Provenance

    def __post_init__(self):
        required(self.key)
        if not isinstance(self.location, Location) or not isinstance(self.provenance, Provenance):
            raise ValueError("Location and source required")
        for value in (self.capacity, self.ecological_reserve):
            if value is not None:
                finite_number(value, 0, 1e12)
        if self.permitted is not None and type(self.permitted) is not bool:
            raise ValueError("Explicit permission status required")


def allocate_resource(demands, supplies, *, unit, period, max_distance_km):
    """Minimise unmet demand first, then quantity-distance.

    Synthetic/declared resource budget; no hydraulic, terrain, legal or cost
    validation. Distance is only a proxy. Ecological reserve is not allocated.
    """
    required(unit, period)
    radius = finite_number(max_distance_km, 0, 20020)
    demands, supplies = tuple(demands), tuple(supplies)
    if not 1 <= len(demands) <= 100 or not 1 <= len(supplies) <= 100:
        raise ValueError("Bounded scenario required")
    if any(not isinstance(d, DemandPoint) for d in demands) or any(
            not isinstance(s, SupplyPoint) for s in supplies):
        raise ValueError("Validated scenario points required")
    if len({d.key for d in demands}) != len(demands) or len(
            {s.key for s in supplies}) != len(supplies):
        raise ValueError("Duplicate point")
    if any(d.demand is None for d in demands) or any(
            s.permitted is None or s.capacity is None or s.ecological_reserve is None
            for s in supplies):
        return {"status": "INSUFFICIENT_DATA", "allocations": None,
                "implementation_authorized": False, "publication_authorized": False}
    if any(s.ecological_reserve > s.capacity for s in supplies):
        return {"status": "ECOLOGICAL_RESERVE_DEFICIT", "allocations": None,
                "implementation_authorized": False, "publication_authorized": False}
    import numpy as np
    from scipy.optimize import linprog
    edges = [(i, j, distance_km(d.location, s.location))
             for i, d in enumerate(demands) for j, s in enumerate(supplies)
             if s.permitted and distance_km(d.location, s.location) <= radius]
    n, m, e = len(demands), len(supplies), len(edges)
    # Variables are edge quantities and one unmet quantity per demand.
    aeq = np.zeros((n, e+n))
    aub = np.zeros((m, e+n))
    for k, (i, j, _) in enumerate(edges):
        aeq[i, k] = 1
        aub[j, k] = 1
    aeq[:, e:] = np.eye(n)
    needs = np.array([d.demand for d in demands], dtype=float)
    available = np.array([s.capacity-s.ecological_reserve for s in supplies])
    objective = np.r_[np.zeros(e), np.ones(n)]
    opts = {"time_limit": 10.0}
    first = linprog(objective, A_ub=aub, b_ub=available, A_eq=aeq,
                    b_eq=needs, bounds=(0, None), method="highs", options=opts)
    def failed():
        return {"status": "NO_VERIFIED_SOLUTION", "allocations": None,
                "implementation_authorized": False, "publication_authorized": False}
    if not first.success:
        return failed()
    second = linprog(np.r_[[v for _, _, v in edges], np.zeros(n)],
                     A_ub=aub, b_ub=available,
                     A_eq=np.vstack([aeq, objective]), b_eq=np.r_[needs, first.fun],
                     bounds=(0, None), method="highs", options=opts)
    if not second.success or not np.isfinite(second.x).all():
        return failed()
    x = second.x
    if (np.any(x < -1e-7) or np.any(aub @ x > available + 1e-6)
            or not np.allclose(aeq @ x, needs, atol=1e-6, rtol=0)
            or abs(objective @ x - first.fun) > 1e-6):
        return failed()
    return {"status": "MODELLED_EXPERIMENTAL", "unit": unit, "period": period,
            "allocations": [{"demand": demands[i].key, "supply": supplies[j].key,
                             "quantity": float(x[k]), "distance_km": dist}
                            for k, (i, j, dist) in enumerate(edges) if x[k] > 1e-7],
            "unmet": {d.key: float(x[e+i]) for i, d in enumerate(demands)},
            "source_hashes": [p.provenance.content_sha256 for p in demands+supplies],
            "requires_human_review": True, "implementation_authorized": False,
            "publication_authorized": False}
