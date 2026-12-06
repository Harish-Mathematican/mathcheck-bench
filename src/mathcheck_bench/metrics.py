"""Metrics for a checker's verdicts. "Positive" means the pair is labeled equivalent.

Answered cases are split into a confusion matrix (TP, FN, FP, TN). Cases with no verdict
(crash or timeout) are kept out of that matrix and reported as coverage instead, so that
parser coverage and comparison quality can be read separately.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence

if TYPE_CHECKING:  # pragma: no cover
    from .runner import Result


def _ratio(num: float, den: float) -> Optional[float]:
    return num / den if den else None


@dataclass
class Metrics:
    total: int
    answered: int
    crashes: int
    timeouts: int
    tp: int
    fn: int
    fp: int
    tn: int
    strict_accuracy: float  # correct / total; no verdict counts as wrong
    coverage: float  # answered / total
    answered_accuracy: Optional[float]  # correct / answered
    sensitivity: Optional[float]  # TP / (TP + FN): correct answers accepted
    specificity: Optional[float]  # TN / (TN + FP): wrong answers rejected
    false_accept_rate: Optional[float]  # FP / (FP + TN)
    false_reject_rate: Optional[float]  # FN / (TP + FN)
    balanced_accuracy: Optional[float]
    mcc: Optional[float]  # Matthews correlation coefficient, -1..1
    macro_category_accuracy: float  # mean of per-category strict accuracy
    total_seconds: float
    mean_ms: float
    max_ms: float

    def as_dict(self) -> Dict[str, object]:
        return asdict(self)


def compute_metrics(results: Sequence["Result"]) -> Metrics:
    tp = fn = fp = tn = crashes = timeouts = 0
    per_cat: Dict[str, List[bool]] = defaultdict(list)
    for r in results:
        per_cat[r.case.category].append(r.correct)
        if r.verdict is None:
            if r.error_kind == "timeout":
                timeouts += 1
            else:
                crashes += 1
        elif r.case.equivalent:
            tp, fn = (tp + 1, fn) if r.verdict else (tp, fn + 1)
        else:
            fp, tn = (fp + 1, tn) if r.verdict else (fp, tn + 1)

    total = len(results)
    answered = tp + fn + fp + tn
    sens = _ratio(tp, tp + fn)
    spec = _ratio(tn, tn + fp)
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    secs = [r.seconds for r in results]
    return Metrics(
        total=total,
        answered=answered,
        crashes=crashes,
        timeouts=timeouts,
        tp=tp, fn=fn, fp=fp, tn=tn,
        strict_accuracy=_ratio(tp + tn, total) or 0.0,
        coverage=_ratio(answered, total) or 0.0,
        answered_accuracy=_ratio(tp + tn, answered),
        sensitivity=sens,
        specificity=spec,
        false_accept_rate=_ratio(fp, fp + tn),
        false_reject_rate=_ratio(fn, tp + fn),
        balanced_accuracy=(sens + spec) / 2 if sens is not None and spec is not None else None,
        mcc=(tp * tn - fp * fn) / denom if denom else None,
        macro_category_accuracy=(
            sum(sum(v) / len(v) for v in per_cat.values()) / len(per_cat) if per_cat else 0.0
        ),
        total_seconds=sum(secs),
        mean_ms=1000 * sum(secs) / total if total else 0.0,
        max_ms=1000 * max(secs) if secs else 0.0,
    )


def mcnemar(a: Sequence["Result"], b: Sequence["Result"]) -> Dict[str, float]:
    """Exact (binomial) McNemar test on strict correctness of two checkers over the same cases.

    Returns the discordant counts and a two-sided p-value. A small p-value (say < 0.05)
    means the accuracy difference is unlikely to be chance on this suite.
    """
    by_id = {r.case.id: r.correct for r in b}
    only_a = sum(1 for r in a if r.correct and not by_id[r.case.id])
    only_b = sum(1 for r in a if not r.correct and by_id[r.case.id])
    n, k = only_a + only_b, min(only_a, only_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n if n else 1.0
    return {"only_a_correct": only_a, "only_b_correct": only_b, "p_value": min(1.0, 2 * tail)}
