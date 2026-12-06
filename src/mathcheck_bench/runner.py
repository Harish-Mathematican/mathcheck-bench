"""Run a checker over the suite and summarize the results by category."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .cases import Case, load_cases
from .checkers import Checker


@dataclass
class Result:
    case: Case
    verdict: Optional[bool]  # None means the checker crashed
    error: Optional[str] = None

    @property
    def correct(self) -> bool:
        return self.verdict is not None and self.verdict == self.case.equivalent


@dataclass
class Scorecard:
    checker: str
    results: List[Result] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return sum(r.correct for r in self.results) / len(self.results) if self.results else 0.0

    @property
    def errors(self) -> List[Result]:
        return [r for r in self.results if r.verdict is None]

    @property
    def failures(self) -> List[Result]:
        """Cases the checker answered, but answered wrong (crashes are listed separately)."""
        return [r for r in self.results if r.verdict is not None and not r.correct]

    @property
    def false_accepts(self) -> List[Result]:
        """Said "equivalent" when the answer is wrong. The worse error for RL rewards."""
        return [r for r in self.failures if r.verdict]

    @property
    def false_rejects(self) -> List[Result]:
        """Said "not equivalent" to a correct answer, which deflates benchmark scores."""
        return [r for r in self.failures if not r.verdict]

    def by_category(self) -> Dict[str, Dict[str, int]]:
        table: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0, "errors": 0})
        for r in self.results:
            row = table[r.case.category]
            row["total"] += 1
            row["correct"] += r.correct
            row["errors"] += r.verdict is None
        return dict(sorted(table.items()))


def run(checker: Checker, name: str = "custom", cases: Optional[List[Case]] = None) -> Scorecard:
    """Run `checker` on every case. A crash is recorded as an error, never as a verdict."""
    card = Scorecard(checker=name)
    for case in cases if cases is not None else load_cases():
        try:
            verdict = bool(checker(case.reference, case.answer))
            card.results.append(Result(case, verdict))
        except Exception as exc:  # noqa: BLE001 - any crash is data for the scorecard
            first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
            card.results.append(Result(case, None, f"{type(exc).__name__}: {first_line}"[:200]))
    return card
