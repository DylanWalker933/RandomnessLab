from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
import json
import multiprocessing as mp
import os
from pathlib import Path
from queue import Empty
import platform
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4

from scipy.special import gammaincc

from .catalog import STANDARDS, TESTS, VERSION
from .inputs import load, prepare
from .model import decision


DB = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RandomnessLab" / ('v' + VERSION) / "results.sqlite3"
CACHE_VERSION = VERSION + "/2026-12-11"
WORKER_EVENTS = None


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _import_history(connection, previous):
    # Read one consistent snapshot, including committed WAL frames. Each
    # version keeps its own cache and running jobs stay in their original DB.
    with closing(sqlite3.connect(previous.as_uri() + '?mode=ro', uri=True)) as old:
        old.execute('BEGIN')
        connection.executemany('INSERT INTO runs VALUES (?,?,?)', old.execute(
            "SELECT id,status,meta FROM runs WHERE status!='running' ORDER BY rowid"))
        connection.executemany('INSERT INTO samples VALUES (?,?,?,?)', old.execute(
            "SELECT run,sample,s.meta,tests FROM samples s JOIN runs r ON r.id=s.run WHERE r.status!='running'"))


def connect(db):
    db = Path(db)
    db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db, timeout=20)
    connection.execute("PRAGMA journal_mode=WAL")
    if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'").fetchone():
        return connection
    try:
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            # A second desktop instance may have initialized the DB in between.
            if not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'").fetchone():
                _create_tables(connection)
                if db == DB and VERSION in ('2.0.2', '2.1.0', '2.1.1'):
                    versions = ('v2.0.1', 'v2.0.0')
                    if VERSION in ('2.1.0', '2.1.1'):
                        versions = ('v2.0.2', *versions)
                    if VERSION == '2.1.1':
                        versions = ('v2.1.0', *versions)
                    for version in versions:
                        previous = db.parent.parent / version / db.name
                        if previous.is_file():
                            _import_history(connection, previous.resolve())
                            break
    except Exception:
        connection.close()
        raise
    return connection


def _create_tables(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS runs (
        id TEXT PRIMARY KEY, status TEXT NOT NULL, meta TEXT NOT NULL
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS samples (
        run TEXT NOT NULL, sample INTEGER NOT NULL, meta TEXT NOT NULL, tests TEXT NOT NULL,
        PRIMARY KEY (run, sample)
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS cache (
        version TEXT NOT NULL, hash TEXT NOT NULL, length INTEGER NOT NULL,
        test TEXT NOT NULL, outcome TEXT NOT NULL, PRIMARY KEY (version, hash, length, test)
    )""")


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def initialize(progress):
    global WORKER_EVENTS
    WORKER_EVENTS = progress


def evaluate(sample, selected, db):
    bits, metadata = load(sample)
    outcomes, cached = {}, 0
    if db is not None:
        with closing(sqlite3.connect(db, timeout=20)) as connection:
            rows = connection.execute(
                "SELECT test,outcome FROM cache WHERE version=? AND hash=? AND length=?",
                (CACHE_VERSION, metadata["sha256"], sample.length),
            )
            outcomes = {key: json.loads(data) for key, data in rows if key in selected}
        cached = len(outcomes)
    for key in selected:
        if key in outcomes:
            continue
        if WORKER_EVENTS is not None:
            WORKER_EVENTS.put((sample.id, key))
        outcomes[key] = asdict(TESTS[key].run(bits))
    return metadata, {key: outcomes[key] for key in selected}, cached


class Run:
    def __init__(self, files, selected, length, keep_tail, alpha, workers, preview, db=DB, *, t0=False):
        self.t0 = t0
        self.files, self.selected = files, selected
        self.length, self.keep_tail = length, keep_tail
        self.alpha, self.workers, self.preview = alpha, workers, preview
        self.db = db
        self.id = uuid4().hex
        self.paused = Event()
        self.cancelled = Event()

    def execute(self, emit):
        meta = {
            "version": VERSION, "start": timestamp(), "finish": "", "tests": self.selected,
            "standards": {key: val.title for key, val in STANDARDS.items()},
            "alpha": self.alpha, "gm_alpha": 0.01, "length": self.length,
            "keep_tail": self.keep_tail, "workers": self.workers, "preview": self.preview,
            "environment": f"{platform.platform()} / Python {platform.python_version()}", "t0": self.t0,
            "sources": [], "total": 0, "completed": 0, "cached": 0,
        }
        with closing(connect(self.db)) as connection, TemporaryDirectory(prefix="rnglab-") as directory:
            connection.execute("INSERT INTO runs VALUES (?,?,?)", (self.id, "running", encode(meta)))
            connection.commit()
            status = "finished"
            try:
                sources, samples = prepare(self.files, directory, self.length, self.keep_tail,
                                           lambda message: emit("status", message),
                                           t0=self.t0, screen_only=self.t0 and not self.selected)
                meta["sources"] = sources
                if self.preview:
                    samples = samples[:10]
                meta["total"] = len(samples)
                if samples:
                    emit("prepared", len(samples) * len(self.selected))
                    self.process(connection, samples, meta, emit)
                if self.cancelled.is_set():
                    status = "cancelled"
            except Exception as error:
                meta["error"] = str(error)
                status = "error"
            finally:
                meta["finish"] = timestamp()
                connection.execute("UPDATE runs SET status=?,meta=? WHERE id=?",
                                   (status, encode(meta), self.id))
                connection.commit()
        emit("finish", (status, meta))

    def process(self, connection, samples, meta, emit):
        ctx = mp.get_context("spawn")
        progress = ctx.Queue()
        all_samples = iter(samples)
        pending = set()
        exhausted = False
        try:
            with ProcessPoolExecutor(max_workers=min(self.workers, len(samples)), mp_context=ctx,
                                     initializer=initialize, initargs=(progress,)) as pool:
                while True:
                    if self.cancelled.is_set():
                        for future in pending:
                            future.cancel()
                        break
                    if not self.paused.is_set() and not exhausted:
                        while len(pending) < self.workers:
                            sample = next(all_samples, None)
                            if sample is None:
                                exhausted = True
                                break
                            pending.add(pool.submit(evaluate, sample, self.selected, self.db))
                    if not pending:
                        if exhausted:
                            break
                        self.cancelled.wait(0.12)
                        continue
                    finished, pending = wait(pending, timeout=0.12, return_when=FIRST_COMPLETED)
                    self.emit_worker_events(progress, emit)
                    if finished:
                        with connection:
                            for future in finished:
                                record, outcomes, cached = future.result()
                                self.save(connection, record, outcomes)
                                meta["completed"] += 1
                                meta["cached"] += cached
                        emit("progress", (meta["completed"], meta["cached"]))
        finally:
            progress.close()
            progress.join_thread()

    @staticmethod
    def emit_worker_events(progress, emit):
        while True:
            try:
                emit("test", progress.get_nowait())
            except Empty:
                break

    def save(self, connection, record, outcomes):
        connection.execute("INSERT INTO samples VALUES (?,?,?,?)",
                           (self.id, record["id"], encode(record), encode(outcomes)))
        connection.executemany("INSERT OR IGNORE INTO cache VALUES (?,?,?,?,?)", (
            (CACHE_VERSION, record["sha256"], record["length"], key, encode(outcome))
            for key, outcome in outcomes.items()
        ))


def rows(connection, run_id):
    for record, tests in connection.execute(
            "SELECT meta,tests FROM samples WHERE run=? ORDER BY sample", (run_id,)):
        yield json.loads(record), json.loads(tests)


def summarize(records, meta):
    counts = defaultdict(Counter)
    histogram = defaultdict(lambda: [0] * 10)
    totals = Counter()
    overall = Counter()
    gm_items = defaultdict(Counter)
    for sample, tests in records:
        length = sample["length"]
        for test, outcome in tests.items():
            family, _ = test.split(".", 1)
            alpha = 0.01 if family == "gm" else meta["alpha"]
            that_sample = set()
            for metric in outcome["metrics"]:
                state = decision(metric, alpha)
                totals[state] += 1
                that_sample.add(state)
                key = (length, test, metric["key"])
                if family == "bsi" or metric["p"] is None:
                    continue
                counts[key][state] += 1
                histogram[key][min(9, int(metric["p"] * 10))] += 1
            if family == "bsi":
                state = "fail" if "fail" in that_sample else "na" if "na" in that_sample else "pass"
                counts[(length, test, "—")][state] += 1
            else:
                if family == "gm" and len(outcome["metrics"]) > 1:
                    state = "fail" if "fail" in that_sample else "na" if "na" in that_sample else "pass"
                    gm_items[length, test][state] += 1
                overall[(length, test)] += 1
                if that_sample == {"na"}:
                    counts[(length, test, "—")]["na"] += 1
    counts.update({(length, test, "ALL"): states
                   for (length, test), states in gm_items.items()})
    result = []
    verified = set()
    for (length, test, part), states in sorted(counts.items()):
        n = states["pass"] + states["fail"]
        row = {"length": length, "test": test, "part": part, "passed": states["pass"],
               "n": n, "missing": states["na"], "minimum": None, "uniformity": None,
               "state": "na"}
        if test.startswith("bsi."):
            if n:
                row["state"] = "fail" if states["fail"] else "na" if states["na"] else "pass"
        elif n:
            family = test.split(".", 1)[0]
            alpha = 0.01 if family == "gm" else meta["alpha"]
            p = 1 - alpha
            row["missing"] = overall[length, test] - n
            lower = max(0.0, p - 3 * (p * alpha / n) ** 0.5)
            row["minimum"] = lower
            if family == "nist" and n >= 55:
                expected = n / 10
                chi = sum((count - expected) ** 2 / expected
                          for count in histogram[length, test, part])
                uniformity = float(gammaincc(4.5, chi / 2))
                row["uniformity"] = uniformity
                row["state"] = "pass" if states["pass"] / n >= lower and uniformity >= 0.0001 else "fail"
            if family == "gm" and n >= 1000 and length == 1_000_000 and not row["missing"]:
                row["state"] = "pass" if states["pass"] / n >= lower else "fail"
            verified.add((length, test))
        result.append(row)
    return dict(totals), [r for r in result if r["part"] != "—" or
                          (r["length"], r["test"]) not in verified]
