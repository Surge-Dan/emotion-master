"""Dated, consent-gated case notes. All dates use the user's local calendar."""
from datetime import date, timedelta
import calendar
import re

FIELDS = {'id', 'recorded', 'kind', 'text', 'until', 'episode', 'topic',
          'exception', 'replaces', 'outcome', 'quote'}
KINDS = ('event', 'plan', 'boundary', 'action', 'guess', 'reflection', 'withdrawn')
WEEKDAYS = '一二三四五六日'
RELATIVE = re.compile(r'下个?月|这周|下周|明天|明晚|明早|今天|今晚|昨天|本周|本月|后天|下星期|下礼拜')


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Use YYYY-MM-DD in the local calendar')
    return date.fromisoformat(value)


def validate(rows):
    if not isinstance(rows, list) or len(rows) > 80:
        raise ValueError('Keep up to 80 notes. Review older entries before archiving.')
    seen = {}
    removed = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - FIELDS:
            raise ValueError('Invalid journal fields')
        for field in ('id', 'episode', 'replaces'):
            if field != 'id' and field not in row:
                continue
            if not isinstance(row.get(field), str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', row[field]):
                raise ValueError('Use anonymous journal IDs')
        for field in ('text', 'quote', 'topic', 'outcome'):
            if field != 'text' and field not in row:
                continue
            value = row.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > 360:
                raise ValueError('Expected short nonempty journal text')
        kind = row.get('kind')
        recorded = day(row.get('recorded'))
        if 'until' in row:
            day(row['until'])
        if row['id'] in seen or kind not in KINDS:
            raise ValueError('Invalid journal ID or kind')
        if ('quote' in row) != (kind == 'reflection'):
            raise ValueError('Reflections require the user’s own words')
        if 'outcome' in row and kind != 'action':
            raise ValueError('Only reported actions can have outcomes')
        if type(row.get('exception', False)) is not bool:
            raise ValueError('Invalid exception flag')
        if row.get('exception') and not ('episode' in row and 'topic' in row and kind in ('event', 'action')):
            raise ValueError('An exception needs an observed episode and topic')
        if kind == 'withdrawn' or 'replaces' in row:
            old = row.get('replaces')
            if old not in seen or old in removed or recorded < seen[old]:
                raise ValueError('Correction must reference one live earlier entry')
            removed.add(old)
        seen[row['id']] = recorded


def deadline(row):
    """Resolve only a single unambiguous relative calendar expression."""
    if 'until' in row:
        return day(row['until'])
    start = day(row['recorded'])
    text = row['text']
    if len(RELATIVE.findall(text)) != 1:
        return None
    try:
        if re.search(r'下个?月', text):
            first = start.replace(day=28) + timedelta(days=4)
            return first.replace(day=calendar.monthrange(first.year, first.month)[1])
        weekday = re.search(r'下(?:周|礼拜|星期)([一二三四五六日天])', text)
        if weekday:
            offset = WEEKDAYS.index(weekday[1].replace('天', '日'))
            return start + timedelta(days=7 - start.weekday() + offset)
        for word, offset in [('明天', 1), ('明晚', 1), ('明早', 1), ('今天', 0), ('今晚', 0), ('后天', 2)]:
            if word in text:
                return start + timedelta(days=offset)
    except OverflowError:
        return None
    return None


def _representatives(rows):
    def priority(item):
        return (item.get('exception', False), 'outcome' in item, item['recorded'])

    groups = {}
    for row in rows:
        if row['kind'] not in ('event', 'action') or not (row.get('topic') and row.get('episode')):
            continue
        group = groups.setdefault(row['topic'].strip(), {})
        episode = row['episode']
        # One representative per occurrence. Never lose a counterexample to a
        # later retelling, and prefer an actual outcome over an action alone.
        if episode not in group or priority(row) > priority(group[episode]):
            group[episode] = row
    return groups


def patterns(rows):
    result = []
    for topic, group in _representatives(rows).items():
        evidence = [x['id'] for x in group.values() if not x.get('exception')]
        if len(evidence) >= 2:
            result.append(dict(topic=topic, evidence=evidence, status='candidate',
                               exceptions=[x['id'] for x in group.values() if x.get('exception')]))
    return result


def review(rows, as_of):
    validate(rows)
    today = day(as_of)
    available = [r for r in rows if day(r['recorded']) <= today]
    replaced = {r.get('replaces') for r in available}
    live = [r for r in available if r['id'] not in replaced]
    result = {k: [] for k in ('events', 'pending', 'past', 'boundaries', 'self', 'outcomes', 'verify')}
    for original in live:
        row = original.copy()
        kind = row['kind']
        end = deadline(row) if kind == 'plan' or 'until' in row else None
        if end:
            row['until'] = end.isoformat()
        if kind in ('boundary', 'withdrawn'):
            # Expiry never establishes permission to resume contact.
            bucket = 'boundaries'
            if end and end < today:
                row['recheck'] = True
        elif end and end < today:
            bucket = 'past'
        elif kind == 'plan':
            bucket = 'pending' if end else 'verify'
        elif kind == 'guess' or (kind == 'action' and not row.get('outcome')):
            bucket = 'verify'
        elif kind == 'reflection':
            bucket = 'self'
        elif kind == 'action':
            bucket = 'outcomes'
        else:
            bucket = 'events'
        result[bucket].append(row)
    expired = {r['id'] for r in result['past']}
    return dict(result, as_of=as_of,
                patterns=patterns(r for r in live if r['id'] not in expired))


def focus(rows, as_of, note_id):
    """Read a single topic in one case. Never infer a topic by fuzzy matching."""
    view = review(rows, as_of)
    # An expired or superseded note must not reopen a topic.
    active = {r['id']: r for key in ('events', 'outcomes', 'verify', 'pending', 'self')
              for r in view[key]}
    current = [active[r['id']] for r in rows if r['id'] in active]
    anchor = next((r for r in current if r['id'] == note_id), None)
    if anchor is None or not anchor.get('topic'):
        raise ValueError('Choose an active note with a topic in this case')
    topic = anchor['topic'].strip()
    relevant = [r for r in current if r.get('topic', '').strip() == topic]
    # Only observed episodes can establish recurrence. Hypotheses and plans
    # are shown separately, not merged into the evidence.
    observed = [r for r in relevant if r['kind'] in ('event', 'action') and r.get('episode')]
    reps = _representatives(observed).get(topic, {})
    position = {r['id']: i for i, r in enumerate(current)}
    def recency(item):
        return item['recorded'], position[item['id']]

    recent = sorted(reps.values(), key=recency, reverse=True)
    examples = [r for r in recent if not r.get('exception')]
    exceptions = [r for r in recent if r.get('exception')]

    def compact(item):
        return {k: v for k, v in item.items() if k != 'topic'}

    result = dict(as_of=as_of, topic=topic, partial=True,
                  anchor_id=note_id,
                  evidence=[compact(r) for r in examples[:2]],
                  exceptions=[compact(r) for r in exceptions[:1]],
                  status='candidate' if len(examples) >= 2 else 'insufficient',
                  episode_count=len(examples), exception_count=len(exceptions),
                  boundaries=view['boundaries'])
    for kind in ('guess', 'reflection', 'plan'):
        latest = max((r for r in relevant if r['kind'] == kind),
                     key=recency, default=None)
        if latest:
            result[kind] = compact(latest)
    included = {r['id'] for r in result['evidence'] + result['exceptions']}
    included.update(result[k]['id'] for k in ('guess', 'reflection', 'plan') if k in result)
    if note_id not in included:
        result['anchor'] = compact(anchor)
    return result


def notebook(rows, as_of):
    """Render a portable, read-only reflection without turning guesses into facts."""
    view = review(rows, as_of)
    by_id = {row['id']: row for row in rows}
    lines = ['我的手记 · ' + as_of]

    def describe(item):
        return item['recorded'] + ' 记录　' + item['text']

    if view['self']:
        lines.append('我自己说过的话')
        for item in view['self']:
            lines.append(f"· {item['recorded']}　“{item['quote']}”")
    if view['outcomes']:
        lines.append('我试过什么，后来怎样')
        for item in view['outcomes']:
            lines.append('· ' + describe(item) + ' → ' + item['outcome'])
    for candidate in view['patterns']:
        lines.append('值得再看看的几次经历 · ' + candidate['topic'])
        for uid in candidate['evidence']:
            lines.append('· ' + describe(by_id[uid]))
        for uid in candidate['exceptions']:
            lines.append('· 这次不同　' + describe(by_id[uid]))
    if view['boundaries']:
        lines.append('当时说清的限制和撤回')
        for item in view['boundaries']:
            suffix = '（需重新确认）' if item.get('recheck') else ''
            lines.append('· ' + describe(item) + suffix)
    for item in view['verify']:
        if item['kind'] == 'action':
            lines.append('· 结果还不知道　' + describe(item))
    if len(lines) == 1:
        lines.append('还没有记下自己的体会或尝试后的结果。')
    return '\n'.join(lines)
