"""Offline evaluations from the BSI AIS 20/31 v2.35 draft, section 4.6."""

from math import erfc, log, sqrt

import numpy as np
from scipy.special import digamma

from . import nist
from .gm import poker
from .model import Metric, Outcome, Test, single, unavailable


T0_BITS = 65536 * 48


def disjointness(path, size):
    """AIS 20/31 (2011), §189. Test the packed source once, before segmentation."""
    if size < T0_BITS:
        return dict(state="na", duplicates=None, required=T0_BITS)
    with open(path, "rb") as stream:
        data = stream.read(T0_BITS // 8)
    if len(data) != T0_BITS // 8:
        raise OSError("样本快照不完整")
    distinct = len({data[i:i+6] for i in range(0, len(data), 6)})
    repeats = 65536 - distinct
    return dict(state="fail" if repeats else "pass", duplicates=repeats, required=T0_BITS)


def raw(bits):
    m = 20000
    if len(bits) < 5 * 2 * m:
        return unavailable("length", min_bits=5 * 2 * m)
    tuples = bits[:len(bits) // 5 * 5].reshape(-1, 5)
    zeros = np.flatnonzero(tuples[:, 0] == 0)[:m]
    ones = np.flatnonzero(tuples[:, 0] == 1)[:m]
    parameters = {"m": m, "T2_limits": [0.04, 0.025], "T4_limit": 4,
                  "lag_range": [3, 100], "top_lags": 5}
    if min(len(zeros), len(ones)) < m:
        metrics = [Metric(f"T_RRN({i})", reason="groups") for i in (1, 2)]
    else:
        metrics = []
        for i, limit in enumerate((0.04, 0.025), 1):
            difference = int(tuples[zeros, i].sum()) - int(tuples[ones, i].sum())
            metrics.append(Metric(f"T_RRN({i})", abs(difference) / m,
                                  accepted=abs(difference) <= round(limit * m)))
        parameters["M"] = int(max(zeros[-1], ones[-1])) + 1

    def z(start, lag):
        left = bits[start:start + m]
        right = bits[start + lag:start + lag + m]
        return float((2 * np.count_nonzero(left != right) - m) / sqrt(m))

    # Select lags on one window and evaluate on a disjoint window (§4.6.2).
    lags = sorted(range(3, 101), key=lambda lag: (-abs(z(0, lag)), lag))[:5]
    for lag in lags:
        value = z(20100, lag)
        metrics.append(Metric(f"T_RRN(3)/τ={lag}", value, accepted=abs(value) < 4))
    parameters["selected_lags"] = lags
    return Outcome(metrics, parameters)


def internal(bits):
    m = 20000
    if len(bits) < m:
        return unavailable("length", min_bits=m)
    sample = bits[:m]
    ones = int(sample.sum())
    chi = poker(sample, 4).metrics[0].statistic
    return Outcome([
        Metric("T_IRN(1)", ones, accepted=9655 <= ones <= 10345),
        Metric("T_IRN(2)", chi, accepted=1.03 <= chi <= 57.4),
    ], {"m": m, "T1_interval": [9655, 10345], "T3_interval": [1.03, 57.4]})


def coron(bits):
    length, q = 8, 2560
    k = len(bits) // length - q
    if k < 25600:
        return unavailable("length", min_bits=(q + 25600) * length, L=length, Q=q)
    codes = np.packbits(bits[:(q + k) * length], bitorder="big")
    distances = nist.recurrence_distances(codes, q)
    estimate = float((digamma(distances) + np.euler_gamma).mean() / log(2))
    sigma = sqrt((0.3862500 + 0.3640569 * 256 / k) * 3.3704039 / k)
    p = erfc(abs(estimate - length) / (sqrt(2) * sigma))
    return single(estimate, p, L=length, Q=q, K=k, sigma=sigma)


TESTS = (
    Test("raw", ("原始随机数黑盒检测 T_RRN", "Raw random numbers T_RRN",
                 "Nombres aléatoires bruts T_RRN"), raw),
    Test("internal", ("内部随机数黑盒检测 T_IRN", "Internal random numbers T_IRN",
                      "Nombres aléatoires internes T_IRN"), internal),
    Test("coron", ("Coron 熵统计 T5", "Coron entropy statistic T5", "Statistique d’entropie de Coron T5"), coron),
)
