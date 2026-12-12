import json
import sys
from threading import Lock, Thread
from pathlib import Path

from .catalog import VERSION, STANDARDS, TESTS
from .engine import DB, Run, encode
from .inputs import FORMATS
from .i18n import UI_TEXT, localize_error
from .report import LABELS


def query(op, req, db):
    if op == 'hello':
        return dict(version=VERSION, tests={k: t.names for k, t in TESTS.items()},
                    standards={k: s.title for k, s in STANDARDS.items()},
                    labels={**LABELS, **UI_TEXT})
    raise ValueError('Unknown command')


def make_run(req, db):
    files = [(item['path'], item['format']) for item in req['files']]
    tests = list(dict.fromkeys(req['tests']))
    if not files or not tests or any(test not in TESTS for test in tests):
        raise ValueError(UI_TEXT['error_need_input'][req.get('lang', 0)])
    length, workers, alpha = req['length'], req['workers'], req['alpha']
    if not (type(length) is int and 1 <= length <= 20_000_000 and type(workers) is int
            and 1 <= workers <= 16 and 0 < alpha < 1 and all(f in FORMATS for _, f in files)):
        raise ValueError(UI_TEXT['error_params'][req.get('lang', 0)])
    return Run(files, tests, length, req['keep_tail'], alpha, workers, req['preview'], db)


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

    def execute(run):
        try:
            def forward(event, value):
                if event == 'finish':
                    value = [run.id, *value]
                elif event == 'prepared':
                    value //= len(run.selected)
                emit(event, value)
            run.execute(forward)
        except Exception as exc:
            emit('finish', [run.id, 'error', {'error': str(exc)}])

    try:
        for line in requests():
            req = {}
            try:
                req = json.loads(line)
                op = req['op']
                if op == 'start':
                    if worker and worker.is_alive():
                        raise ValueError('Busy')
                    active = make_run(req, db)
                    worker = Thread(target=execute, args=(active,))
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
