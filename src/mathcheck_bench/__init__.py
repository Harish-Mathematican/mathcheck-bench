"""mathcheck-bench: a labeled test suite and scorecard for math answer checkers."""

from .cases import Case, load_cases
from .metrics import Metrics, compute_metrics, mcnemar
from .runner import Result, Scorecard, run

__all__ = ["Case", "load_cases", "Metrics", "compute_metrics", "mcnemar", "Result", "Scorecard", "run"]
__version__ = "0.2.0.dev0"
