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
    print(f"{'category':<22}{'correct':>10}{'errors':>8}")
    for cat, row in card.by_category().items():
        print(f"{cat:<22}{row['correct']:>5}/{row['total']:<4}{row['errors']:>8}")
    print(f"{'overall':<22}{card.accuracy:>9.1%}{len(card.errors):>8}")
    print(f"false accepts: {len(card.false_accepts)}   false rejects: {len(card.false_rejects)}")
    if show_failures:
        for r in card.failures:
            kind = "false accept" if r.verdict else "false reject"
            print(f"  {kind:<13} {r.case.id}: {r.case.reference!r} vs {r.case.answer!r}")
        for r in card.errors:
            print(f"  error         {r.case.id}: {r.error}")


def markdown_table(cards: List[Scorecard]) -> str:
    """A per-category comparison table, ready to paste into a README."""
    cats = sorted({c for card in cards for c in card.by_category()})
    lines = ["| Category | Cases | " + " | ".join(c.checker for c in cards) + " |",
             "|---|---:|" + "---:|" * len(cards)]
    for cat in cats:
        total = cards[0].by_category()[cat]["total"]
        cells = [f"{card.by_category()[cat]['correct'] / total:.0%}" for card in cards]
        lines.append(f"| {cat} | {total} | " + " | ".join(cells) + " |")
    n = len(cards[0].results)
    lines.append(f"| **overall** | **{n}** | " + " | ".join(f"**{c.accuracy:.1%}**" for c in cards) + " |")
    lines.append("| false accepts | | " + " | ".join(str(len(c.false_accepts)) for c in cards) + " |")
    lines.append("| false rejects | | " + " | ".join(str(len(c.false_rejects)) for c in cards) + " |")
    lines.append("| crashed | | " + " | ".join(str(len(c.errors)) for c in cards) + " |")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mathcheck-bench")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="score a checker on the suite")
    p_run.add_argument("--checker", required=True,
                       help=f"'all', a built-in ({', '.join(BUILTIN)}), or module:function")
    p_run.add_argument("--cases", help="path to a JSONL file (default: bundled suite)")
    p_run.add_argument("--failures", action="store_true", help="list every wrong or crashed case")
    p_run.add_argument("--format", choices=["text", "markdown"], default="text")
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    names = list(BUILTIN) if args.checker == "all" else [args.checker]
    cards = []
    for name in names:
        try:
            checker = get_checker(name)
        except (KeyError, ImportError, AttributeError) as exc:
            print(f"cannot load checker {name!r}: {exc}", file=sys.stderr)
            return 2
        cards.append(run(checker, name, cases))
    if args.format == "markdown":
        print(markdown_table(cards))
    else:
        for card in cards:
            print_scorecard(card, args.failures)
    return 0


if __name__ == "__main__":
    sys.exit(main())
