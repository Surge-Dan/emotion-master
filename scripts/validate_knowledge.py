"""Check local navigation, source IDs, coverage and source-record completeness."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote


def validate(root):
    root = Path(root)
    errors = []
    records = json.loads((root / 'references/sources/catalog.json').read_text(encoding='utf-8'))
    sources = {record['id'] for record in records}
    if len(sources) != len(records):
        errors.append('Duplicate source IDs')
    for record in records:
        for key in ('id', 'title', 'url', 'source_type', 'use_status', 'review_depth',
                    'locator', 'limitations', 'checked_at', 'conflict_of_interest'):
            if not record.get(key):
                errors.append(record['id'] + ' missing ' + key)
    documents = list(root.glob('*.md'))
    for directory in ('references', 'resources'):
        documents.extend((root / directory).rglob('*.md'))
    for path in documents:
        content = path.read_text(encoding='utf-8')
        for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', content):
            if re.match(r'[a-zA-Z]+://', link) or link.startswith('#'):
                continue
            target = (path.parent / unquote(link.split('#')[0])).resolve()
            if not target.exists():
                errors.append(str(path.relative_to(root)) + ' broken link ' + link)
        if 'references' in path.relative_to(root).parts:
            for sid in re.findall(r'\b(?:[PRBFCNSEXLMD]\d\d)\b', content):
                if sid not in sources:
                    errors.append(str(path.relative_to(root)) + ' unknown source ' + sid)
    index = (root / 'references/knowledge/index.md').read_text(encoding='utf-8')
    cards = [p for p in (root / 'references/knowledge').glob('*.md') if p.stem != 'index']
    for path in cards:
        if path.name not in index:
            errors.append('Unreachable card ' + path.name)
        content = path.read_text(encoding='utf-8')
        for section in ('何时使用', '本技能操作步骤', '交付与反馈', '适用限制', '可回查依据'):
            if '## ' + section not in content:
                errors.append(path.name + ' missing ' + section)
    config = json.loads((root / 'references/core/routing.json').read_text(encoding='utf-8'))
    for key, item in config['intents'].items():
        if not (root / item[1]).is_file():
            errors.append('Unreachable intent ' + key + ': ' + item[1])
    for dimension in ('stages', 'contexts'):
        for key, item in config[dimension].items():
            if item[1] and not (root / 'references/knowledge' / (item[1] + '.md')).is_file():
                errors.append('Unreachable ' + dimension + ' ' + key + ': ' + item[1])
    cases = json.loads((root / 'resources/routing-cases.json').read_text(encoding='utf-8'))
    case_ids = [case['id'] for case in cases]
    if len(set(case_ids)) != len(case_ids):
        errors.append('Duplicate scenario IDs')
    for case in cases:
        for key in ('prompt', 'input', 'expected_route', 'must_do', 'must_not_do'):
            if not case.get(key):
                errors.append(case['id'] + ' missing ' + key)
    for dimension in ('intents', 'stages', 'contexts', 'risks'):
        used = set()
        for case in cases:
            if dimension == 'intents':
                used.add(case['input'].get('intent'))
            else:
                used.update(case['input'].get(dimension, []))
        for key in config[dimension]:
            if key not in used:
                errors.append('Uncovered ' + dimension + ': ' + key)
    return {'documents': len(documents), 'knowledge_cards': len(cards),
            'sources': len(records), 'routing_cases': len(cases), 'errors': errors}


def main():
    result = validate(Path(__file__).resolve().parents[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return bool(result['errors'])


if __name__ == '__main__':
    sys.exit(main())
