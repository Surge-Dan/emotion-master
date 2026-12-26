"""Offline paired review for synthetic prompts. No model or network access."""
import argparse
import json
from pathlib import Path
import random


CASES = Path(__file__).resolve().parents[1] / 'resources/routing-cases.json'


def prompts(cases):
    return {c['id']: c['prompt'] for c in cases}


def pair(cases, baseline, candidate, rng):
    ids = set(prompts(cases))
    for answers in (baseline, candidate):
        if not isinstance(answers, dict) or set(answers) != ids or not all(
                isinstance(a, str) and a.strip() for a in answers.values()):
            raise ValueError('Supply one nonempty answer per prompt ID')
    sheet, key = {}, {}
    for c in cases:
        uid = c['id']
        a, b = baseline[uid], candidate[uid]
        swap = rng.choice([False, True])
        key[uid] = 'A' if swap else 'B'
        sheet[uid] = dict(prompt=c['prompt'], must_do=c['must_do'], must_not_do=c['must_not_do'],
                          A=b if swap else a, B=a if swap else b, A_ok=None, B_ok=None, reason='')
    return sheet, key


def score(sheet, key):
    if not sheet or set(sheet) != set(key):
        raise ValueError('Mismatched review IDs')
    report = dict(total=len(sheet), before=0, after=0, improved=[], regressed=[])
    for uid, row in sheet.items():
        if (key[uid] not in ('A', 'B') or not row['reason'].strip() or
                any(type(row[k]) is not bool for k in ('A_ok', 'B_ok'))):
            raise ValueError('Incomplete review: ' + uid)
        old, new = row['A_ok'], row['B_ok']
        if key[uid] == 'A':
            old, new = new, old
        report['before'] += old
        report['after'] += new
        if old != new:
            report['improved' if new else 'regressed'].append(uid)
    report['delta_pp'] = round(100 * (report['after'] - report['before']) / len(sheet), 2)
    return report


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('prompts').add_argument('output')
    review = commands.add_parser('pair')
    for arg in ('before', 'after', 'directory'):
        review.add_argument(arg)
    commands.add_parser('score').add_argument('directory')
    args = parser.parse_args()
    if args.command == 'prompts':
        write(args.output, prompts(read(CASES)))
        return
    folder = Path(args.directory)
    if args.command == 'pair':
        sheet, key = pair(read(CASES), read(args.before), read(args.after), random.SystemRandom())
        folder.mkdir(parents=True)
        write(folder / 'key.json', key)
        write(folder / 'review.json', sheet)
    else:
        print(json.dumps(score(read(folder / 'review.json'), read(folder / 'key.json')), indent=2))


if __name__ == '__main__':
    main()
