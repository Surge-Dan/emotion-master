import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.validate_knowledge import validate


class KnowledgeValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = Path(__file__).resolve().parents[1]
        for name in ('references', 'resources', 'scripts', 'licenses'):
            shutil.copytree(str(source / name), str(self.root / name))
        for path in source.glob('*.md'):
            shutil.copy2(str(path), str(self.root / path.name))

    def test_unknown_source_in_method_is_detected(self):
        path = self.root / 'references/methods/emotional-support.md'
        path.write_text(path.read_text(encoding='utf-8') + '\nM99\n', encoding='utf-8')
        self.assertTrue(any('unknown source M99' in e for e in validate(self.root)['errors']))

    def test_broken_context_route_is_detected(self):
        path = self.root / 'references/core/routing.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['contexts']['distance'][1] = 'missing-card'
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertTrue(any('missing-card' in e for e in validate(self.root)['errors']))

    def test_uncovered_risk_is_detected(self):
        path = self.root / 'resources/routing-cases.json'
        cases = json.loads(path.read_text(encoding='utf-8'))
        for case in cases:
            case['input']['risks'] = [r for r in case['input']['risks'] if r != 'self_harm']
        path.write_text(json.dumps(cases), encoding='utf-8')
        self.assertTrue(any('self_harm' in e for e in validate(self.root)['errors']))


if __name__ == '__main__':
    unittest.main()
