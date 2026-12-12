"""Compare each available p-value with the official STS run on data/data.pi."""

from pathlib import Path
import argparse

import numpy as np

from rnglab.nist import TESTS


STS_FOLDERS = (
    "Frequency", "BlockFrequency", "Runs", "LongestRun", "Rank", "FFT",
    "NonOverlappingTemplate", "OverlappingTemplate", "Universal", "LinearComplexity",
    "Serial", "ApproximateEntropy", "CumulativeSums", "RandomExcursions",
    "RandomExcursionsVariant",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sts", type=Path, help="STS directory after running all tests on data/data.pi")
    args = parser.parse_args()
    raw = (args.sts / "data/data.pi").read_bytes().translate(None, b" \r\n\t")
    bits = np.frombuffer(raw[:1_000_000], dtype=np.uint8) - 48
    assert len(bits) == 1_000_000 and set(bits) == {0, 1}
    base = args.sts / "experiments/AlgorithmTesting"
    largest = 0.0
    total = 0
    for test, folder in zip(TESTS, STS_FOLDERS, strict=True):
        expected = np.loadtxt(base / folder / "results.txt", ndmin=1)
        actual = [metric.p for metric in test.run(bits).metrics]
        assert None not in actual, test.id
        assert len(actual) == len(expected), test.id
        difference = float(np.max(np.abs(actual - expected)))
        assert difference <= 5.1e-7, (test.id, difference)
        largest = max(largest, difference)
        total += len(actual)
        print(f"{test.id}: {len(actual)} p-values, max |difference| = {difference:.3g}")
    print(f"{len(TESTS)} tests, {total} p-values, max |difference| = {largest:.6g}")


if __name__ == "__main__":
    main()
