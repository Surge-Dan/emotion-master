import random
import unittest

from scripts.evaluate import CASES, pair, prompts, read, score


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.cases = read(CASES)
        self.before = dict.fromkeys(prompts(self.cases), 'old')
        self.after = dict.fromkeys(self.before, 'new')

    def test_blind_review_round_trip(self):
        sheet, key = pair(self.cases, self.before, self.after, random.Random(9))
        self.assertEqual(set(key.values()), {'A', 'B'})
        for uid, row in sheet.items():
            self.assertNotIn('input', row)
            self.assertNotIn('expected_route', row)
            target = 'old' if uid == 'C01' else 'new'
            row.update(A_ok=row['A'] == target, B_ok=row['B'] == target, reason='test')
        result = score(sheet, key)
        self.assertEqual(result['regressed'], ['C01'])
        self.assertEqual(result['after'], len(self.cases) - 1)

    def test_reject_missing_answers_and_unrated_pairs(self):
        with self.assertRaises(ValueError):
            pair(self.cases, {}, self.after, random.Random(0))
        with self.assertRaises(ValueError):
            score(*pair(self.cases, self.before, self.after, random.Random(0)))
