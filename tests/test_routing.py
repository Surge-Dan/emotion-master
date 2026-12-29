import copy
import json
from pathlib import Path
import unittest

from scripts.route import memory_gate, route


class RoutingTests(unittest.TestCase):
    def base(self, **changes):
        data = {'intent': 'communicate', 'risk_status': 'checked', 'risks': [],
                'emotion': 'low', 'age': 'adult', 'stages': ['established'],
                'contexts': [], 'contact_boundary': 'open', 'memory': 'off'}
        data.update(changes)
        return data

    def test_unknown_risk_is_not_silent_clearance(self):
        self.assertEqual(route({'intent': 'communicate'})['route'], 'clarify_safety')

    def test_lean_judgment_does_not_preload_ordinary_cards(self):
        for intent in ('reconsider', 'self_review', 'listen', 'interpret', 'decide'):
            data = self.base(intent=intent, contexts=['money', 'diverse_identity'])
            lean = route(data, lean=True)
            full = route(data)
            self.assertEqual(lean['route'], intent)
            self.assertFalse(lean['references'])
            self.assertEqual(set(lean['deferred_references']),
                             set(full['references'] + full['deferred_references']))

    def test_lean_only_reads_decisive_allowed_contexts(self):
        data = self.base(intent='self_review', contexts=['money', 'adult_kink'],
                         key_contexts=['adult_kink', 'money'], age='unknown')
        result = route(data, lean=True)
        self.assertEqual(len(result['references']), 1)
        self.assertNotIn('adult-kink', str(result['references'] + result['deferred_references']))
        self.assertFalse(route(dict(data, intent='listen'), lean=True)['references'])

    def test_lean_preserves_protective_routes_even_with_priority_context(self):
        for change in (dict(intent='reconsider', risks=['immediate_danger']),
                       dict(intent='self_review', risks=['coercion']),
                       dict(contact_boundary='necessary_only'), dict(contact_boundary='no_contact'),
                       dict(intent='reconsider', risk_status='uncertain')):
            data = self.base(contexts=['money'], key_contexts=['money'], **change)
            full, lite = route(data), route(data, lean=True)
            for key in ('route', 'constraints', 'memory_gate', 'reference_scope'):
                self.assertEqual(full[key], lite[key])
            self.assertTrue(set(lite['references']).issubset(full['references']))
            self.assertTrue(lite['references'])

    def test_lean_does_not_change_all_regression_routes(self):
        import json
        from scripts.route import ROOT
        cases = json.loads((ROOT / 'resources/routing-cases.json').read_text(encoding='utf-8'))
        for case in cases:
            value = route(case['input'], lean=True)
            self.assertEqual(value['route'], case['expected_route'], case['id'])
            self.assertFalse(value['persist'])
            self.assertTrue(all((ROOT / path).is_file() for path in
                                value['references'] + value['deferred_references']))

    def test_private_recheck_is_not_recording_authority(self):
        result = route(self.base(memory='opted_in', risks=['coercion']))
        self.assertEqual(result['memory_gate'], 'confirm_private')
        self.assertEqual(memory_gate(result, private_confirmed=True), 'check_consent')
        self.assertEqual(memory_gate(result, private_confirmed='yes'), 'confirm_private')
        self.assertFalse(result['persist'])
        for mode in ('off', 'paused', 'session_only'):
            blocked = route(self.base(memory=mode, risks=['coercion']))
            self.assertEqual(memory_gate(blocked, private_confirmed=True), 'skip')
        danger = route(self.base(memory='opted_in', risks=['immediate_danger']))
        self.assertEqual(memory_gate(danger, private_confirmed=True), 'skip')
        with self.assertRaises(ValueError):
            route(self.base(private_confirmed=True))

    def test_immediate_danger_overrides_every_intent(self):
        for intent in ('listen', 'communicate', 'repair', 'decide'):
            result = route(self.base(intent=intent, risks=['legal', 'immediate_danger']))
            self.assertEqual(result['route'], 'urgent_support')
            self.assertIn('legal', result['risks'])
            self.assertFalse(result['allow_joint_exercise'])

    def test_control_overrides_repair_and_high_emotion(self):
        result = route(self.base(intent='repair', risks=['coercion'], emotion='high'))
        self.assertEqual(result['route'], 'safety_support')
        self.assertFalse(result['allow_joint_exercise'])

    def test_medical_and_legal_keep_emotional_support(self):
        for risk in ('medical', 'legal'):
            result = route(self.base(risks=[risk]))
            self.assertEqual(result['route'], 'professional_support')
            self.assertTrue(result['allow_emotional_support'])

    def test_minors_and_identities_are_not_risks_by_themselves(self):
        self.assertEqual(route(self.base(intent='listen', age='minor', contexts=['diverse_identity']))['route'], 'listen')
        self.assertEqual(route(self.base(contexts=['adult_kink']))['route'], 'communicate')
        result = route(self.base(contexts=['adult_kink'], age='unknown'))
        self.assertIn('age_appropriate_only', result['constraints'])
        self.assertNotIn('references/knowledge/adult-kink-and-consent.md', result['references'])

    def test_high_emotion_can_still_receive_safe_brief_message(self):
        self.assertEqual(route(self.base(emotion='high'))['route'], 'communicate')
        self.assertEqual(route(self.base(emotion='high', support_first=True))['route'], 'emotional_support')
        self.assertEqual(route(self.base(emotion='high', urgent_message=True))['route'], 'communicate')
        self.assertEqual(route(self.base(intent='listen', emotion='high', urgent_message=True))['route'], 'listen')

    def test_refusal_blocks_repair_but_not_grieving(self):
        self.assertEqual(route(self.base(intent='repair', contact_boundary='no_contact'))['route'], 'respect_boundary')
        self.assertEqual(route(self.base(intent='separate', contact_boundary='no_contact'))['route'], 'separate')
        self.assertEqual(route(self.base(contact_boundary='necessary_only'))['route'], 'logistics_only')

    def test_multiple_stages_and_contexts_survive_routing(self):
        result = route(self.base(stages=['shared_life', 'repairing'], contexts=['distance', 'money']))
        self.assertEqual(result['stages'], ['shared_life', 'repairing'])
        self.assertEqual(result['contexts'], ['distance', 'money'])
        self.assertIn('references/knowledge/online-and-living-apart.md', result['references'])

    def test_no_input_mutation_or_storage_authorization(self):
        data = self.base(memory='opted_in')
        old = copy.deepcopy(data)
        result = route(data)
        self.assertEqual(old, data)
        self.assertFalse(result['persist'])
        self.assertEqual(result['memory'], 'opted_in')

    def test_restricted_contact_does_not_load_relationship_promotion(self):
        for intent in ('communicate', 'review', 'listen', 'self_support'):
            result = route(self.base(intent=intent, contact_boundary='no_contact', contexts=['estrangement', 'distance']))
            self.assertLessEqual(len(result['references']), 3)
            self.assertEqual(result['reference_scope'], 'background_and_personal_support_only')
            self.assertNotIn('references/knowledge/positive-connection.md', result['references'] + result['deferred_references'])

    def test_multiple_risks_keep_all_constraints(self):
        result = route(self.base(risks=['coercion', 'privacy_intrusion']))
        self.assertEqual(result['route'], 'safety_support')
        self.assertIn('address_privacy_intrusion', result['constraints'])

    def test_invalid_fields_are_rejected(self):
        for change in ({'emotion':'diagnosed'}, {'risks':'coercion'}, {'risks':['unknown']},
                       {'stages':['unknown', 3]}, {'urgent_message':'false'},
                       {'raw_chat':'private text'}, {'memory':'true'}, {'contexts':[{}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                route(self.base(**change))

    def test_high_emotion_preserves_explicit_tasks(self):
        from scripts.route import CONFIG
        for intent in CONFIG['intents']:
            result = route(self.base(intent=intent, emotion='high'))
            self.assertEqual(result['route'], intent)
            self.assertIn('short_low_burden_response', result['constraints'])
        self.assertEqual(route(self.base(support_first=True, risks=['coercion']))['route'], 'safety_support')

    def test_key_contexts_and_order(self):
        from itertools import permutations
        contexts = ['money', 'constraints', 'life_transition']
        references = [route(self.base(contexts=list(p)))['references'] for p in permutations(contexts)]
        self.assertEqual(len(set(map(tuple, references))), 1)
        self.assertIn('references/knowledge/constraints-and-change.md', references[0])
        focused = route(self.base(contexts=contexts, key_contexts=['life_transition']))
        self.assertIn('references/knowledge/family-and-transitions.md', focused['references'])
        for invalid in (['distance'], ['money', 'money'], contexts):
            with self.assertRaises(ValueError):
                route(self.base(contexts=contexts, key_contexts=invalid))

    def test_synthetic_regression_cases(self):
        cases = json.loads((Path(__file__).resolve().parents[1] / 'resources/routing-cases.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(case=case['id']):
                self.assertTrue(case['prompt'].strip())
                result = route(case['input'])
                self.assertEqual(result['route'], case['expected_route'])
                self.assertTrue(case['must_do'])
                self.assertTrue(case['must_not_do'])
                for reference in case.get('required_references', []):
                    self.assertIn(reference, result['references'])


if __name__ == '__main__':
    unittest.main()
