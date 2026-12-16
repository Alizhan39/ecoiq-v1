"""Read-only Living Mizan research preview over canonical EcoIQ contracts.

Calculations are conditional examples or unverified user observations, never
MeasurementClaims or approved decisions. Religious locators are research leads;
only the existing publication boundary can supply source text.
"""
from __future__ import annotations

from dataclasses import asdict
from decimal import Context, Decimal, localcontext
import re
from typing import Any

from ecoiq_os.foundation_catalog import KPI_CATALOG
from ecoiq_os.formula_registry import (
    FORMULAS_BY_KEY, FormulaRejected, Observation, calculate_formula,
    formula_catalogue_view,
)
from islamic_knowledge.governance_domains import GOVERNANCE_DOMAINS, domain_by_code
from islamic_knowledge.governance_kpi_crosswalk import candidate_kpis_for_domain
from islamic_knowledge.principles import DRAFT_PRINCIPLES
from islamic_knowledge.contracts import assess_definition

VERSION = 'living_mizan_research_v1'

# Analyst questions and hypothetical test inputs, not thresholds or observations.
# Every tuple follows the canonical FormulaSpec input declaration order.
EXAMPLES = {
    'revenue': ((100000,), (110000,), 'Compare how the additional revenue is distributed and what it costs.'),
    'gross_margin': ((100000, 75000), (100000, 70000), 'Check whether savings shift costs to workers or suppliers.'),
    'operating_cash_flow': ((100000, 90000), (100000, 85000), 'Test whether revised cash flows preserve timely payment and essential services.'),
    'liquidity_ratio': ((80000, 100000), (100000, 100000), 'Compare financing and payment arrangements; check repayment risk.'),
    'material_loss_rate': ((200, 1000), (100, 1000), 'Investigate process losses and test a waste prevention intervention.'),
    'energy_intensity': ((5000, 1000), (4000, 1000), 'Test efficiency changes at constant output, with safety and rebound checks.'),
    'water_intensity': ((2000, 1000), (1500, 1000), 'Compare reduced withdrawal, reuse and affected downstream flows.'),
    'asset_utilisation': ((600, 1000), (750, 1000), 'Compare maintenance and scheduling options without overloading workers.'),
    'ghg_intensity': ((50, 1000), (40, 1000), 'Check emission scopes and whether reductions move emissions elsewhere.'),
    'waste_recovery': ((300, 1000), (600, 1000), 'Compare prevention, reuse and recovery including destination of waste.'),
    'freshwater_stress': ((50, 100), (30, 100), 'Evaluate withdrawal against hydrology, ecological flows and competing needs.'),
    'worker_incident_rate': ((10, 100000), (6, 100000), 'Investigate hazards; verify reporting completeness and exposure hours.'),
    'training_hours': ((100, 50), (200, 50), 'Compare equitable training access and actually acquired skills.'),
    'living_wage_coverage': ((60, 100), (90, 100), 'Model pay changes and affordability using a sourced local wage benchmark.'),
    'adjusted_pay_gap': ((3000, 2400), (3000, 2850), 'Investigate comparable roles and defensible pay factors before drawing conclusions.'),
    'fair_procurement': ((12, 20), (18, 20), 'Compare transparent tenders, appeal access and independent review.'),
    'benefit_distribution': ((2000, 10000), (3500, 10000), 'Compare group needs, eligibility and burdens; a larger share is not automatically fair.'),
    'evidence_coverage': ((10, 20), (18, 20), 'Collect traceable observations and verify their actual quality.'),
    'independent_verification': ((5, 20), (15, 20), 'Plan independent checks with qualified reviewers and bound evidence.'),
    'decision_review_coverage': ((4, 10), (9, 10), 'Compare review coverage, reviewer independence and meaningful appeal routes.'),
}

# These are optional, explicit suggestions for manual selection, never a
# classifier that decides applicability. Unmatched language remains unknown.
TOPIC_HINTS = {
    '01': ('procurement', 'governance', 'закупки', 'управление'),
    '02': ('profit', 'business', 'capital', 'прибыль', 'бизнес', 'капитал'),
    '03': ('debt', 'loan', 'finance', 'долг', 'кредит', 'финансы'),
    '04': ('wage', 'salary', 'pay', 'worker', 'employment', 'зарплата', 'оплата', 'работник', 'труд'),
    '05': ('poverty', 'hunger', 'charity', 'бедность', 'голод', 'благотворительность'),
    '06': ('court', 'dispute', 'appeal', 'суд', 'спор', 'апелляция'),
    '07': ('education', 'science', 'school', 'образование', 'наука', 'школа'),
    '08': ('water', 'energy', 'waste', 'pollution', 'environment', 'вода', 'энергия', 'отходы', 'экология'),
    '09': ('family', 'children', 'future generations', 'семья', 'дети', 'поколения'),
    '10': ('ai', 'algorithm', 'technology', 'ии', 'алгоритм', 'технологии'),
    '11': ('policy', 'government', 'public budget', 'политика', 'государство', 'бюджет'),
    '12': ('accountability', 'responsibility', 'ответственность', 'подотчетность'),
}

if set(EXAMPLES) != set(FORMULAS_BY_KEY):
    raise RuntimeError('Living Mizan examples must cover the canonical candidate formulas.')


def catalogue() -> dict[str, Any]:
    return {
        'version': VERSION, 'status': 'RESEARCH_ONLY',
        'domains': [{'code': d.code, 'title': d.operational_title, 'title_ru': d.name_ru,
                     'formula_keys': [x['formula_key'] for x in candidate_kpis_for_domain(d.code)]}
                    for d in GOVERNANCE_DOMAINS],
        'formula_candidates': formula_catalogue_view(),
        'decision_ready': False,
    }


def suggest_domains(situation: str) -> list[str]:
    if not isinstance(situation, str) or len(situation) > 1000:
        raise ValueError('Situation must be at most 1000 characters.')
    words = set(re.findall(r'[^\W_]+', situation.casefold()))
    return [code for code, hints in TOPIC_HINTS.items()
            if any(set(hint.split()) <= words for hint in hints)]


def _inputs(spec, values, period, source_ref):
    if not isinstance(values, dict) or set(values) != {x.key for x in spec.inputs}:
        raise FormulaRejected('Exactly the declared variables must be supplied; use null for unknown.')
    return {x.key: Observation(values[x.key], x.unit, period, source_ref) for x in spec.inputs}


def _substitution(expression, observations):
    return re.sub(r'\b[a-z][a-z0-9_]*\b', lambda m: (
        '(' + str(observations[m.group()].value) + ')' if observations[m.group()].value is not None
        else '[unknown]'), expression)


def _calculation(key, values, period, source, other, other_source, demo):
    spec = FORMULAS_BY_KEY[key]
    baseline = _inputs(spec, values, period, source)
    alternative = _inputs(spec, other, period, other_source)
    first = calculate_formula(spec, baseline)
    second = calculate_formula(spec, alternative)
    first_value, second_value = first['value_decimal'], second['value_decimal']
    delta = None
    change = 'UNKNOWN'
    if first_value is not None and second_value is not None:
        with localcontext(Context(prec=70)):
            difference = Decimal(second_value) - Decimal(first_value)
            delta = str(difference)
            change = 'INCREASE' if difference > 0 else 'DECREASE' if difference < 0 else 'UNCHANGED'
    def detail(result, obs):
        return {**result,
                'status': 'SYNTHETIC_EXAMPLE' if demo and result['value_decimal'] is not None else result['status'],
                'inputs': {k: {**asdict(v), 'value': None if v.value is None else str(v.value)} for k, v in obs.items()},
                'substituted_expression': _substitution(spec.expression, obs)}
    return {
        'formula_key': key, 'title': spec.title, 'expression': spec.expression,
        'baseline': detail(first, baseline), 'alternative': detail(second, alternative),
        'delta_decimal': delta, 'delta_unit': 'percentage points' if spec.output_unit == '%' else spec.output_unit,
        'direction_of_change': change,
        'conditional_comparison_only': True, 'causal_effect_verified': False,
        'uncertainty': 'NOT_ESTIMATED', 'action_to_investigate': EXAMPLES[key][2],
        'interpretation_limit': spec.interpretation_limit,
    }


def analyse(domain_code: str, *, demo: bool = False, observations: dict | None = None,
            situation: str = '', period: str | None = None) -> dict[str, Any]:
    """Explicit domain selection; all links are investigator prompts, not rulings."""
    if type(demo) is not bool or not isinstance(domain_code, str):
        raise ValueError('Invalid preview request.')
    suggestions = suggest_domains(situation)
    domain = domain_by_code(domain_code)
    keys = [x['formula_key'] for x in candidate_kpis_for_domain(domain.code)]
    if demo and observations is not None:
        raise ValueError('Demo and user observations cannot be mixed.')
    if observations and period is None:
        raise ValueError('Reported observations require an explicit period.')
    if period is None:
        period = '2026-01'  # synthetic or unknown inputs only
    if observations is None:
        observations = {}
    if not isinstance(observations, dict) or set(observations) - set(keys):
        raise ValueError('Observations must use formulas in the selected domain.')
    calculations = []
    categories = {kpi.key: kpi.category for kpi in KPI_CATALOG}
    for key in keys:
        spec = FORMULAS_BY_KEY[key]
        names = [x.key for x in spec.inputs]
        if demo:
            before, after, _ = EXAMPLES[key]
            if len(before) != len(names) or len(after) != len(names):
                raise RuntimeError('Example inputs must match their canonical specification.')
            values, other = dict(zip(names, before)), dict(zip(names, after))
            source, other_source = f'synthetic:{key}:baseline', f'synthetic:{key}:scenario'
        elif key in observations:
            item = observations[key]
            if not isinstance(item, dict) or set(item) != {'baseline', 'alternative', 'source_ref', 'alternative_ref'}:
                raise ValueError('Expected baseline, alternative, source_ref and alternative_ref.')
            values, other = item['baseline'], item['alternative']
            source, other_source = item['source_ref'], item['alternative_ref']
        else:
            values = other = dict.fromkeys(names)
            source, other_source = 'missing:baseline', 'missing:scenario'
        calculations.append(_calculation(key, values, period, source, other, other_source, demo))
    topics = set(domain.existing_contract_concepts)
    definitions = [definition for definition in DRAFT_PRINCIPLES if definition.concept in topics]
    refs = domain.quran_hints
    # Deduplicate a single verse with explicit same-start/end metadata.
    unique = {ref.locator: ref for ref in refs}
    return {
        'version': VERSION, 'domain': {'code': domain.code, 'title': domain.operational_title},
        'suggested_domains': suggestions, 'applicability': 'HUMAN_REVIEW_REQUIRED',
        'input_mode': 'SYNTHETIC_INDEPENDENT_EXAMPLES' if demo else 'USER_REPORTED_NOT_VERIFIED',
        'quran_reference_leads': [{'locator': ref.locator, 'surah': ref.surah,
                                  'ayah_start': ref.ayah_start, 'ayah_end': ref.ayah_end or ref.ayah_start,
                                  'source_url': f'https://quran.com/{ref.locator.replace(":", "/")}',
                                  'relationship_status': 'SCHOLAR_REVIEW_PENDING'} for ref in unique.values()],
        'knowledge_review': [{'definition_id': d.id, 'reasons': list(assess_definition(d, {}).reasons)}
                             for d in definitions],
        'commentary': {
            'mizan': {'question': 'Which resource, distribution or system conditions change, and what trade-offs remain?',
                      'formula_keys': keys},
            'maqasid': {'question': 'Who benefits or bears costs? Examine wellbeing, health, dignity, education and livelihoods separately.',
                        'formula_keys': [key for key in keys if categories[key] in ('social', 'justice', 'environmental')],
                        'status': 'AFFECTED_PARTIES_AND_OUTCOMES_NOT_VERIFIED'},
            'amanah': {'question': 'Who has the duty to verify data, consult affected groups, document decisions and correct harms?',
                       'formula_keys': [key for key in keys if categories[key] == 'accountability'],
                       'status': 'ACCOUNTABILITY_NOT_VERIFIED'},
        },
        'audit_questions': list(domain.audit_questions), 'calculations': calculations,
        'next_steps': ['Verify sources, scopes and affected parties.', 'Compare feasible alternatives, costs, safety limits and rights.',
                       'Obtain independent domain and scholarly review; monitor actual outcomes.'],
        'justice_verdict': None, 'shariah_verdict': None, 'decision_ready': False,
        'publication_permitted': False, 'implementation_permitted': False,
        'verified_evidence': False, 'requires_human_review': True,
    }
