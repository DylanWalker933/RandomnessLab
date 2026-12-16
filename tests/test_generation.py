import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from docx import Document

from rnglab.bsi import disjointness, T0_BITS
from rnglab.desktop import query, make_run
from rnglab.generate import REFERENCES


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "test.db"

    def create(self, kind, bits=1_000_000, **args):
        return query("generate", dict(kind=kind, bits=bits, **args), self.db)

    def run_test(self, files, tests=()):
        run = make_run(dict(files=files, t0=True, tests=tests, length=1_000_000, keep_tail=False,
                            preview=False, workers=1, alpha=.01), self.db)
        run.execute(lambda *_: None)
        result = query("history", {}, self.db)[0]
        self.assertEqual(result[0], run.id)
        return result

    def test_sts_generator_vectors(self):
        # SHA-256 of the first million bits packed from the STS 2.1.2 C generators
        # (32-bit ULONG, LITTLE_ENDIAN, original default seeds).
        for kind, expected in (
            ("nist_lcg", "3857a30c73c952153c16d8bfdcf8ebf0daaac8e96e3bda28d41384efd5ed84ff"),
            ("nist_sha1", "60b338cd307262d6376e81e987589f802d120ddb35855be496dd13275699bdbf"),
        ):
            with self.subTest(kind=kind):
                file = self.create(kind)
                self.assertEqual(sha256(Path(file["path"]).read_bytes()).hexdigest(), expected)

    def test_length_and_replay(self):
        for n in (1, 7, 8, 9, 1024, 1025):
            file = self.create("system", n)
            self.assertEqual(query("inspect", file, self.db)["bits"], n)
            self.assertIsNone(file["generated"]["seed"])
        a, b, c = [self.create("sha256", 333, seed=s) for s in ("abc", "abc", "xyz")]
        self.assertEqual(a["generated"], b["generated"])
        self.assertNotEqual(a["generated"]["sha256"], c["generated"]["sha256"])
        self.assertNotEqual(a["path"], b["path"])

    def test_references(self):
        self.assertEqual(len(query("generators", {}, self.db)), 10)
        for name, (length, _) in REFERENCES.items():
            with self.subTest(name=name):
                file = self.create("reference:" + name, length)
                self.assertEqual(query("inspect", file, self.db)["bits"], length)
                with self.assertRaises(ValueError):
                    self.create("reference:" + name, length+1)
        self.assertEqual(self.create("reference:data.pi")["generated"]["sha256"],
                         "e31af8c5229974786fbac6931fb44f8596d4466eaa853f40df458fd352453155")
        self.assertEqual(self.create("reference:data.sha1")["generated"]["sha256"],
                         "dcc306053a40b5f0c94508425660620b932a1803aadc7207a1b669eb4e3bd6a3")

    def test_invalid_requests_and_overwrite(self):
        for kind, bits, seed in [("system", 0, None), ("system", True, None), ("system", 100000001, None),
                                 ("reference:../data.e", 8, None), ("sha256", 2, "  "),
                                 ("nist_lcg", 8, "2147483647"), ("nist_lcg", 8, "-1"),
                                 ("nist_sha1", 8, "a"*39), ("nist_sha1", 8, "z"*40)]:
            with self.assertRaises(ValueError):
                self.create(kind, bits, seed=seed)
        path = self.root/"data.bin"
        path.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            self.create("system", 64, path=str(path))
        self.assertEqual(path.read_bytes(), b"keep")

    def test_t0_boundaries_and_last_block_collision(self):
        path = self.root/"blocks"
        unique = b"".join(i.to_bytes(6, "big") for i in range(65536))
        path.write_bytes(unique + bytes(6))
        self.assertEqual(disjointness(path, T0_BITS-1)["state"], "na")
        self.assertEqual(disjointness(path, T0_BITS+48)["state"], "pass")
        path.write_bytes(unique[:-6] + bytes(6))
        self.assertEqual(disjointness(path, T0_BITS), dict(state="fail", duplicates=1, required=T0_BITS))

    def test_t0_only_and_subset_reports(self):
        path = self.root/"zero.bin"
        path.write_bytes(bytes(T0_BITS//8))
        short = self.create("reference:data.e")
        run, status, meta = self.run_test([short, dict(path=str(path), format="raw")])
        self.assertEqual((status, meta["completed"]), ("finished", 0))
        self.assertEqual(meta["sources"][0]["t0"]["state"], "na")
        self.assertEqual(meta["sources"][1]["t0"]["duplicates"], 65535)
        req = dict(run=run, sources=[2], languages=[0,1,2], chart=True)
        html = query("preview", req, self.db)
        self.assertIn("T0 · 未通过", html)
        self.assertIn("Imported file", html)
        self.assertIn("Fichier importé", html)
        self.assertNotIn("data.e-", html)
        self.assertNotIn('id="zh-summary"', html)
        paths = query("export", dict(req, format="csv", path=str(self.root/"screen.csv")), self.db)
        self.assertEqual(len(paths), 3)
        for output in paths:
            with open(output, encoding="utf-8-sig", newline="") as stream:
                headers, record = csv.reader(stream)
                self.assertEqual(len(headers), len(record))
                self.assertEqual(record[8], "65535")

    def test_mixed_run_reports_and_reuse(self):
        file = self.create("sha256", T0_BITS, seed="test<&>")
        run, status, meta = self.run_test([file], ["nist.frequency"])
        self.assertEqual((status, meta["completed"]), ("finished", 3))
        self.assertEqual(meta["sources"][0]["t0"]["state"], "pass")
        self.assertEqual(query("results", dict(run=run), self.db)["testOrder"], ["nist.frequency"])
        req = dict(run=run, sources=[1], languages=[1])
        html = query("preview", req, self.db)
        self.assertIn("test&lt;&amp;&gt;", html)
        docx, details = query("export", dict(req, format="docx", path=str(self.root/"demo.docx")), self.db)
        tables = [cell.text for table in Document(docx).tables for row in table.rows for cell in row.cells]
        self.assertTrue(any("test<&>" in s for s in tables))
        with open(details, encoding="utf-8-sig", newline="") as stream:
            headers, *records = csv.reader(stream)
            self.assertEqual(len(records), 4)
            self.assertTrue(all(len(r)==len(headers) and "test<&>" in r[-2] for r in records))
        Path(file["path"]).write_bytes(bytes(T0_BITS//8))
        self.assertEqual(self.run_test([file])[1], "error")
        self.assertIn("test&lt;&amp;&gt;", query("preview", req, self.db))

    def test_import_old_history(self):
        self.db = self.root/"v2.0.2"/"results.sqlite3"
        sample = self.root / "import.bin"
        sample.write_bytes(bytes(125000))
        with patch("rnglab.engine.VERSION", "2.0.2"):
            run = make_run(dict(files=[dict(path=str(sample), format="auto")], tests=["nist.frequency"],
                                length=1000000, alpha=.01, workers=1, keep_tail=False, preview=False), self.db)
            run.execute(lambda *_: None)
        new = self.root/"v2.1.0"/"results.sqlite3"
        with patch("rnglab.engine.DB", new), patch("rnglab.engine.VERSION", "2.1.0"):
            self.assertEqual(query("history", {}, new)[0][0], run.id)
            html = query("preview", dict(run=run.id, sources=[1], languages=[1]), new)
            self.assertIn("Imported file", html)
            self.assertIn("2.0.2", html)
