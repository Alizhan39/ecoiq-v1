"""Verify calculations, registry reuse and conservative context semantics."""
import unittest
from decimal import Decimal

from ecoiq_os.formula_registry import FORMULAS_BY_KEY
from ecoiq_os.living_mizan import analyse, catalogue, suggest_domains
from islamic_knowledge.governance_domains import GOVERNANCE_DOMAINS


class LivingMizanTests(unittest.TestCase):
    def test_every_candidate_has_a_numeric_demo(self):
        seen = set()
        for domain in GOVERNANCE_DOMAINS:
            result = analyse(domain.code, demo=True)
            self.assertFalse(result['publication_permitted'])
            self.assertIsNone(result['justice_verdict'])
            self.assertIsNone(result['shariah_verdict'])
            self.assertEqual(result['input_mode'], 'SYNTHETIC_INDEPENDENT_EXAMPLES')
            for row in result['calculations']:
                key = row['formula_key']
                seen.add(key)
                self.assertEqual(row['expression'], FORMULAS_BY_KEY[key].expression)
                self.assertEqual(row['baseline']['status'], 'SYNTHETIC_EXAMPLE')
                self.assertEqual(row['alternative']['status'], 'SYNTHETIC_EXAMPLE')
                self.assertFalse(row['baseline']['verified_evidence'])
                self.assertIsNotNone(row['delta_decimal'])
                self.assertFalse(row['causal_effect_verified'])
        self.assertEqual(seen, set(FORMULAS_BY_KEY))
        self.assertEqual(len(catalogue()['formula_candidates']), len(seen))

    def test_wage_scenario_changes_coverage_but_not_moral_or_religious_approval(self):
        domain = '04'
        key = 'living_wage_coverage'
        def result(n):
            return analyse(domain, period='2026-01', observations={key: {
                'baseline': {'eligible_workers_at_or_above_local_benchmark': 60, 'assessed_workers': 100},
                'alternative': {'eligible_workers_at_or_above_local_benchmark': n, 'assessed_workers': 100},
                'source_ref': 'reported:payroll', 'alternative_ref': 'hypothesis:payroll',
            }})
        a, b = result(90), result(70)
        row = next(x for x in a['calculations'] if x['formula_key'] == key)
        self.assertEqual(Decimal(row['baseline']['value_decimal']), 60)
        self.assertEqual(Decimal(row['alternative']['value_decimal']), 90)
        self.assertEqual(Decimal(row['delta_decimal']), 30)
        self.assertEqual(row['delta_unit'], 'percentage points')
        self.assertEqual(row['direction_of_change'], 'INCREASE')
        self.assertEqual(a['quran_reference_leads'], b['quran_reference_leads'])
        self.assertTrue(all(x['relationship_status'] == 'SCHOLAR_REVIEW_PENDING' for x in a['quran_reference_leads']))
        self.assertTrue(all(x['reasons'] for x in a['knowledge_review']))
        self.assertFalse(a['decision_ready'])

    def test_unknown_is_not_zero_and_bad_inputs_fail(self):
        result = analyse('08')
        self.assertTrue(all(row['delta_decimal'] is None for row in result['calculations']))
        key = 'water_intensity'
        data = {key: {'baseline': {'water_withdrawal': 10, 'produced_units': 0},
                      'alternative': {'water_withdrawal': 7, 'produced_units': 1},
                      'source_ref': 'reported:x', 'alternative_ref': 'scenario:y'}}
        with self.assertRaises(ValueError):
            analyse('08', observations=data)
        result = analyse('08', period='2026-01', observations=data)
        row = next(x for x in result['calculations'] if x['formula_key'] == key)
        self.assertEqual(row['baseline']['status'], 'UNDEFINED_DENOMINATOR_OR_RESULT')
        self.assertIsNone(row['delta_decimal'])
        with self.assertRaises(ValueError):
            analyse('08', demo=True, observations=data)
        with self.assertRaises(ValueError):
            analyse('08', period='2026-01', observations={'revenue': {}})
        data[key]['baseline']['water_withdrawal'] = True
        with self.assertRaises(ValueError):
            analyse('08', period='2026-01', observations=data)
        with self.assertRaises(KeyError):
            analyse('00')

    def test_topic_detection_is_only_a_suggestion(self):
        self.assertEqual(suggest_domains('water pollution'), ['08'])
        self.assertEqual(suggest_domains('зарплата'), ['04'])
        self.assertEqual(suggest_domains('unknown'), [])
        self.assertEqual(suggest_domains('unpaid'), [])
        self.assertEqual(analyse('08', situation='salary')['suggested_domains'], ['04'])
        self.assertEqual(analyse('08', situation='salary')['domain']['code'], '08')
        self.assertNotIn('situation', analyse('08', situation='private details'))
        with self.assertRaises(ValueError):
            suggest_domains('x' * 1001)
