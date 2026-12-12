"""Compare the packaged service to a separate v1.1.2 source checkout."""
from pathlib import Path
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path(sys.argv[1] if len(sys.argv) > 1 else 'E:/BigCreate/versions/v1.1.2')
SAMPLES = Path(sys.argv[2] if len(sys.argv) > 2 else 'E:/BigCreate/测试样本集')
sys.path.insert(0, str(BASELINE))
from rnglab.catalog import TESTS, VERSION
from rnglab.engine import encode, rows, connect, Run, summarize
from contextlib import closing


def evaluate(paths, temp):
    assert VERSION == '1.1.2'
    config = {'files': [{'path': str(p), 'format': 'auto'} for p in paths], 'length': 1000000,
              'workers': 2, 'preview': False, 'keep_tail': False, 'tests': list(TESTS), 'alpha': .01}
    base = Run([(str(p), 'auto') for p in paths], list(TESTS), 1000000, False, .01, 2, False, temp/'base.db')
    start = perf_counter()
    events = {}
    base.execute(lambda k, v: events.update({k: v}))
    before = perf_counter()-start
    assert events['finish'][0] == 'finished', events['finish']
    version = json.loads((ROOT/'src-tauri/tauri.conf.json').read_text(encoding='utf8'))['version']
    program = ROOT/'src-tauri/target/release/engine/lab-engine.exe'
    with subprocess.Popen([program], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          env={**os.environ, 'LOCALAPPDATA': str(temp), 'RNGLAB_VERSION': version}) as proc:
        start = perf_counter()
        proc.stdin.write((encode({'op': 'start', 'id': 1, **config})+'\n').encode())
        proc.stdin.flush()
        for line in proc.stdout:
            msg = json.loads(line)
            if msg['event'] == 'reply':
                assert 'error' not in msg['value'], msg
            if msg['event'] == 'finish':
                break
        after = perf_counter()-start
        proc.stdin.close()
        proc.wait(timeout=15)
    run, state, meta = msg['value']
    assert state == 'finished' and meta['completed']==len(paths), meta
    with closing(connect(base.db)) as old, closing(connect(temp/'RandomnessLab'/('v'+version)/'results.sqlite3')) as new:
        prior = list(rows(old,base.id))
        current = list(rows(new,run))
        assert prior == current, 'Different test outputs'
        assert summarize(prior, events['finish'][1]) == summarize(current, meta)
        count = sum(len(out['metrics']) for _, tests in current for out in tests.values())
        print(f'{VERSION} -> {version}: {len(paths)} files x {len(TESTS)} tests, {count} metrics and all summaries identical')
        print(f'Cold run, 2 workers. v1 source {before:.2f}s; v2 packaged including engine startup {after:.2f}s')


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        paths = sorted(SAMPLES.glob('*.bin'))
        assert len(paths) == 5
        evaluate(paths, Path(directory))
