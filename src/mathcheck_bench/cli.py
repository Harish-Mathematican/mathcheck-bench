"""Command line: `mathcheck-bench run --checker math-verify`."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .cases import load_cases
from .checkers import BUILTIN, get_checker
from .runner import Scorecard, run


def print_scorecard(card: Scorecard, show_failures: bool) -> None:
    print(f"\n== {card.checker} ==")
    print(f"{'category':<20}{'correct':>10}{'errors':>8}")
    for cat, row in card.by_category().items():
        print(f"{cat:<20}{row['correct']:>5}/{row['total']:<4}{row['errors']:>8}")
    print(f"{'overall':<20}{card.accuracy:>9.1%}{len(card.errors):>8}")
    if show_failures:
        for r in card.failures:
            expected = "equivalent" if r.case.equivalent else "NOT equivalent"
            print(f"  wrong  {r.case.id}: {r.case.reference!r} vs {r.case.answer!r} (should be {expected})")
        for r in card.errors:
            print(f"  error  {r.case.id}: {r.error}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mathcheck-bench")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="score a checker on the suite")
    p_run.add_argument("--checker", required=True,
                       help=f"'all', a built-in ({', '.join(BUILTIN)}), or module:function")
    p_run.add_argument("--cases", help="path to a JSONL file (default: bundled suite)")
    p_run.add_argument("--failures", action="store_true", help="list every wrong or crashed case")
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    names = list(BUILTIN) if args.checker == "all" else [args.checker]
    for name in names:
        try:
            checker = get_checker(name)
        except (KeyError, ImportError, AttributeError) as exc:
            print(f"cannot load checker {name!r}: {exc}", file=sys.stderr)
            return 2
        print_scorecard(run(checker, name, cases), args.failures)
    return 0


if __name__ == "__main__":
    sys.exit(main())
