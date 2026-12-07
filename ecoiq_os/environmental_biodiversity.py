"""Environmental and biodiversity screening on shared research provenance."""
from dataclasses import dataclass
from math import isfinite

from ecoiq_os.research_contract import Provenance, DataKind, required, digest

# Domain metadata, not measured values or statutory limits.
DOMAIN_METRICS = {
    "climate": ("temperature_anomaly", "degC"),
    "atmosphere": ("pm25_concentration", "ug/m3"),
    "carbon": ("ghg_emissions", "tCO2e"),
    "water": ("water_withdrawal", "m3"),
    "ocean_caspian": ("water_level_elevation", "m"),
    "groundwater": ("groundwater_abstraction", "m3"),
    "soil": ("soil_organic_carbon", "percent"),
    "land": ("disturbed_land", "ha"),
    "forest": ("forest_area", "ha"),
    "biodiversity": ("observed_species_richness", "count"),
    "wildlife": ("surveyed_individuals", "count"),
    "animal_welfare": ("animals_assessed", "count"),
    "plant": ("native_plant_cover", "percent"),
    "pollinator": ("pollinator_observations", "count"),
    "microbial": ("microbial_biomass_carbon", "mg/kg"),
    "ecosystem": ("habitat_area", "ha"),
    "energy": ("energy_use", "MWh"),
    "mineral": ("mineral_extraction", "t"),
    "waste": ("waste_generated", "t"),
    "circular_economy": ("material_reused", "t"),
    "chemical": ("contaminant_concentration", "mg/L"),
    "radiation": ("ambient_dose_rate", "uSv/h"),
    "noise": ("equivalent_sound_level", "dBA"),
    "light_pollution": ("night_sky_radiance", "nW/cm2/sr"),
    "food": ("food_waste", "t"),
    "desertification": ("degraded_land", "ha"),
    "natural_disaster": ("affected_area", "ha"),
    "restoration": ("restored_area_reported", "ha"),
    "natural_capital": ("ecosystem_extent", "ha"),
    "future_generations": ("remaining_resource_stock", "t"),
}

LIFE_GROUPS = (
    "human", "mammal", "bird", "fish", "reptile", "amphibian", "insect",
    "plant", "fungus", "bacterium", "archaeon", "protist",
)
# Functional/ecological labels overlap taxonomic groups and must not be summed.
LIFE_TAGS = ("pollinator", "tree", "soil", "marine", "freshwater", "migratory")


@dataclass(frozen=True)
class EnvironmentalRecord:
    domain: str
    value: float | None
    unit: str
    kind: DataKind
    scope: str
    period: str
    provenance: Provenance | None

    def __post_init__(self):
        required(self.scope, self.period)
        if self.domain not in DOMAIN_METRICS or self.unit != DOMAIN_METRICS[self.domain][1]:
            raise ValueError("Domain or unit mismatch")
        if not isinstance(self.kind, DataKind):
            raise ValueError("Data kind required")
        if self.kind == DataKind.UNAVAILABLE:
            if self.value is not None:
                raise ValueError("Unknown must be null")
            return
        if not isinstance(self.provenance, Provenance):
            raise ValueError("Source required")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not isfinite(self.value):
            raise ValueError("Finite measurement required")
        if self.domain not in ("climate", "ocean_caspian") and self.value < 0:
            raise ValueError("Negative value outside declared metric")
        if self.unit == "percent" and self.value > 100:
            raise ValueError("Percentage outside range")


@dataclass(frozen=True)
class SpeciesSurvey:
    taxon_id: str
    scientific_name: str
    group: str
    scope: str
    period: str
    protocol: str
    effort_unit: str
    effort: float
    detections: int | None
    provenance: Provenance
    tags: tuple[str, ...] = ()

    def __post_init__(self):
        required(self.taxon_id, self.scientific_name, self.scope, self.period,
                 self.protocol, self.effort_unit)
        if self.group not in LIFE_GROUPS or not isinstance(self.tags, tuple) or any(t not in LIFE_TAGS for t in self.tags):
            raise ValueError("Unknown life group or tag")
        if isinstance(self.effort, bool) or not isinstance(self.effort, (int, float)) or not isfinite(self.effort) or self.effort <= 0:
            raise ValueError("Positive survey effort required")
        if self.detections is not None and (type(self.detections) is not int or self.detections < 0):
            raise ValueError("Detection count must be nonnegative integer or null")
        if not isinstance(self.provenance, Provenance):
            raise ValueError("Survey provenance required")


def compare_surveys(before: SpeciesSurvey, after: SpeciesSurvey) -> dict:
    """Detection per unit effort, not a population or extinction estimate."""
    fields = ("taxon_id", "scientific_name", "group", "scope", "protocol", "effort_unit")
    if any(getattr(before, field) != getattr(after, field) for field in fields) or before.period == after.period:
        raise ValueError("Comparable distinct survey periods required")
    a = None if before.detections is None else before.detections / before.effort
    b = None if after.detections is None else after.detections / after.effort
    return {
        "taxon_id": before.taxon_id, "periods": [before.period, after.period],
        "detection_rates": [a, b], "unit": "detections/" + before.effort_unit,
        "relative_change": None if a is None or b is None or a == 0 else (b-a)/a,
        "population_estimate": None, "extinction_risk": None,
        "source_refs": [f"{s.provenance.source_id}:{s.provenance.version}:{s.provenance.content_sha256}"
                        for s in (before, after)],
        "requires_human_review": True, "publication_authorized": False,
    }


def habitat_connectivity(patches, links):
    """Undirected declared connectivity; no inferred wildlife movement."""
    if not 1 <= len(patches) <= 500 or len(links) > 5000:
        raise ValueError("Bounded habitat graph required")
    ids = set(patches)
    if len(ids) != len(patches) or any(not isinstance(p, str) or not p.strip() for p in patches):
        raise ValueError("Unique patch identifiers required")
    import networkx as nx
    graph = nx.Graph()
    graph.add_nodes_from(patches)
    for a, b in links:
        if a not in ids or b not in ids or a == b:
            raise ValueError("Invalid habitat link")
        graph.add_edge(a, b)
    components = sorted((sorted(c) for c in nx.connected_components(graph)), key=lambda c: (-len(c), c))
    return {"components": components, "largest_component_fraction": len(components[0])/len(ids),
            "graph_sha256": digest({"patches": sorted(ids), "links": sorted(tuple(sorted(e)) for e in graph.edges)}),
            "movement_probability": None, "requires_human_review": True,
            "publication_authorized": False}
