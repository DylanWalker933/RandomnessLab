import argparse
import json
from multiprocessing import freeze_support
from pathlib import Path
import time

from rnglab.catalog import TESTS
from rnglab.engine import Run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("db", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    run = Run([(str(args.input.resolve()), "raw")], list(TESTS), 1_000_000, False,
              0.01, args.workers, False, args.db.resolve())
    started = time.monotonic()
    run.execute(emit)
    print(f"Elapsed seconds: {time.monotonic() - started:.1f}", flush=True)


def emit(event, value):
    if event == "progress" and value[0] % 100 == 0:
        print(f"Completed samples: {value[0]}", flush=True)
    if event == "finish":
        print(json.dumps(value, ensure_ascii=True), flush=True)
        if value[0] != "finished":
            raise SystemExit(1)


if __name__ == "__main__":
    freeze_support()
    main()
