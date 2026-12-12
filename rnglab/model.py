from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass(frozen=True)
class Metric:
    key: str
    statistic: float | int | None = None
    p: float | None = None
    accepted: bool | None = None
    reason: str = ""


@dataclass(frozen=True)
class Outcome:
    metrics: list[Metric]
    parameters: dict


@dataclass(frozen=True)
class Test:
    id: str
    names: tuple[str, str, str]
    run: Callable[[np.ndarray], Outcome]


def unavailable(reason, **parameters):
    return Outcome([Metric("—", reason=reason)], parameters)


def single(statistic, p, **parameters):
    return Outcome([Metric("P", float(statistic), float(np.clip(p, 0, 1)))], parameters)


def decision(metric, alpha):
    if metric["accepted"] is not None:
        return "pass" if metric["accepted"] else "fail"
    if metric["p"] is not None:
        return "pass" if metric["p"] >= alpha else "fail"
    return "na"
