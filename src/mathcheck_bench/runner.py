"""Run a checker over the suite and summarize the results."""

from __future__ import annotations

import inspect
import signal
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional

from .cases import Case, load_cases
from .checkers import Checker
from .context import differs_from_default
from .metrics import Metrics, compute_metrics


class CheckerTimeout(Exception):
    """Raised when one comparison takes longer than the per-case time limit."""


@dataclass
class Result:
    case: Case
    verdict: Optional[bool]  # None means no verdict: the checker crashed or timed out
    error: Optional[str] = None
    error_kind: Optional[str] = None  # "crash" or "timeout"
    seconds: float = 0.0

    @property
    def correct(self) -> bool:
        return self.verdict is not None and self.verdict == self.case.equivalent


@dataclass
class Scorecard:
    checker: str
    results: List[Result] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        """Strict accuracy: a crash or timeout counts as a wrong answer."""
        return sum(r.correct for r in self.results) / len(self.results) if self.results else 0.0

    @property
    def errors(self) -> List[Result]:
        return [r for r in self.results if r.verdict is None]

    @property
    def failures(self) -> List[Result]:
        """Cases the checker answered, but answered wrong (no-verdict cases are listed separately)."""
        return [r for r in self.results if r.verdict is not None and not r.correct]

    @property
    def false_accepts(self) -> List[Result]:
        """Said "equivalent" when the answer is wrong. The worse error for RL rewards."""
        return [r for r in self.failures if r.verdict]

    @property
    def false_rejects(self) -> List[Result]:
        """Said "not equivalent" to a correct answer, which deflates benchmark scores."""
        return [r for r in self.failures if not r.verdict]

    @property
    def metrics(self) -> Metrics:
        return compute_metrics(self.results)

    def context_report(self) -> Dict[str, object]:
        """How well the checker follows context, using cases that have variants.

        A context-blind checker gives the same verdict for a base case and its variant, so
        whenever their labels differ it must get one of them wrong.
        """
        families: Dict[str, List[Result]] = defaultdict(list)
        for r in self.results:
            families[r.case.family].append(r)
        with_variants = {f: rs for f, rs in families.items() if len(rs) > 1}
        by_field: Dict[str, List[bool]] = defaultdict(list)
        for rs in with_variants.values():
            for r in rs:
                if r.case.variant_of:
                    for key in differs_from_default(r.case.context):
                        by_field[key].append(r.correct)
        return {
            "families": len(with_variants),
            "family_accuracy": (
                sum(all(r.correct for r in rs) for rs in with_variants.values()) / len(with_variants)
                if with_variants else None
            ),
            "base_accuracy": _acc([r for r in self.results if r.case.variant_of is None]),
            "variant_accuracy": _acc([r for r in self.results if r.case.variant_of]),
            "by_field": {k: sum(v) / len(v) for k, v in sorted(by_field.items())},
        }

    def by_category(self) -> Dict[str, Dict[str, int]]:
        table: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0, "errors": 0})
        for r in self.results:
            row = table[r.case.category]
            row["total"] += 1
            row["correct"] += r.correct
            row["errors"] += r.verdict is None
        return dict(sorted(table.items()))


def _acc(results: List[Result]) -> Optional[float]:
    return sum(r.correct for r in results) / len(results) if results else None


def accepts_context(checker: Checker) -> bool:
    """True if the checker can take a third `context` argument."""
    try:
        params = inspect.signature(checker).parameters.values()
    except (TypeError, ValueError):
        return False
    positional = [p for p in params if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    return (
        any(p.name == "context" or p.kind in (p.VAR_KEYWORD, p.VAR_POSITIONAL) for p in params)
        or len(positional) >= 3
    )


@contextmanager
def _time_limit(seconds: Optional[float]) -> Iterator[None]:
    """Interrupt the block after `seconds` (Unix main thread only; otherwise no limit)."""
    usable = (
        seconds
        and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
    )
    if not usable:
        yield
        return

    def _raise(signum, frame):  # noqa: ARG001
        raise CheckerTimeout(f"no verdict within {seconds}s")

    previous = signal.signal(signal.SIGALRM, _raise)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def run(
    checker: Checker,
    name: str = "custom",
    cases: Optional[List[Case]] = None,
    timeout: Optional[float] = 10.0,
) -> Scorecard:
    """Run `checker` on every case.

    A checker is `check(reference, answer)` or, if it understands context,
    `check(reference, answer, context=None)`; it then receives each case's resolved context.

    A crash or a timeout is recorded as "no verdict", never as a verdict, so a checker cannot
    score a correct "not equivalent" by failing to parse a wrong answer.
    """
    card = Scorecard(checker=name)
    with_context = accepts_context(checker)
    for case in cases if cases is not None else load_cases():
        start = time.perf_counter()
        try:
            with _time_limit(timeout):
                if with_context:
                    verdict = bool(checker(case.reference, case.answer, context=case.context))
                else:
                    verdict = bool(checker(case.reference, case.answer))
            card.results.append(Result(case, verdict, seconds=time.perf_counter() - start))
        except CheckerTimeout as exc:
            card.results.append(Result(case, None, str(exc), "timeout", time.perf_counter() - start))
        except Exception as exc:  # noqa: BLE001 - any crash is data for the scorecard
            text = str(exc).strip()
            first_line = text.splitlines()[0] if text else ""
            card.results.append(
                Result(case, None, f"{type(exc).__name__}: {first_line}"[:200], "crash",
                       time.perf_counter() - start)
            )
    return card
