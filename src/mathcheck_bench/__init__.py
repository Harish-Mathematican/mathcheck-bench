"""mathcheck-bench: a labeled test suite and scorecard for math answer checkers."""

from .cases import Case, load_cases
from .runner import Result, Scorecard, run

__all__ = ["Case", "load_cases", "Result", "Scorecard", "run"]
__version__ = "0.1.0.dev0"
