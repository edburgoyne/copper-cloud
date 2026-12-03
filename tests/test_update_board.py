import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'scripts' / 'update_board.py'

class UpdateBoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'scripts').mkdir()
        (self.root / 'docs' / 'stories').mkdir(parents=True)
        (self.root / 'scripts' / 'update_board.py').write_bytes(SOURCE.read_bytes())
        (self.root / 'docs' / 'stories' / 'GS-001.md').write_text('# test\n')
        (self.root / 'docs' / 'stories' / 'GS-002.md').write_text('# test\n')
    def tearDown(self):
        self.tmp.cleanup()
    def save(self, name, stories):
        (self.root / 'docs' / name).write_text(json.dumps({'stories': stories}))
    def run_script(self):
        return subprocess.run([sys.executable, str(self.root / 'scripts' / 'update_board.py')], capture_output=True, text=True)
    def story(self, ident, status):
        return {'id': ident, 'title': ident, 'status': status, 'spec': f'docs/stories/{ident}.md'}
    def test_move_and_idempotence(self):
        self.save('backlog.json', [self.story('GS-001', 'ready'), self.story('GS-002', 'backlog')])
        self.save('board.json', [])
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual([x['id'] for x in json.loads((self.root / 'docs' / 'board.json').read_text())['stories']], ['GS-001'])
        self.assertEqual([x['id'] for x in json.loads((self.root / 'docs' / 'backlog.json').read_text())['stories']], ['GS-002'])
        before = [(self.root / 'docs' / name).read_bytes() for name in ('backlog.json', 'board.json')]
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(before, [(self.root / 'docs' / name).read_bytes() for name in ('backlog.json', 'board.json')])
    def test_duplicate_rejected_without_changes(self):
        self.save('backlog.json', [self.story('GS-001', 'ready')])
        self.save('board.json', [self.story('GS-001', 'testing')])
        before = [(self.root / 'docs' / name).read_bytes() for name in ('backlog.json', 'board.json')]
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertEqual(before, [(self.root / 'docs' / name).read_bytes() for name in ('backlog.json', 'board.json')])
    def test_missing_spec_rejected(self):
        self.save('backlog.json', [self.story('GS-999', 'ready')])
        self.save('board.json', [])
        self.assertNotEqual(self.run_script().returncode, 0)

if __name__ == '__main__':
    unittest.main()
