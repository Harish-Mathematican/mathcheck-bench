"""Run a checker over the suite and summarize the results."""

from __future__ import annotations

import signal
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional

from .cases import Case, load_cases
from .checkers import Checker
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

    def by_category(self) -> Dict[str, Dict[str, int]]:
        table: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0, "errors": 0})
        for r in self.results:
            row = table[r.case.category]
            row["total"] += 1
            row["correct"] += r.correct
            row["errors"] += r.verdict is None
        return dict(sorted(table.items()))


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

    A crash or a timeout is recorded as "no verdict", never as a verdict, so a checker cannot
    score a correct "not equivalent" by failing to parse a wrong answer.
    """
    card = Scorecard(checker=name)
    for case in cases if cases is not None else load_cases():
        start = time.perf_counter()
        try:
            with _time_limit(timeout):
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
