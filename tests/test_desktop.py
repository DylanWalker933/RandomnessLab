import unittest
import math
import shutil
import subprocess
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from rnglab.desktop import make_run, query
from rnglab.engine import connect
from rnglab.report import export_pdf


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

    def test_history_snapshot(self):
        old = self.root / 'v2.0.0' / 'results.sqlite3'
        new = self.root / 'v2.0.2' / 'results.sqlite3'
        run = make_run(self.config, old)
        run.execute(lambda *_: None)
        with closing(connect(old)) as source, patch('rnglab.engine.DB', new), patch('rnglab.engine.VERSION', '2.0.2'):
            source.execute("INSERT INTO runs VALUES ('busy','running','{}')")
            source.execute("INSERT INTO runs VALUES ('wal','finished','{}')")
            source.commit()
            before = list(source.iterdump())
            self.assertEqual([r[0] for r in query('history', {}, new)], ['wal', run.id])
            self.assertEqual(query('results', dict(run=run.id), new)['ids'], [1, 2])
            with closing(connect(new)) as target:
                self.assertEqual(target.execute('SELECT count(*) FROM runs').fetchone()[0], 2)
                target.execute("DELETE FROM runs WHERE id='wal'")
                target.commit()
            self.assertEqual(len(query('history', {}, new)), 1)
            self.assertEqual(list(source.iterdump()), before)

    @staticmethod
    def print_pdf(command, **kwargs):
        path = next(arg.split('=', 1)[1] for arg in command if arg.startswith('--print-to-pdf='))
        Path(path).write_bytes(b'%PDF-1.7\nnew\n%%EOF\n')
        return subprocess.CompletedProcess(command, 0, stderr=b'')

    @patch('rnglab.report.find_pdf_browser', return_value='browser')
    @patch('rnglab.report.subprocess.run', side_effect=print_pdf)
    def test_locked_browser_cache(self, printing, browser):
        run = make_run(self.config, self.db)
        run.execute(lambda *_: None)
        remove = shutil.rmtree
        attempts = []

        def busy(directory):
            if directory.name.startswith('rnglab-pdf-'):
                attempts.append(directory)
                raise PermissionError(13, '[WinError 32]', str(directory / 'profile/Default/Cache/No_Vary_Search/journal.baj'))
            remove(directory)

        with patch('rnglab.report.shutil.rmtree', side_effect=busy), patch('rnglab.report.time.sleep'):
            for fmt, ext in [('pdf', '.pdf'), ('html_pdf', '.html')]:
                req = dict(run=run.id, sources=[1, 2], languages=[0, 1, 2], format=fmt, path=str(self.root/(fmt+ext)))
                paths = query('export', req, self.db)
                self.assertEqual(len(paths), 1 if fmt == 'pdf' else 2)
                self.assertTrue(all(Path(path).is_file() for path in paths))
                self.assertIn(b'new', Path(paths[-1]).read_bytes())
        self.assertEqual(len(set(attempts)), 2)
        for directory in set(attempts):
            remove(directory)

    @patch('rnglab.report.find_pdf_browser', return_value='browser')
    def test_failed_print_preserves_existing_file(self, browser):
        target = self.root / 'old.pdf'
        original = b'%PDF-1.7\noriginal\n%%EOF'
        target.write_bytes(original)
        with patch('rnglab.report.subprocess.run') as invoke, patch('rnglab.report.PDF_TIMEOUT', 0):
            for code, message in [(0, 'timed out'), (1, 'failed')]:
                invoke.return_value = subprocess.CompletedProcess([], code, stderr=b'failure')
                with self.assertRaisesRegex(RuntimeError, message):
                    export_pdf(self.root/'page.html', target)
            invoke.side_effect = subprocess.TimeoutExpired('browser', 120)
            with self.assertRaisesRegex(RuntimeError, 'timed out'):
                export_pdf(self.root/'page.html', target)
        self.assertEqual(target.read_bytes(), original)

    @patch('rnglab.report.find_pdf_browser', return_value='browser')
    def test_detached_print_after_slow_launch(self, browser):
        target = self.root/'slow.pdf'
        html = self.root/'input.html'
        html.write_text('report')
        clock = 0
        printed = None

        def launch(command, **kwargs):
            nonlocal printed
            printed = Path(next(arg.split('=', 1)[1] for arg in command if arg.startswith('--print-to-pdf=')))
            return subprocess.CompletedProcess(command, 0, stderr=b'')

        def advance(seconds):
            nonlocal clock
            clock += seconds
            self.assertFalse(target.exists())
            self.assertTrue(printed.parent.exists())
            if clock >= 16:
                printed.write_bytes(b'%PDF-1.7\nfinished\n%%EOF\n')
            elif clock >= 12:
                printed.write_bytes(b'%PDF-1.7\npartial')

        with patch('rnglab.report.time.monotonic', side_effect=lambda: clock), \
                patch('rnglab.report.time.sleep', side_effect=advance), \
                patch('rnglab.report.subprocess.run', side_effect=launch):
            export_pdf(html, target)
        self.assertIn(b'finished', target.read_bytes())

    def test_locked_destination(self):
        run = make_run(self.config, self.db)
        run.execute(lambda *_: None)
        target = self.root/'saved.pdf'
        target.write_bytes(b'original')
        replace = Path.replace

        def locked(path, dest):
            if dest == target:
                raise PermissionError('in use')
            return replace(path, dest)

        with patch('rnglab.report.find_pdf_browser', return_value='browser'), \
                patch('rnglab.report.subprocess.run', side_effect=self.print_pdf), patch.object(Path, 'replace', locked):
            for lang, message in enumerate(['请关闭', 'Close', 'Fermez']):
                req = dict(run=run.id, sources=[1], languages=[0], lang=lang, format='pdf', path=str(target))
                with self.assertRaisesRegex(PermissionError, message):
                    query('export', req, self.db)
        self.assertEqual(target.read_bytes(), b'original')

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
