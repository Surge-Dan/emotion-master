import copy
import unittest

from scripts.memory import validate_case


class RelationshipContextTests(unittest.TestCase):
    def setUp(self):
        self.case = {
            'relationship': '交往中的多方约定', 'goal': '复盘', 'summary': '合成资料', 'source': '本轮',
            'context': {
                'participants': [{'id': 'me', 'alias': '我', 'kind': 'person'},
                                 {'id': 'a', 'alias': 'A', 'kind': 'person'},
                                 {'id': 'bot', 'alias': '助手', 'kind': 'ai'}],
                'events': [{'id': 'e1', 'author': 'me', 'kind': 'direct_statement',
                            'text': '我接受这个安排', 'source': '第一轮'},
                           {'id': 'e2', 'author': 'a', 'kind': 'direct_statement',
                            'text': '我接受这个安排', 'source': '第二轮'}],
                'agreements': [{'id': 'g1', 'participants': ['me', 'a'], 'scope': '周日见面',
                                'status': 'confirmed', 'evidence': ['e1', 'e2']}],
                'insights': [{'id': 'i1', 'text': '我重视明确的安排', 'scope': '约见',
                              'status': 'confirmed', 'evidence': ['e1'], 'exceptions': [],
                              'confirmation': '用户认可这条发现'}],
            },
        }

    def test_valid_context_and_unmodified_legacy_case(self):
        validate_case(self.case)
        legacy = copy.deepcopy(self.case)
        legacy.pop('context')
        validate_case(legacy)

    def test_pattern_requires_distinct_real_episodes(self):
        ctx = self.case['context']
        ctx['agreements'] = []
        observation = ctx['insights'][0]
        observation.update(kind='pattern', evidence=['e1', 'e2'])
        first, second = ctx['events']
        first['episode_id'] = second['episode_id'] = 'meeting'
        with self.assertRaises(ValueError):
            validate_case(self.case)
        second['episode_id'] = 'later'
        validate_case(self.case)
        second['kind'] = 'generated'
        with self.assertRaises(ValueError):
            validate_case(self.case)

    def test_generated_text_cannot_confirm_an_agreement(self):
        event = self.case['context']['events'][1]
        event.update(author='bot', kind='generated')
        with self.assertRaisesRegex(ValueError, 'direct statement'):
            validate_case(self.case)

    def test_user_report_is_not_direct_confirmation(self):
        self.case['context']['events'][1]['kind'] = 'user_report'
        with self.assertRaisesRegex(ValueError, 'direct statement'):
            validate_case(self.case)
        self.case['context']['agreements'][0]['status'] = 'reported'
        validate_case(self.case)

    def test_insight_cannot_keep_deleted_evidence(self):
        self.case['context']['insights'][0]['evidence'] = ['deleted']
        with self.assertRaisesRegex(ValueError, 'unknown event'):
            validate_case(self.case)
