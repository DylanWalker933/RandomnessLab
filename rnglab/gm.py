from math import erfc, sqrt

import numpy as np

from . import nist
from .model import Metric, Outcome, Test, single, unavailable


def combine(items):
    metrics = []
    parameters = {}
    for label, outcome in items:
        parameters[label] = outcome.parameters
        for metric in outcome.metrics:
            key = label if len(outcome.metrics) == 1 else f"{label}/{metric.key}"
            metrics.append(Metric(key, metric.statistic, metric.p, metric.accepted, metric.reason))
    return Outcome(metrics, parameters)


def poker(bits, m):
    count = len(bits) // m
    if count < 5 * (2 ** m):
        return unavailable("length", min_bits=5 * (2 ** m) * m, m=m)
    values = nist.words(bits[:count * m], m)[::m]
    histogram = nist.histogram(values, 2 ** m)
    return single(*nist.chi_square(histogram, np.full(2 ** m, 2.0 ** -m)), m=m, N=count)


def runs_distribution(bits):
    n = len(bits)
    if n < 100:
        return unavailable("length", min_bits=100)
    k = 1
    while (n - k + 2) / (2 ** (k + 3)) >= 5:
        k += 1
    borders = np.r_[0, np.flatnonzero(bits[1:] != bits[:-1]) + 1, n]
    lengths = np.diff(borders)
    start_values = bits[borders[:-1]]
    expected = np.array([(n - i + 3) / (2 ** (i + 2)) for i in range(1, k + 1)])
    observed = np.array([
        nist.histogram(lengths[(start_values == value) & (lengths <= k)], k + 1)[1:]
        for value in (0, 1)
    ])
    chi = float(np.sum((observed - expected) ** 2 / expected))
    return single(chi, nist.gammaincc(k - 1, chi / 2), k=k)


def derivative(bits, k):
    if len(bits) < 100:
        return unavailable("length", min_bits=100, k=k)
    for _ in range(k):
        bits = bits[:-1] ^ bits[1:]
    return nist.frequency(bits, 1)


def autocorrelation(bits, d):
    if len(bits) < max(2 * d, d + 11):
        return unavailable("length", min_bits=max(2 * d, d + 11), d=d)
    n = len(bits) - d
    z = (2 * np.count_nonzero(bits[:-d] != bits[d:]) - n) / sqrt(n)
    return single(z, erfc(abs(z) / sqrt(2)), d=d)


def universal(bits):
    return nist.universal(bits, fixed_length=7)


def by_parameter(function, parameter, values):
    def run(bits):
        return combine((f"{parameter}={value}", function(bits, value)) for value in values)
    return run


TESTS = (
    Test("frequency", nist.TESTS[0].names, nist.frequency),
    Test("block", nist.TESTS[1].names, lambda b: nist.block_frequency(b, 100)),
    Test("poker", ("扑克检测", "Poker test", "Test du poker"), by_parameter(poker, "m", (4, 8))),
    Test("serial", ("重叠子序列", "Overlapping subsequences", "Sous-séquences chevauchantes"),
         by_parameter(nist.serial, "m", (2, 5))),
    Test("runs", nist.TESTS[2].names, lambda b: nist.runs(b, nist=False)),
    Test("runs_distribution", ("游程分布", "Runs distribution", "Répartition des suites"), runs_distribution),
    Test("longest", nist.TESTS[3].names, lambda b: nist.longest(b, ((10000, *nist.LONGEST[-1][1:]),))),
    Test("derivative", ("二元推导", "Binary derivative", "Dérivée binaire"), by_parameter(derivative, "k", (3, 7))),
    Test("autocorrelation", ("自相关", "Autocorrelation", "Autocorrélation"),
         by_parameter(autocorrelation, "d", (1, 2, 8, 16))),
    Test("rank", nist.TESTS[4].names, lambda b: nist.rank(b, profile="gm")),
    Test("cusum", nist.TESTS[12].names, lambda b: nist.cumulative(b, False)),
    Test("entropy", nist.TESTS[11].names, lambda b: nist.entropy(b, 5, margin=2)),
    Test("linear", nist.TESTS[9].names, lambda b: nist.complexity(b, first_probability=0.010417)),
    Test("universal", nist.TESTS[8].names, universal),
    Test("dft", nist.TESTS[5].names, nist.spectral),
)
