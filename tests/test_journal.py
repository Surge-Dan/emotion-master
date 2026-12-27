import unittest

from scripts.journal import notebook, review, validate


def entry(uid, kind='event', **extra):
    return dict(id=uid, kind=kind, recorded='2026-12-28', text='记录' + uid) | extra


class JournalTests(unittest.TestCase):
    def test_relative_dates_and_expired_plans(self):
        rows = [entry('x', 'plan', text='下周三停课'),
                entry('y', 'plan', text='下个月续签')]
        result = review(rows, '2027-01-07')
        self.assertEqual(result['past'][0]['until'], '2027-01-06')
        self.assertEqual(result['pending'][0]['until'], '2027-01-31')
        self.assertEqual(len(review(rows, '2027-02-01')['past']), 2)

    def test_corrections_and_time_travel(self):
        rows = [entry('x', 'plan'), entry('y', 'event', recorded='2027-01-03', replaces='x')]
        self.assertEqual(len(review(rows, '2027-01-01')['verify']), 1)
        current = review(rows, '2027-01-03')
        self.assertFalse(current['verify'])
        self.assertEqual(current['events'][0]['id'], 'y')

    def test_independent_episodes_and_exceptions(self):
        rows = [entry('a', topic='等消息', episode='first'),
                entry('b', topic='等消息', episode='first'),
                entry('c', 'guess', topic='等消息', episode='maybe')]
        self.assertFalse(review(rows, '2027-01-01')['patterns'])
        rows.extend([entry('d', topic='等消息', episode='second'),
                     entry('e', topic='等消息', episode='third', exception=True)])
        item = review(rows, '2027-01-01')['patterns'][0]
        self.assertEqual(item['evidence'], ['a', 'd'])
        self.assertEqual(item['exceptions'], ['e'])
        rows.append(entry('f', 'withdrawn', replaces='d'))
        self.assertFalse(review(rows, '2027-01-01')['patterns'])

    def test_feedback_and_own_words(self):
        rows = [entry('a', 'action'), entry('b', 'action', outcome='听完了课'),
                entry('c', 'reflection', quote='我更怕没准信'), entry('d', 'guess')]
        r = review(rows, '2027-01-01')
        self.assertEqual([x['id'] for x in r['outcomes']], ['b'])
        self.assertEqual([x['id'] for x in r['self']], ['c'])
        self.assertEqual(len(r['verify']), 2)

    def test_invalid_journal(self):
        for rows in ([entry('a','reflection')], [entry('a','plan',outcome='ok')],
                     [entry('a', until='2026-02-29')], [entry('a',replaces='unknown')],
                     [entry('a'),entry('a')], [entry('a','withdrawn')]):
            with self.assertRaises(ValueError):
                validate(rows)

    def test_portable_note_separates_quotes_and_exceptions(self):
        rows = [entry('x', 'reflection', quote='我想提前知道'),
                entry('p', 'guess', text='猜我还想复合'),
                entry('a', 'action', topic='改约', episode='one', outcome='安心了'),
                entry('b', topic='改约', episode='two'),
                entry('c', topic='改约', episode='three', exception=True)]
        note = notebook(rows, '2027-01-01')
        for text in ('我想提前知道', '安心了', '这次不同', '改约'):
            self.assertIn(text, note)
        self.assertNotIn('复合', note)

    def test_expired_boundary_needs_review(self):
        row = entry('a', 'boundary', until='2026-12-30')
        self.assertTrue(review([row], '2027-01-01')['boundaries'][0]['recheck'])
