"""Command line.

    mathcheck-bench run --checker math-verify            # scorecard
    mathcheck-bench run --checker all --format markdown  # README table
    mathcheck-bench run --checker all --format json      # full per-case record
    mathcheck-bench blind --sample 50 --seed 0           # unlabeled sample for a second annotator
    mathcheck-bench agreement my_labels.jsonl            # Cohen's kappa vs the suite labels
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
from typing import List, Optional

from .cases import load_cases
from .checkers import BUILTIN, get_checker
from .environment import environment_report
from .metrics import mcnemar
from .runner import Scorecard, run


def _pct(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{x:.1%}"


def _num(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def print_scorecard(card: Scorecard, show_failures: bool) -> None:
    m = card.metrics
    print(f"\n== {card.checker} ==")
    print(f"{'category':<22}{'correct':>10}{'no verdict':>12}")
    for cat, row in card.by_category().items():
        print(f"{cat:<22}{row['correct']:>5}/{row['total']:<4}{row['errors']:>12}")
    print(f"{'overall (strict)':<22}{m.strict_accuracy:>9.1%}{m.total - m.answered:>12}")
    print(f"false accepts: {m.fp}   false rejects: {m.fn}   crashes: {m.crashes}   timeouts: {m.timeouts}")
    print(f"coverage {_pct(m.coverage)} | sensitivity {_pct(m.sensitivity)} | specificity "
          f"{_pct(m.specificity)} | balanced acc {_pct(m.balanced_accuracy)} | MCC {_num(m.mcc)} | "
          f"{m.mean_ms:.1f} ms/case")
    if any(r.case.variant_of for r in card.results):
        rep = card.context_report()
        fields = ", ".join(f"{k} {_pct(v)}" for k, v in rep["by_field"].items())
        print(f"context: {rep['families']} families, all contexts right in "
              f"{_pct(rep['family_accuracy'])} | variants {_pct(rep['variant_accuracy'])} | {fields}")
    if show_failures:
        for r in card.failures:
            kind = "false accept" if r.verdict else "false reject"
            print(f"  {kind:<13} {r.case.id}: {r.case.reference!r} vs {r.case.answer!r}")
        for r in card.errors:
            print(f"  {r.error_kind:<13} {r.case.id}: {r.error}")


def context_markdown(cards: List[Scorecard]) -> str:
    reps = [c.context_report() for c in cards]
    fields = sorted({k for r in reps for k in r["by_field"]})
    head = "| " + " | ".join(c.checker for c in cards) + " |"
    out = ["**Context handling** (cases with variants; a context-blind checker cannot pass a family "
           "whose labels differ)", "", "| Measure " + head, "|---|" + "---:|" * len(cards),
           "| Families where every context is judged right | " +
           " | ".join(_pct(r["family_accuracy"]) for r in reps) + " |",
           "| Accuracy on variants | " + " | ".join(_pct(r["variant_accuracy"]) for r in reps) + " |"]
    for f in fields:
        out.append(f"| Variants that change `{f}` | " +
                   " | ".join(_pct(r["by_field"].get(f)) for r in reps) + " |")
    return "\n".join(out)


def markdown_tables(cards: List[Scorecard], env: dict) -> str:
    """Category table, metrics table, pairwise significance and environment, for a README."""
    cats = sorted({c for card in cards for c in card.by_category()})
    head = "| " + " | ".join(c.checker for c in cards) + " |"
    out = ["**Strict accuracy by category** (no verdict counts as wrong)", "",
           "| Category | Cases " + head, "|---|---:|" + "---:|" * len(cards)]
    for cat in cats:
        total = cards[0].by_category()[cat]["total"]
        cells = [f"{card.by_category()[cat]['correct'] / total:.0%}" for card in cards]
        out.append(f"| {cat} | {total} | " + " | ".join(cells) + " |")

    ms = [c.metrics for c in cards]
    rows = [
        ("Strict accuracy", [_pct(m.strict_accuracy) for m in ms]),
        ("Macro category accuracy", [_pct(m.macro_category_accuracy) for m in ms]),
        ("Coverage (gave a verdict)", [_pct(m.coverage) for m in ms]),
        ("Accuracy on answered cases", [_pct(m.answered_accuracy) for m in ms]),
        ("Sensitivity (correct answers accepted)", [_pct(m.sensitivity) for m in ms]),
        ("Specificity (wrong answers rejected)", [_pct(m.specificity) for m in ms]),
        ("False accept rate", [_pct(m.false_accept_rate) for m in ms]),
        ("False reject rate", [_pct(m.false_reject_rate) for m in ms]),
        ("Balanced accuracy", [_pct(m.balanced_accuracy) for m in ms]),
        ("MCC", [_num(m.mcc) for m in ms]),
        ("False accepts / false rejects", [f"{m.fp} / {m.fn}" for m in ms]),
        ("Crashes / timeouts", [f"{m.crashes} / {m.timeouts}" for m in ms]),
        ("Mean time per case", [f"{m.mean_ms:.1f} ms" for m in ms]),
    ]
    out += ["", "**Metrics** (rates other than strict accuracy use answered cases only)", "",
            "| Metric " + head, "|---|" + "---:|" * len(cards)]
    out += [f"| {name} | " + " | ".join(vals) + " |" for name, vals in rows]

    if any(r.case.variant_of for r in cards[0].results):
        out += ["", context_markdown(cards)]

    if len(cards) > 1:
        out += ["", "**Paired comparison** (exact McNemar test on strict correctness)", "",
                "| A | B | only A correct | only B correct | p-value |", "|---|---|---:|---:|---:|"]
        for a, b in itertools.combinations(cards, 2):
            t = mcnemar(a.results, b.results)
            out.append(f"| {a.checker} | {b.checker} | {t['only_a_correct']} | "
                       f"{t['only_b_correct']} | {t['p_value']:.2g} |")

    pk = ", ".join(f"{k} {v}" for k, v in env["packages"].items() if v)
    out += ["", f"*mathcheck-bench {env['mathcheck_bench']}, Python {env['python']}, {pk}. "
                f"Suite sha256 `{env['suite_sha256'][:12]}`, {env['cases']} cases, "
                f"{env['timeout_seconds']}s timeout per case.*"]
    return "\n".join(out)


def json_report(cards: List[Scorecard], env: dict) -> str:
    report = {
        "environment": env,
        "checkers": [
            {
                "name": c.checker,
                "metrics": c.metrics.as_dict(),
                "context": c.context_report(),
                "results": [
                    {"id": r.case.id, "variant_of": r.case.variant_of,
                     "equivalent": r.case.equivalent, "verdict": r.verdict,
                     "error_kind": r.error_kind, "error": r.error, "seconds": round(r.seconds, 6)}
                    for r in c.results
                ],
            }
            for c in cards
        ],
        "paired": [
            {"a": a.checker, "b": b.checker, **mcnemar(a.results, b.results)}
            for a, b in itertools.combinations(cards, 2)
        ],
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


def cohen_kappa(x: List[bool], y: List[bool]) -> float:
    n = len(x)
    po = sum(a == b for a, b in zip(x, y)) / n
    px, py = sum(x) / n, sum(y) / n
    pe = px * py + (1 - px) * (1 - py)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mathcheck-bench")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="score one or more checkers on the suite")
    p_run.add_argument("--checker", required=True,
                       help=f"'all', a built-in ({', '.join(BUILTIN)}), or module:function")
    p_run.add_argument("--cases", help="path to a JSONL file (default: bundled suite)")
    p_run.add_argument("--failures", action="store_true", help="list every wrong or no-verdict case")
    p_run.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    p_run.add_argument("--variants", action="store_true",
                       help="also score each case's context variants and report context handling")
    p_run.add_argument("--source", choices=["all", "curated", "generated"], default="all",
                       help="score only hand-written (curated) or template (generated) cases")
    p_run.add_argument("--timeout", type=float, default=10.0,
                       help="seconds per comparison before it counts as a timeout (0 = none)")

    p_blind = sub.add_parser("blind", help="print an unlabeled random sample for a second annotator")
    p_blind.add_argument("--sample", type=int, default=50)
    p_blind.add_argument("--seed", type=int, default=0)

    p_agree = sub.add_parser("agreement", help="Cohen's kappa between your labels and the suite")
    p_agree.add_argument("labels", help="JSONL with 'id' and 'equivalent' fields")

    args = parser.parse_args(argv)
    cases = load_cases(getattr(args, "cases", None), variants=getattr(args, "variants", False))

    src = getattr(args, "source", "all")
    if src != "all":
        cases = [c for c in cases if (c.source == "curated") == (src == "curated")]

    if args.command == "blind":
        rng = random.Random(args.seed)
        for c in sorted(rng.sample(cases, min(args.sample, len(cases))), key=lambda c: c.id):
            print(json.dumps({"id": c.id, "reference": c.reference, "answer": c.answer,
                              "equivalent": None}, ensure_ascii=False))
        return 0

    if args.command == "agreement":
        gold = {c.id: c for c in cases}
        mine = [json.loads(line) for line in open(args.labels, encoding="utf-8") if line.strip()]
        mine = [m for m in mine if isinstance(m.get("equivalent"), bool) and m["id"] in gold]
        if not mine:
            print("no labeled rows found (set 'equivalent' to true or false)", file=sys.stderr)
            return 2
        x = [m["equivalent"] for m in mine]
        y = [gold[m["id"]].equivalent for m in mine]
        print(f"rows: {len(x)}  raw agreement: {sum(a == b for a, b in zip(x, y)) / len(x):.1%}  "
              f"Cohen's kappa: {cohen_kappa(x, y):.3f}")
        for m, a, b in zip(mine, x, y):
            if a != b:
                print(f"  disagree {m['id']}: you={a} suite={b}  ({gold[m['id']].note})")
        return 0

    names = list(BUILTIN) if args.checker == "all" else [args.checker]
    timeout = args.timeout or None
    cards = []
    for name in names:
        try:
            checker = get_checker(name)
        except (KeyError, ImportError, AttributeError) as exc:
            print(f"cannot load checker {name!r}: {exc}", file=sys.stderr)
            return 2
        cards.append(run(checker, name, cases, timeout=timeout))
    env = environment_report(args.cases, len(cases), timeout)
    if args.format == "markdown":
        print(markdown_tables(cards, env))
    elif args.format == "json":
        print(json_report(cards, env))
    else:
        for card in cards:
            print_scorecard(card, args.failures)
        print(f"\nsuite sha256 {env['suite_sha256'][:12]} | {env['cases']} cases | "
              f"python {env['python']} | " +
              ", ".join(f"{k} {v}" for k, v in env["packages"].items() if v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
