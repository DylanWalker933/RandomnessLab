from contextlib import closing
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

import numpy as np

from rnglab import bsi, gm, nist
from rnglab.catalog import TESTS
from rnglab.engine import Run, connect, rows, summarize
from rnglab.i18n import LANGUAGE_NAMES, UI_TEXT, localize_error
from rnglab.inputs import load, prepare, snapshot
from rnglab.report import export, export_report, selected_languages
from rnglab.resources import resource_path


class I18nTest(unittest.TestCase):
    def test_all_interface_strings_have_three_languages(self):
        self.assertEqual(len(LANGUAGE_NAMES), 3)
        for key, translations in UI_TEXT.items():
            with self.subTest(key=key):
                self.assertEqual(len(translations), 3)
                self.assertTrue(all(translations))
        for test in TESTS.values():
            self.assertEqual(len(test.names), 3)
        self.assertEqual(
            localize_error("sample.bin：文件没有可检测的比特", 1),
            "sample.bin: The file contains no testable bits")
        self.assertEqual(selected_languages(languages=[2, 0, 2]), [2, 0])

    def test_icon_resources_are_present(self):
        self.assertTrue(resource_path("icon.png").is_file())
        self.assertTrue(resource_path("RandomnessLab.ico").is_file())


class InputsTest(unittest.TestCase):
    def test_formats_and_non_byte_boundary(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            bits_path = root / "样本.bits"
            bits_path.write_bytes(b"\xef\xbb\xbf1010 \r\n111")
            sources, samples = prepare([(str(bits_path), "auto")], tmp, 3, True, lambda _: None)
            self.assertEqual(sources[0]["bits"], 7)
            self.assertEqual([load(s)[0].tolist() for s in samples], [[1, 0, 1], [0, 1, 1], [1]])
            hex_path = root / "sample.hex"
            hex_path.write_bytes(b"AF 2")
            size, _ = snapshot(hex_path, root / "packed", "hex")
            self.assertEqual(size, 12)
            self.assertEqual((root / "packed").read_bytes(), b"\xaf\x20")
            hex_path.write_bytes(b"AF $")
            with self.assertRaises(ValueError):
                snapshot(hex_path, root / "packed", "hex")


class StatisticsTest(unittest.TestCase):
    def test_all_algorithms_against_basic_invariants(self):
        bits = np.random.default_rng(42).integers(0, 2, 1_000_000, dtype=np.uint8)
        for key, test in TESTS.items():
            with self.subTest(test=key):
                result = test.run(bits)
                self.assertTrue(result.metrics)
                for value in result.metrics:
                    if value.p is not None:
                        self.assertTrue(0 <= value.p <= 1)
                    if value.statistic is not None:
                        self.assertTrue(math.isfinite(value.statistic))

    def test_known_values(self):
        zeros = np.zeros(1_000_000, dtype=np.uint8)
        alternating = np.tile([0, 1], 500_000).astype(np.uint8)
        self.assertEqual(nist.frequency(alternating).metrics[0].p, 1)
        self.assertEqual(nist.frequency(zeros).metrics[0].p, 0)
        self.assertEqual(nist.runs(alternating).metrics[0].p, 0)
        self.assertEqual(nist.excursions(zeros).metrics[0].reason, "cycles")
        self.assertEqual(nist.berlekamp_massey(int("10" * 250, 2), 500), 2)
        self.assertEqual(nist.berlekamp_massey(0, 500), 0)
        identity = np.eye(32, dtype=np.uint8).ravel()
        self.assertEqual(nist.binary_ranks(identity).tolist(), [32])
        self.assertEqual(gm.autocorrelation(alternating, 1).metrics[0].p, 0)
        self.assertFalse(bsi.internal(zeros).metrics[0].accepted)
        self.assertEqual(bsi.coron(zeros).metrics[0].statistic, 0)


class EngineTest(unittest.TestCase):
    def test_pause_cache_and_three_language_export(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            filename = root / "sample.bin"
            filename.write_bytes(np.random.default_rng(7).bytes(256))
            db = root / "test.sqlite3"
            files = [(str(filename), "raw")]
            tests = ["nist.frequency", "gm.autocorrelation", "bsi.raw"]
            run = Run(files, tests, 1024, False, 0.01, 2, False, db)

            from threading import Event

            prepared = Event()
            finished = []
            run.paused.set()

            def emit(event, value):
                if event == "prepared":
                    prepared.set()
                if event == "finish":
                    finished.append(value)

            worker = Thread(target=run.execute, args=(emit,))
            worker.start()
            try:
                self.assertTrue(prepared.wait(10))
                self.assertEqual(finished, [])
            finally:
                run.paused.clear()
                worker.join(20)
            self.assertFalse(worker.is_alive())
            status, meta = finished[0]
            self.assertEqual(status, "finished")
            self.assertEqual(meta["completed"], 2)
            with closing(connect(db)) as connection:
                counts, summary = summarize(rows(connection, run.id), meta)
                self.assertEqual(sum(counts.values()), 12)
                self.assertTrue(summary)
            for lang in range(3):
                target = root / f"report-{lang}.html"
                export(target, db, run.id, status, meta, lang)
                self.assertIn(meta["sources"][0]["sha256"], target.read_text(encoding="utf-8"))
            docx, csv = export(root / "report.docx", db, run.id, status, meta, 2)
            self.assertTrue(docx.is_file())
            self.assertIn("Valeur p", csv.read_text(encoding="utf-8-sig"))
            from docx import Document
            from docx.oxml.ns import qn
            word_document = Document(docx)
            page = word_document.sections[0]
            self.assertAlmostEqual(page.page_width.mm, 210, places=1)
            self.assertAlmostEqual(page.page_height.mm, 297, places=1)
            header_row = word_document.tables[0].rows[0]
            self.assertIsNotNone(header_row._tr.find(qn("w:trPr")).find(qn("w:tblHeader")))
            self.assertIsNotNone(header_row.cells[0]._tc.find(qn("w:tcPr")).find(qn("w:shd")))
            self.assertEqual(
                header_row.cells[0].paragraphs[0].runs[0]._element.rPr.rFonts.get(
                    qn("w:eastAsia")),
                "宋体")
            multilingual = root / "report-multilingual.html"
            export(multilingual, db, run.id, status, meta, languages=[0, 2])
            html = multilingual.read_text(encoding="utf-8")
            self.assertIn("随机数随机性检测报告", html)
            self.assertIn("Rapport de tests d’aléa", html)
            self.assertIn('href="#fr"', html)
            self.assertIn('class="sidebar"', html)
            self.assertIn('class="table-scroll"', html)
            self.assertIn("data-label=", html)
            self.assertIn(".detail-table thead{display:none}", html)
            self.assertIn('id="zh-run"', html)
            self.assertIn('id="fr-datasets"', html)
            self.assertIn('class="language-disabled">English</span>', html)
            outputs = export(
                root / "report-multilingual.docx", db, run.id, status, meta,
                languages=[0, 1, 2])
            self.assertEqual(len(outputs), 4)
            self.assertTrue(all(path.is_file() for path in outputs))

            repeat = Run(files, tests, 1024, False, 0.5, 2, False, db)
            repeat.execute(emit)
            self.assertEqual(finished[1][1]["cached"], 6)

    def test_html_report_separates_datasets_and_marks_failures(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            random_file = root / "random.bin"
            zero_file = root / "zero.bin"
            random_file.write_bytes(np.random.default_rng(9).bytes(256))
            zero_file.write_bytes(bytes(256))
            db = root / "datasets.sqlite3"
            files = [(str(random_file), "raw"), (str(zero_file), "raw")]
            run = Run(files, ["nist.frequency"], 1024, False, 0.01, 1, False, db)
            finished = []
            run.execute(lambda event, value: finished.append(value) if event == "finish" else None)
            status, meta = finished[0]
            target = root / "datasets.html"
            export_report(
                target, db, run.id, status, meta, languages=[0], output_format="html")
            html = target.read_text(encoding="utf-8")
            self.assertIn('id="zh-dataset-1"', html)
            self.assertIn('id="zh-dataset-2"', html)
            self.assertIn("random.bin", html)
            self.assertIn("zero.bin", html)
            self.assertIn('class="state-fail"', html)


if __name__ == "__main__":
    unittest.main()
