import unittest
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from rnglab.desktop import make_run, query


class DesktopTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.root / 'runs.sqlite3'
        files = [self.root/'balanced.bin', self.root/'zero.bin']
        files[0].write_bytes(b'\xaa' * 128)
        files[1].write_bytes(bytes(128))
        self.config = dict(files=query('files', {'paths': files}, self.db), length=1024, alpha=.01,
                           workers=1, preview=False, keep_tail=False, tests=['nist.frequency'])

    def test_inspect(self):
        self.assertEqual(query('inspect', self.config['files'][0], self.db)['ones'], 512)
        with self.assertRaises(ValueError):
            make_run(dict(self.config, workers=17), self.db)

    def test_subset_and_history(self):
        run = make_run(self.config, self.db)
        run.execute(lambda *_: None)
        self.assertEqual(query('history', {}, self.db)[0][0], run.id)
        req = dict(run=run.id, source=2, sources=[2], languages=[0, 2], cover=True,
                   chart=True, experiment='<Title>', include_details=True)
        result = query('results', req, self.db)
        self.assertEqual(result['ids'], [2])
        self.assertEqual(result['totals'], {'fail': 1})
        self.assertEqual(result['histogram'][0], 1)
        self.assertEqual(result['matrix'], [['fail']])
        observed = query('sample', dict(req, sample=2), self.db)['details'][0]['p']
        self.assertTrue(math.isclose(observed, math.erfc(32 / math.sqrt(2)), rel_tol=1e-12))
        preview = query('preview', req, self.db)
        self.assertIn('&lt;Title&gt;', preview)
        self.assertNotIn('balanced.bin', preview)
        self.assertIn('zero.bin', preview)
        self.assertIn('fr-dataset-2', preview)
        self.assertNotIn('zh-dataset-1', preview)
        for fmt in ['csv','docx','html']:
            paths = query('export', dict(req, format=fmt, path=str(self.root/(fmt+'.'+fmt))), self.db)
            self.assertEqual(len(paths), {'docx':3,'csv':2,'html':1}[fmt])
            for p in paths:
                if not p.endswith('.docx'):
                    text = Path(p).read_text(encoding='utf8')
                    self.assertIn('zero.bin', text)
                    self.assertNotIn('balanced.bin', text)
