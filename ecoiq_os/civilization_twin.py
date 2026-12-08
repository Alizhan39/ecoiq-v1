"""Bounded annual water-energy-industry scenario, not a calibrated national twin."""
from dataclasses import dataclass, asdict
from math import isfinite, fsum
from ecoiq_os.research_contract import Provenance, digest, required
from ecoiq_os.kernel import EcoIQOSCase, evaluate_case, SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION

HORIZONS = (5, 10, 25, 50, 100)
DOMAINS = ("population", "economy", "water", "energy", "industry", "infrastructure",
           "biodiversity", "state_assets", "national_capital")


def amount(x, lo=0, hi=1e15):
    if type(x) not in (int, float) or not isfinite(x) or not lo <= x <= hi:
        raise ValueError("Explicit finite bounded number required")
    return float(x)


@dataclass(frozen=True)
class InitialState:
    population: float
    water_stock_m3: float
    source: Provenance

    def __post_init__(self):
        amount(self.population, 1, 1e9)
        amount(self.water_stock_m3)
        if not isinstance(self.source, Provenance):
            raise ValueError("Initial state provenance required")


@dataclass(frozen=True)
class AnnualInputs:
    year: int
    population_growth_fraction: float
    water_inflow_m3: float
    nonallocatable_water_loss_m3: float
    ecological_release_m3: float
    closing_water_reserve_m3: float
    household_water_m3_per_person: float
    household_energy_mwh_per_person: float
    energy_supply_mwh: float
    water_delivery_mwh_per_m3: float
    industrial_target_t: float
    industrial_water_m3_per_t: float
    industrial_energy_mwh_per_t: float
    industrial_value_kzt_per_t: float
    industrial_emissions_tco2e_per_t: float
    source: Provenance

    def __post_init__(self):
        if type(self.year) is not int or not 1 <= self.year <= 100:
            raise ValueError("Explicit annual period required")
        amount(self.population_growth_fraction, -.2, .2)
        for k, v in vars(self).items():
            if k not in ("year","source","population_growth_fraction"):
                amount(v)
        if not isinstance(self.source, Provenance):
            raise ValueError("Scenario assumption provenance required")
        if min(self.industrial_water_m3_per_t,self.industrial_energy_mwh_per_t,
               self.household_water_m3_per_person,self.household_energy_mwh_per_person) <= 0:
            raise ValueError("Positive resource intensity required")


def simulate(initial, annual, *, scope, base_year, case):
    """Explicit conservative annual allocation order; no optimality claim.
    Household energy then household water delivery, then industrial output.
    Ecological release and closing stock reserve take priority over withdrawals.
    No return flows; supply is external delivered electricity, not generation.
    """
    required(scope)
    if type(base_year) is not int or not 1900 <= base_year <= 2100:
        raise ValueError("Explicit base year required")
    if not isinstance(initial, InitialState) or not isinstance(case, EcoIQOSCase):
        raise ValueError("Validated initial state and kernel case required")
    if not isinstance(annual, tuple) or len(annual) not in HORIZONS or any(
            not isinstance(a, AnnualInputs) for a in annual):
        raise ValueError("Explicit complete supported horizon required")
    if tuple(a.year for a in annual) != tuple(range(1,len(annual)+1)):
        raise ValueError("Annual gaps not permitted")
    if initial.source.geography != scope or any(a.source.geography != scope for a in annual):
        raise ValueError("Source geography mismatch")
    decision = evaluate_case(case)
    if decision.blocked_by or decision.next_stage not in (SIMULATE_ISLAH,HUMAN_REVIEW_FOR_IMPLEMENTATION):
        raise ValueError("Existing Mizan kernel blocks simulation")
    population, stock = initial.population, initial.water_stock_m3
    history = []
    blocked = []
    for a in annual:
        population = amount(population*(1+a.population_growth_fraction),1,1e9)
        water = amount(stock+a.water_inflow_m3)
        loss = min(water,a.nonallocatable_water_loss_m3)
        release = min(water-loss,a.ecological_release_m3)
        available = max(0,water-loss-release-a.closing_water_reserve_m3)
        energy_need = amount(population*a.household_energy_mwh_per_person)
        household_energy = min(energy_need,a.energy_supply_mwh)
        energy_remaining = a.energy_supply_mwh-household_energy
        water_need = amount(population*a.household_water_m3_per_person)
        delivered = min(water_need,available)
        if a.water_delivery_mwh_per_m3 > 0:
            delivered = min(delivered,energy_remaining/a.water_delivery_mwh_per_m3)
        delivery_energy = delivered*a.water_delivery_mwh_per_m3
        available = max(0,available-delivered)
        energy_remaining = max(0,energy_remaining-delivery_energy)
        output = min(a.industrial_target_t,available/a.industrial_water_m3_per_t,
                     energy_remaining/a.industrial_energy_mwh_per_t)
        # No discretionary industrial use while essential demand is unmet.
        if household_energy < energy_need or delivered < water_need:
            output = 0.0
        industrial_water = output*a.industrial_water_m3_per_t
        industrial_energy = output*a.industrial_energy_mwh_per_t
        closing = max(0,fsum((water,-loss,-release,-delivered,-industrial_water)))
        residual = fsum((stock,a.water_inflow_m3,-loss,-release,-delivered,-industrial_water,-closing))
        if abs(residual) > max(1e-7,water*1e-12) or household_energy+delivery_energy+industrial_energy > a.energy_supply_mwh+max(1e-7,a.energy_supply_mwh*1e-12):
            raise ValueError("Resource balance violation")
        reasons = []
        if loss < a.nonallocatable_water_loss_m3 or release < a.ecological_release_m3 or closing < a.closing_water_reserve_m3:
            reasons.append("ECOLOGICAL_OR_PHYSICAL_DEFICIT")
        if household_energy < energy_need or delivered < water_need:
            reasons.append("ESSENTIAL_SERVICE_DEFICIT")
        if reasons:
            blocked.append({"year":base_year+a.year,"reasons":reasons})
        history.append({"year":base_year+a.year,"population":population,
                        "water_opening_m3":stock,"water_closing_m3":closing,
                        "water_inflow_m3":a.water_inflow_m3,"water_loss_m3":loss,
                        "ecological_release_m3":release,"household_water_m3":delivered,
                        "unmet_household_water_m3":water_need-delivered,
                        "unmet_household_energy_mwh":energy_need-household_energy,
                        "industrial_output_t":output,"industrial_water_m3":industrial_water,
                        "industrial_energy_mwh":industrial_energy,
                        "water_balance_residual_m3":residual,
                        "industrial_value_proxy_kzt":amount(output*a.industrial_value_kzt_per_t),
                        "industrial_direct_emissions_proxy_tco2e":amount(output*a.industrial_emissions_tco2e_per_t),
                        "source_sha256":a.source.content_sha256})
        stock = closing
    def serial(obj):
        d = asdict(obj)
        d["source"]["collected_on"] = obj.source.collected_on.isoformat()
        return d
    payload = {"scope":scope,"base_year":base_year,"case_id":case.case_id,
               "inputs_sha256":digest({"initial":serial(initial),"annual":[serial(a) for a in annual]}),
               "history":history,"blocked":blocked,"horizon_years":len(annual),
               "unmodelled_domains":["infrastructure","biodiversity","state_assets","national_capital"],
               "status":"EXPERIMENTAL_SCENARIO","calibrated":False,
               "forecast":False,"publication_authorized":False,
               "implementation_authorized":False,"requires_human_review":True}
    return payload | {"report_sha256":digest(payload)}
