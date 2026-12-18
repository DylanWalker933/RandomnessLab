import json
import sys
from contextlib import closing
from collections import Counter, defaultdict
from tempfile import TemporaryDirectory
from threading import Lock, Thread
from pathlib import Path

from .catalog import VERSION, STANDARDS, TESTS
from .engine import DB, Run, encode, connect, summarize, rows
from .model import decision
from .inputs import FORMATS, snapshot, file_format
from .generate import generate, generate_batch, generators
from .i18n import UI_TEXT, localize_error
from .report import LABELS, dataset_ranges, export_report, report_workspace


class SystemLoad:
    previous = None

    def __call__(self):
        import ctypes as c
        kernel = c.windll.kernel32
        idle, system, user = (c.c_ulonglong() for _ in range(3))
        memory = (c.c_uint32 * 16)()
        memory[0] = c.sizeof(memory)
        if not kernel.GetSystemTimes(c.byref(idle), c.byref(system), c.byref(user)) or not kernel.GlobalMemoryStatusEx(memory):
            return None
        total = system.value + user.value
        cpu = None
        if self.previous and total > self.previous[0]:
            cpu = round(100 * (1 - (idle.value - self.previous[1]) / (total - self.previous[0])))
        self.previous = total, idle.value
        return dict(cpu=cpu, ram=memory[1])


system_load = SystemLoad()


def inspect_file(path, mode):
    if mode not in FORMATS:
        raise ValueError(mode)
    with TemporaryDirectory() as folder:
        target = Path(folder) / 'snapshot'
        length, digest = snapshot(path, target, file_format(path, mode))
        with target.open('rb') as stream:
            prefix = stream.read(16)
            stream.seek(0)
            ones = sum(int.from_bytes(block).bit_count() for block in iter(lambda: stream.read(131072), b''))
        return dict(bits=length, sha=digest, ones=ones, hex=prefix.hex(' '),
                    binary=''.join(f'{b:08b}' for b in prefix)[:length])


def results(connection, run_id, meta, req):
    source_id = req.get('source', 0)
    by_file = defaultdict(Counter)
    by_test = defaultdict(Counter)
    histogram = [0] * 10
    points, matrix, sample_ids = [], [], []
    test_filter = req.get('test', '')

    def collect():
        for sample, tests in rows(connection, run_id):
            file_id = sample['file_id']
            selected = not source_id or file_id == source_id
            current, cells = {}, []
            for key, outcome in tests.items():
                if test_filter and key != test_filter:
                    continue
                current[key] = outcome
                alpha = .01 if key.startswith('gm.') else meta['alpha']
                states = set()
                for metric in outcome['metrics']:
                    state = decision(metric, alpha)
                    by_file[file_id][state] += 1
                    if not selected:
                        continue
                    by_test[key][state] += 1
                    states.add(state)
                    p = metric['p']
                    if p is not None:
                        histogram[min(9, int(10*p))] += 1
                        if len(points) < 4000:
                            points.append([sample['id'], p, key, metric['key']])
                if selected and len(matrix) < 100:
                    cells.append('fail' if 'fail' in states else 'na' if 'na' in states else 'pass')
            if selected:
                if len(matrix) < 100:
                    matrix.append(cells)
                sample_ids.append(sample['id'])
                yield sample, current

    totals, summary = summarize(collect(), meta)
    return dict(totals=totals, summary=summary, histogram=histogram, matrix=matrix,
                byFile=by_file, byTest=by_test, testOrder=list(by_test), points=points, ids=sample_ids)


def run_query(op, req, db, progress):
    with closing(connect(db)) as connection:
        if op == 'history':
            return [(key, status, json.loads(raw)) for key, status, raw in connection.execute(
                "SELECT id,status,meta FROM runs WHERE status!='running' ORDER BY rowid DESC")]
        run_id = req['run']
        status, raw = connection.execute('SELECT status,meta FROM runs WHERE id=?', (run_id,)).fetchone()
        meta = json.loads(raw)
        if op in ('preview', 'export'):
            progress('exportPrepare', 0, 1)
            selected = [r for r in dataset_ranges(meta) if r[0]['id'] in req['sources']]
            if not selected or not req['languages'] or not all(i in range(3) for i in req['languages']):
                raise ValueError('Invalid report selection')
            meta['ranges'] = selected
            meta['sources'] = [s for s, _, _ in selected]
            meta['total'] = sum(max(0, b-a+1) for _, a, b in selected)
            meta['completed'] = sum(connection.execute('SELECT count(*) FROM samples WHERE run=? AND sample BETWEEN ? AND ?',
                                                       (run_id, a, b)).fetchone()[0] for _, a, b in selected)
            for key in ('cover','experiment','operator','institution','chart','include_details'):
                if key in req:
                    meta[key] = req[key]
            if op == 'preview':
                with TemporaryDirectory() as directory:
                    path = Path(directory) / 'preview.html'
                    meta['include_details'] = False
                    export_report(path, db, run_id, status, meta, req['languages'], 'html', progress)
                    return path.read_text(encoding='utf8').partition('<script>')[0] + '</body></html>'
            filename = Path(req['path'])
            lang = req.get('lang', 0)
            try:
                # Stage on the destination volume so each file can be published
                # without truncating an existing report if the write fails.
                with report_workspace('rnglab-export-', filename.parent) as directory:
                    outputs = export_report(directory / filename.name, db, run_id, status, meta,
                                            req['languages'], req['format'], progress)
                    progress('exportSave', 0, 1)
                    destinations = [filename.parent / p.name for p in outputs]
                    for dest in destinations:
                        if dest.exists() and dest != filename:
                            raise FileExistsError(UI_TEXT['error_companion'][lang].format(dest))
                    for src, dest in zip(outputs, destinations):
                        if dest == filename:
                            src.replace(dest)
                        else:
                            src.rename(dest)  # Windows refuses to overwrite a companion file.
                    return list(map(str, destinations))
            except PermissionError as error:
                raise PermissionError(UI_TEXT['error_save'][lang].format(filename)) from error
        if op == 'results':
            return results(connection, run_id, meta, req)
        if op == 'sample':
            record, outcomes = connection.execute('SELECT meta,tests FROM samples WHERE run=? AND sample=?',
                                                  (run_id, req['sample'])).fetchone()
            details = []
            for key, outcome in json.loads(outcomes).items():
                alpha = .01 if key.startswith('gm.') else meta['alpha']
                for metric in outcome['metrics']:
                    details.append(dict(**metric, test=key, params=outcome['parameters'], state=decision(metric, alpha)))
            return dict(record=json.loads(record), details=details)


def query(op, req, db, progress=lambda *_: None):
    if op == 'generators':
        return generators()
    if op == 'generate':
        return generate(req, Path(db).parent / 'generated')
    if op == 'generate_batch':
        return generate_batch(req, Path(db).parent / 'generated', progress)
    if op == 'system':
        return system_load()
    if op in ('results', 'sample', 'history', 'export', 'preview'):
        return run_query(op, req, db, progress)
    if op == 'inspect':
        return inspect_file(req['path'], req['format'])
    if op == 'files':
        files = []
        for name in req['paths']:
            path = Path(name)
            paths = sorted(path.iterdir()) if path.is_dir() else [path]
            for item in paths:
                if item.is_file():
                    files.append(dict(path=str(item), name=item.name, size=item.stat().st_size,
                                      format=req.get('format', 'auto'), group='', memo='', selected=True))
        return files
    if op == 'hello':
        return dict(version=VERSION, db=str(db), order=list(TESTS), tests={k: t.names for k, t in TESTS.items()},
                    standards={k: s.title for k, s in STANDARDS.items()},
                    labels={**LABELS, **UI_TEXT})
    raise ValueError('Unknown command')


def make_run(req, db):
    files = [(item['path'], item['format'], item.get('generated')) for item in req['files']]
    tests = list(dict.fromkeys(req['tests']))
    screening = req.get('t0') is True
    if not files or not (tests or screening) or any(test not in TESTS for test in tests):
        raise ValueError(UI_TEXT['error_need_input'][req.get('lang', 0)])
    if any(f not in FORMATS for _, f, _ in files):
        raise ValueError(UI_TEXT['error_params'][req.get('lang', 0)])
    if not tests:
        return Run(files, [], 1_000_000, False, .01, 1, False, db, t0=True)
    length, workers, alpha = req['length'], req['workers'], req['alpha']
    if not (type(alpha) in (float, int) and type(length) is int and 1 <= length <= 20_000_000 and type(workers) is int
            and 1 <= workers <= 16 and 0 < alpha < 1):
        raise ValueError(UI_TEXT['error_params'][req.get('lang', 0)])
    return Run(files, tests, length, req['keep_tail'], alpha, workers, req['preview'], db, t0=screening)


def requests():
    # Don't hold the Windows stdin handle in a blocking ReadFile while
    # the worker pool is starting. Handle partial and coalesced messages.
    if sys.platform != 'win32' or sys.stdin.isatty():
        yield from sys.stdin.buffer
        return
    import _winapi
    import msvcrt
    import os
    import time
    fd = sys.stdin.fileno()
    handle = msvcrt.get_osfhandle(fd)
    buffer = bytearray()
    while True:
        try:
            available, _ = _winapi.PeekNamedPipe(handle, 0)
        except BrokenPipeError:
            return
        if not available:
            time.sleep(.04)
            continue
        buffer.extend(os.read(fd, min(available, 65536)))
        while b'\n' in buffer:
            line, _, buffer = buffer.partition(b'\n')
            yield line


def serve(db=DB):
    lock = Lock()
    active = worker = None

    def emit(event, value):
        with lock:
            sys.stdout.buffer.write((encode(dict(event=event, value=value)) + '\n').encode())
            sys.stdout.buffer.flush()

    def execute(run, lang):
        try:
            def forward(event, value):
                if event == 'finish':
                    if value[1].get('error'):
                        value[1]['error'] = localize_error(value[1]['error'], lang)
                    value = [run.id, *value]
                elif event == 'prepared':
                    value //= len(run.selected)
                emit(event, value)
            run.execute(forward)
        except Exception as exc:
            emit('finish', [run.id, 'error', {'error': str(exc)}])

    def background(request):
        def progress(stage, done, total):
            emit('task', dict(id=request['id'], stage=stage, done=done, total=total))
        try:
            result = query(request['op'], request, db, progress)
            emit('reply', dict(id=request['id'], result=result))
        except Exception as exc:
            emit('reply', dict(id=request['id'], error=localize_error(str(exc), request.get('lang', 0))))

    tasks = {}
    try:
        for line in requests():
            req = {}
            try:
                req = json.loads(line)
                op = req['op']
                if op in ('export', 'preview', 'generate_batch', 'generate'):
                    slot = 'report' if op in ('export', 'preview') else 'generator'
                    if slot in tasks and tasks[slot].is_alive():
                        raise ValueError('Busy')
                    tasks[slot] = Thread(target=background, args=(req,))
                    tasks[slot].start()
                    continue
                if op == 'start':
                    if worker and worker.is_alive():
                        raise ValueError('Busy')
                    active = make_run(req, db)
                    worker = Thread(target=execute, args=(active, req.get('lang', 0)))
                    worker.start()
                    value = active.id
                elif op in ('pause', 'resume', 'stop') and active:
                    {'pause': active.paused.set, 'resume': active.paused.clear,
                     'stop': active.cancelled.set}[op]()
                    value = True
                else:
                    value = query(op, req, db)
                emit('reply', dict(id=req['id'], result=value))
            except Exception as exc:
                emit('reply', dict(id=req.get('id'), error=localize_error(str(exc), req.get('lang', 0))))
    finally:
        if active:
            active.cancelled.set()
        if worker:
            worker.join()
        for task in tasks.values():
            task.join()
