"""Living Mizan video briefs: verified arithmetic stays out of generative video.

Research-only: no generation, network calls or publication at plan creation.
Provider prompts use a closed vocabulary of generic illustrative environments.
"""
from __future__ import annotations

from ecoiq_os.living_mizan import VERSION, analyse
from islamic_knowledge.governance_domains import GOVERNANCE_DOMAINS

VIDEO_VERSION = 'living_mizan_video_v1'
SCENE_SECONDS = 5
CLOUD_MODELS = ('wan3.0-video', 'wan3.0-video-prime')

# Fixed illustrative environments. No project, geography, user description,
# observation value, source identifier or Quran text enters the video generator.
ENVIRONMENTS = {
    '01': 'A neutral public meeting room with empty chairs around a conference table',
    '02': 'A generic warehouse and distribution centre with stacked unbranded boxes',
    '03': 'An anonymous office desk with closed folders and a calculator',
    '04': 'A generic workshop with orderly equipment, empty workstations and natural light',
    '05': 'A neutral community assistance centre with unmarked food supplies',
    '06': 'An empty neutral hearing room, tables and chairs viewed from the rear',
    '07': 'A quiet school classroom, empty desks and closed notebooks',
    '08': 'A representative water treatment landscape with pipes, reservoirs and greenery',
    '09': 'A neighbourhood park with trees, paths and unbranded buildings in the distance',
    '10': 'An abstract but photorealistic data centre aisle with unbranded server racks',
    '11': 'A neutral urban infrastructure setting, public transit and walkways viewed from afar',
    '12': 'A quiet records archive with neatly organized closed unmarked folders',
}

if set(ENVIRONMENTS) != {d.code for d in GOVERNANCE_DOMAINS}:
    raise RuntimeError('Each governance domain needs a representative environment.')


def broll_prompt(domain_code: str) -> str:
    return (ENVIRONMENTS[domain_code] + '. Five-second cinematic establishing shot, slow steady camera, '
            'natural lighting, dark graphite and restrained emerald-blue accents, neutral observational tone. '
            'Fictional representative location, not actual footage of any entity. No faces, visible people, '
            'legible text, numbers, charts, logos, watermarks, religious imagery or audio.')


def cloud_payload(domain_code: str, model: str = CLOUD_MODELS[0]) -> dict:
    if model not in CLOUD_MODELS:
        raise ValueError('Unsupported cloud model; choose an explicitly supported WAN model.')
    return {'model': model, 'input': {'prompt': broll_prompt(domain_code)},
            'parameters': {'resolution': '720P', 'ratio': '16:9', 'duration': SCENE_SECONDS,
                           'audio': False, 'prompt_extend': False}}


def build_video_plan(result: dict, formula_key: str) -> dict:
    """Only call with the server-computed result, never a client's result JSON."""
    if result.get('version') != VERSION or result.get('publication_permitted') is not False:
        raise ValueError('Preview result is required.')
    matching = [row for row in result['calculations'] if row['formula_key'] == formula_key]
    if len(matching) != 1:
        raise ValueError('Select one formula from the selected domain.')
    row = matching[0]
    baseline, alternative = row['baseline'], row['alternative']
    mode = ('ILLUSTRATIVE SYNTHETIC SCENARIO' if result['input_mode'] == 'SYNTHETIC_INDEPENDENT_EXAMPLES'
            else 'USER-REPORTED INPUTS — NOT VERIFIED')
    props = {
        'topic': result['domain']['title'], 'metric': row['title'],
        'mode': mode, 'expression': row['expression'],
        'baseline': baseline['value_decimal'], 'alternative': alternative['value_decimal'],
        'unit': baseline['unit'], 'delta': row['delta_decimal'], 'deltaUnit': row['delta_unit'],
        'period': baseline['period'],
        'baselineSources': baseline['source_identifiers'], 'alternativeSources': alternative['source_identifiers'],
        'baselineCalculation': baseline['substituted_expression'],
        'alternativeCalculation': alternative['substituted_expression'],
        'mizan': result['commentary']['mizan']['question'],
        'maqasid': result['commentary']['maqasid']['question'],
        'amanah': result['commentary']['amanah']['question'],
        'nextAction': row['action_to_investigate'], 'limitation': row['interpretation_limit'],
        'referenceLeads': [lead['locator'] for lead in result['quran_reference_leads']],
        'formulaVersion': baseline['formula_version'], 'brollFile': '',
    }
    return {
        'version': VIDEO_VERSION, 'status': 'STORYBOARD_READY_NOT_RENDERED',
        'domain_code': result['domain']['code'], 'formula_key': formula_key,
        'duration_seconds': 30, 'video_generated': False, 'provider_called': False,
        'publication_permitted': False, 'human_review_required': True,
        'cloud_model': CLOUD_MODELS[0], 'local_model': 'Wan2.2-TI2V-5B',
        'provider_payload': cloud_payload(result['domain']['code']),
        'scenes': [
            {'start_seconds': 0, 'duration_seconds': 5, 'visual': 'OPTIONAL_SYNTHETIC_BROLL',
             'overlay': 'Topic and research-only label'},
            {'start_seconds': 5, 'duration_seconds': 9, 'visual': 'DETERMINISTIC_FORMULA_COMPARISON',
             'overlay': 'Formula, before, proposed after, delta, unit, period and source identifiers'},
            {'start_seconds': 14, 'duration_seconds': 9, 'visual': 'DETERMINISTIC_CONTEXT',
             'overlay': 'Mizan, Maqasid, Amanah and Quran reference research leads (scholar review pending)'},
            {'start_seconds': 23, 'duration_seconds': 7, 'visual': 'DETERMINISTIC_ISLAH',
             'overlay': 'Action to investigate, limitations and human review requirement'},
        ],
        'remotion_composition': 'LivingMizanResearchBrief', 'remotion_props': props,
        'external_transfer': 'FIXED_GENERIC_BROLL_PROMPT_ONLY',
    }


def demo_plan(domain_code: str, formula_key: str) -> dict:
    return build_video_plan(analyse(domain_code, demo=True), formula_key)
