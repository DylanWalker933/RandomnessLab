"""NIST SP 800-22 Rev. 1a statistics using the STS 2.1.2 default profile."""

from functools import lru_cache
from math import erfc, exp, lgamma, log, log2, sqrt, trunc

import numpy as np
from scipy.fft import rfft
from scipy.special import gammaincc, ndtr

from .model import Metric, Outcome, Test, single, unavailable


def histogram(values, size):
    return np.bincount(values, minlength=size)


def chi_square(observed, probabilities):
    expected = sum(observed) * np.asarray(probabilities)
    chi = float(np.sum((observed - expected) ** 2 / expected))
    return chi, float(gammaincc((len(expected) - 1) / 2, chi / 2))


def words(bits, m, *, circular=False):
    if circular:
        bits = np.concatenate((bits, bits[:m - 1]))
    count = len(bits) - m + 1
    codes = np.zeros(count, dtype=np.uint16)
    for shift in range(m):
        codes <<= 1
        codes |= bits[shift:shift + count]
    return codes


def frequency(bits, minimum=100):
    n = len(bits)
    if n < minimum:
        return unavailable("length", min_bits=minimum)
    z = (2 * int(bits.sum()) - n) / sqrt(n)
    return single(z, erfc(abs(z) / sqrt(2)), min_bits=minimum)


def block_frequency(bits, m=128):
    nblocks = len(bits) // m
    if not nblocks:
        return unavailable("length", M=m, min_bits=m)
    ones = bits[:nblocks * m].reshape(nblocks, m).sum(axis=1)
    chi = float((4 / m) * np.sum((ones - m / 2) ** 2))
    return single(chi, gammaincc(nblocks / 2, chi / 2), M=m, N=nblocks)


def runs(bits, *, nist=True):
    n = len(bits)
    if n < 100:
        return unavailable("length", min_bits=100)
    p = float(bits.mean())
    total = int(np.count_nonzero(bits[1:] != bits[:-1])) + 1
    if p in (0, 1) or (nist and abs(p - 0.5) >= 2 / sqrt(n)):
        return Outcome([Metric("P", total, 0.0, reason="runs_balance")], {"pi": p})
    z = (total - 2 * n * p * (1 - p)) / (2 * sqrt(n) * p * (1 - p))
    return single(total, erfc(abs(z) / sqrt(2)), pi=p)


LONGEST = (
    (128, 8, 1, (0.21484375, 0.3671875, 0.23046875, 0.1875)),
    (6272, 128, 4, (0.1174035788, 0.242955959, 0.249363483,
                     0.17517706, 0.102701071, 0.112398847)),
    (750000, 10000, 10, (0.0882, 0.2092, 0.2483, 0.1933, 0.1208, 0.0675, 0.0727)),
)


def longest_runs(bits, m):
    blocks = len(bits) // m
    data = bits[:blocks * m].reshape(blocks, m)
    index = np.arange(1, m + 1, dtype=np.int32)
    last_zero = np.maximum.accumulate(np.where(data == 0, index, 0), axis=1)
    return (index - last_zero).max(axis=1)


def longest(bits, profile=LONGEST):
    selected = [row for row in profile if len(bits) >= row[0]]
    if not selected:
        return unavailable("length", min_bits=profile[0][0])
    _, m, lower, pi = selected[-1]
    maxima = longest_runs(bits, m)
    observed = histogram(np.clip(maxima - lower, 0, len(pi) - 1), len(pi))
    return single(*chi_square(observed, pi), M=m, N=len(maxima))


def binary_ranks(bits):
    data = np.packbits(bits, bitorder="big").reshape(-1, 128)
    rows = np.ascontiguousarray(data).view(">u4").astype(np.uint32).reshape(-1, 32)
    ranks = np.zeros(len(rows), dtype=int)
    blocks = np.arange(len(rows))
    row_indices = np.arange(32)
    for column in range(31, -1, -1):
        nonzero = ((rows >> column) & 1).astype(bool)
        candidates = nonzero & (row_indices >= ranks[:, None])
        active = candidates.any(axis=1)
        src = candidates[active].argmax(axis=1)
        dst = ranks[active]
        selected = blocks[active]
        pivot = rows[selected, src].copy()
        rows[selected, src] = rows[selected, dst]
        rows[selected, dst] = pivot
        mask = ((rows[selected] >> column) & 1).astype(bool)
        mask[np.arange(len(dst)), dst] = False
        rows[selected] ^= np.where(mask, pivot[:, None], np.uint32(0))
        ranks += active
    return ranks


def rank(bits, profile="nist"):
    nblocks = len(bits) // 1024
    required = 39 if profile == "gm" else 38
    if nblocks < required:
        return unavailable("length", min_bits=required * 1024, M=32, Q=32)
    ranks = binary_ranks(bits[:nblocks * 1024])
    full = float(np.prod([1 - 2.0 ** -k for k in range(1, 33)]))
    almost = full * 2 * (1 - 2.0 ** -32) ** 2
    observed = histogram(np.clip(ranks - 30, 0, 2), 3)
    probabilities = [0.1336, 0.5776, 0.2888] if profile == "gm" else [1 - full - almost, almost, full]
    return single(*chi_square(observed, probabilities),
                  M=32, Q=32, N=nblocks)


def spectral(bits):
    n = len(bits) // 2 * 2
    if n < 1000:
        return unavailable("length", min_bits=1000)
    amplitudes = np.abs(rfft(bits[:n].astype(np.float64) * 2 - 1))[:n // 2]
    threshold = sqrt(log(20) * n)
    observed = int(np.count_nonzero(amplitudes < threshold))
    z = (observed - 0.95 * n / 2) / sqrt(n * 0.95 * 0.05 / 4)
    return single(z, erfc(abs(z) / sqrt(2)), n=n, T=threshold, N1=observed)


@lru_cache
def templates(m):
    result = []
    for code in range(2 ** m):
        pattern = format(code, f"0{m}b")
        if all(pattern[:k] != pattern[-k:] for k in range(1, m)):
            result.append(code)
    return np.array(result, dtype=np.int64)


def nonoverlap(bits):
    m, nblocks = 9, 8
    block_size = len(bits) // nblocks
    mean = (block_size - m + 1) / 2 ** m
    if mean < 5:
        return unavailable("length", min_bits=20544, m=m, N=nblocks)
    var = block_size * (1 / 2 ** m - (2 * m - 1) / 2 ** (2 * m))
    # An unbordered template cannot overlap itself, so every hit counts.
    counts = np.array([
        histogram(words(block, m), 2 ** m)[templates(m)]
        for block in bits[:nblocks * block_size].reshape(nblocks, block_size)
    ])
    chi = ((counts - mean) ** 2 / var).sum(axis=0)
    pvalues = gammaincc(nblocks / 2, chi / 2)
    return Outcome([Metric(format(int(t), f"0{m}b"), float(s), float(p))
                    for t, s, p in zip(templates(m), chi, pvalues)],
                   {"m": m, "M": block_size, "N": nblocks, "templates": len(chi)})


def overlap(bits):
    m, block_size = 9, 1032
    count = len(bits) // block_size
    if count < 968:
        return unavailable("length", min_bits=968 * block_size, m=m, M=block_size)
    all_words = words(bits[:count * block_size], m)
    starts = np.arange(count)[:, None] * block_size + np.arange(block_size - m + 1)
    matches = (all_words[starts] == 2 ** m - 1).sum(axis=1)
    eta = (block_size - m + 1) / 2 ** (m + 1)
    probs = [exp(-eta)]
    for u in range(1, 5):
        terms = [exp(-eta - u * log(2) + l * log(eta) - lgamma(l + 1)
                     + lgamma(u) - lgamma(l) - lgamma(u - l + 1))
                 for l in range(1, u + 1)]
        probs.append(sum(terms))
    probs.append(1 - sum(probs))
    return single(*chi_square(histogram(np.minimum(matches, 5), 6), probs),
                  m=m, M=block_size, N=count)


UNIVERSAL_MIN = (387840, 904960, 2068480, 4654080, 10342400, 22753280,
                 49643520, 107560960, 231669760, 496435200, 1059061760)
UNIVERSAL_MEAN = (5.2177052, 6.1962507, 7.1836656, 8.1764248, 9.1723243,
                  10.170032, 11.168765, 12.168070, 13.167693, 14.167488, 15.167379)
UNIVERSAL_VAR = (2.954, 3.125, 3.238, 3.311, 3.356, 3.384, 3.401,
                 3.410, 3.416, 3.419, 3.421)


def recurrence_distances(codes, q):
    order = codes.argsort(kind="stable")
    previous = np.concatenate(([-1], order[:-1]))
    previous[1:][codes[order[1:]] != codes[order[:-1]]] = -1
    return (order - previous)[order >= q]


def universal(bits, fixed_length=None):
    index = (int(np.searchsorted(UNIVERSAL_MIN, len(bits), side="right")) - 1
             if fixed_length is None else fixed_length - 6)
    if index < 0 or len(bits) < UNIVERSAL_MIN[index]:
        return unavailable("length", min_bits=UNIVERSAL_MIN[max(0, index)])
    length = index + 6
    blocks = len(bits) // length
    codes = words(bits[:blocks * length], length)[::length]
    q = 10 * (2 ** length)
    k = blocks - q
    phi = float(np.log2(recurrence_distances(codes, q)).mean())
    correction = 0.7 - 0.8 / length + (4 + 32 / length) * k ** (-3 / length) / 15
    sigma = correction * sqrt(UNIVERSAL_VAR[index] / k)
    p = erfc(abs(phi - UNIVERSAL_MEAN[index]) / (sqrt(2) * sigma))
    return single(phi, p, L=length, Q=q, K=k)


def berlekamp_massey(value, m):
    """Integer bitsets hold GF(2) polynomial coefficients and prior input."""
    history, connection, previous, complexity, displacement = 0, 1, 1, 0, 1
    for position in range(m):
        history = (history << 1) | (value & 1)
        value >>= 1
        if (connection & history).bit_count() & 1:
            updated = connection ^ (previous << displacement)
            if 2 * complexity <= position:
                complexity = position + 1 - complexity
                previous = connection
                displacement = 0
            connection = updated
        displacement += 1
    return complexity


def complexity(bits, m=500, first_probability=0.01047):
    count = len(bits) // m
    if count < 200:
        return unavailable("length", min_bits=200 * m, M=m)
    packed = np.packbits(bits[:count * m].reshape(count, m), axis=1, bitorder="little")
    lengths = np.array([berlekamp_massey(int.from_bytes(row, "little"), m) for row in packed])
    mean = m / 2 + (9 + (-1) ** (m + 1)) / 36 - (m / 3 + 2 / 9) * 2.0 ** -m
    normalized = (-1) ** m * (lengths - mean) + 2 / 9
    categories = np.searchsorted([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5],
                                 normalized, side="left")
    probabilities = [first_probability, 0.03125, 0.125, 0.5, 0.25, 0.0625, 0.020833]
    return single(*chi_square(histogram(categories, 7), probabilities), M=m, N=count)


def circular_counts(bits, m):
    counts = histogram(words(bits, m, circular=True), 2 ** m)
    return [counts.reshape(-1, 2 ** (m - r)).sum(axis=1) for r in range(max(0, m - 2), m + 1)]


def serial(bits, m=16):
    n = len(bits)
    if m >= trunc(log2(n)) - 2:
        return unavailable("length", min_bits=2 ** (m + 3), m=m)
    counts = circular_counts(bits, m)[-3:][::-1]
    psi = [len(c) * np.dot(c.astype(float), c) / n - n for c in counts]
    stats = [psi[0] - psi[1], psi[0] - 2 * psi[1] + psi[2]]
    return Outcome([Metric(f"P{i}", s, float(gammaincc(2 ** (m - i - 1), max(s, 0) / 2)))
                    for i, s in enumerate(stats, 1)], {"m": m})


def entropy(bits, m=10, margin=5):
    n = len(bits)
    if m >= trunc(log2(n)) - margin:
        return unavailable("length", min_bits=2 ** (m + margin + 1), m=m)
    counts = circular_counts(bits, m + 1)[-2:]
    phi = []
    for c in counts:
        p = c[c > 0] / n
        phi.append(float(np.dot(p, np.log(p))))
    chi = max(0.0, 2 * n * (log(2) - phi[0] + phi[1]))
    return single(chi, gammaincc(2 ** (m - 1), chi / 2), m=m)


def walk(bits):
    return np.cumsum(bits.astype(np.int32) * 2 - 1, dtype=np.int32)


def cusum_p(n, z):
    limit = n // z
    hi = trunc((limit - 1) / 4)
    a = np.arange(trunc((-limit + 1) / 4), hi + 1)
    b = np.arange(trunc((-limit - 3) / 4), hi + 1)
    q = z / sqrt(n)
    return float(np.clip(1 - (ndtr((4 * a + 1) * q) - ndtr((4 * a - 1) * q)).sum()
                         + (ndtr((4 * b + 3) * q) - ndtr((4 * b + 1) * q)).sum(), 0, 1))


def cumulative(bits, both=True):
    n = len(bits)
    if n < 100:
        return unavailable("length", min_bits=100)
    sums = walk(bits)
    low, high = min(0, int(sums.min())), max(0, int(sums.max()))
    forward = max(-low, high)
    reverse = max(high - int(sums[-1]), int(sums[-1]) - low)
    result = [Metric("F", forward, cusum_p(n, forward))]
    if both:
        result.append(Metric("R", reverse, cusum_p(n, reverse)))
    return Outcome(result, {})


def excursions(bits, variant=False):
    sums = walk(bits)
    returns = np.flatnonzero(sums == 0)
    cycles = len(returns) + int(sums[-1] != 0)
    minimum = max(500, int(np.ceil(0.005 * sqrt(len(bits)))))
    if cycles < minimum:
        return unavailable("cycles", J=cycles, min_J=minimum)
    end = 9 if variant else 4
    metrics = []
    for x in (*range(-end, 0), *range(1, end + 1)):
        visits = np.flatnonzero(sums == x)
        if variant:
            p = erfc(abs(len(visits) - cycles) / sqrt(2 * cycles * (4 * abs(x) - 2)))
            metrics.append(Metric(str(x), len(visits), p))
        else:
            visit_counts = histogram(np.searchsorted(returns, visits), cycles)
            observed = histogram(np.minimum(visit_counts, 5), 6)
            a = 1 / (2 * abs(x))
            pi = [1 - a, *[a ** 2 * (1 - a) ** i for i in range(4)], a * (1 - a) ** 4]
            metrics.append(Metric(str(x), *chi_square(observed, pi)))
    return Outcome(metrics, {"J": cycles, "min_J": minimum})


TESTS = (
    Test("frequency", ("单比特频数", "Frequency (monobit)", "Fréquence monobit"), frequency),
    Test("block", ("块内频数", "Block frequency", "Fréquence par bloc"), block_frequency),
    Test("runs", ("游程总数", "Runs", "Nombre de suites"), runs),
    Test("longest", ("块内最长 1 游程", "Longest run of ones", "Plus longue suite de 1"), longest),
    Test("rank", ("二元矩阵秩", "Binary matrix rank", "Rang de matrice binaire"), rank),
    Test("dft", ("离散傅里叶变换", "Spectral DFT", "Transformée de Fourier discrète"), spectral),
    Test("nonoverlap", ("非重叠模板匹配", "Non-overlapping templates", "Motifs sans chevauchement"), nonoverlap),
    Test("overlap", ("重叠模板匹配", "Overlapping templates", "Motifs avec chevauchement"), overlap),
    Test("universal", ("Maurer 通用统计", "Maurer universal", "Test universel de Maurer"), universal),
    Test("linear", ("线性复杂度", "Linear complexity", "Complexité linéaire"), complexity),
    Test("serial", ("序列检验", "Serial", "Test sériel"), serial),
    Test("entropy", ("近似熵", "Approximate entropy", "Entropie approximative"), entropy),
    Test("cusum", ("累加和", "Cumulative sums", "Sommes cumulées"), cumulative),
    Test("excursions", ("随机游走", "Random excursions", "Excursions aléatoires"), excursions),
    Test("excursions_variant", ("随机游走变量", "Excursions variant", "Variante des excursions"), lambda b: excursions(b, True)),
)
