import json
import time

import pytest

from mathcheck_bench import Case, compute_metrics, mcnemar, run
from mathcheck_bench.cli import cohen_kappa, main

CASES = [
    Case("p1", "x", "1", "1", True, ""),
    Case("p2", "x", "1", "1.0", True, ""),
    Case("n1", "y", "1", "2", False, ""),
    Case("n2", "y", "1", "3", False, ""),
]


def test_confusion_matrix_and_rates():
    # accepts p1, rejects p2 (false reject), accepts n1 (false accept), rejects n2
    verdicts = {("1", "1"): True, ("1", "1.0"): False, ("1", "2"): True, ("1", "3"): False}
    m = run(lambda r, a: verdicts[(r, a)], cases=CASES).metrics
    assert (m.tp, m.fn, m.fp, m.tn) == (1, 1, 1, 1)
    assert m.sensitivity == m.specificity == m.balanced_accuracy == 0.5
    assert m.false_accept_rate == m.false_reject_rate == 0.5
    assert m.mcc == 0.0
    assert m.coverage == 1.0


def test_perfect_checker_has_mcc_one():
    m = run(lambda r, a: r == a or a == "1.0", cases=CASES).metrics
    assert m.mcc == pytest.approx(1.0) and m.strict_accuracy == 1.0


def test_no_verdict_is_kept_out_of_the_confusion_matrix():
    def picky(r, a):
        if a == "3":
            raise ValueError("cannot parse")
        return r == a or a == "1.0"

    m = run(picky, cases=CASES).metrics
    assert m.crashes == 1 and m.answered == 3 and m.coverage == 0.75
    assert m.strict_accuracy == 0.75 and m.answered_accuracy == 1.0


def test_timeout_is_reported_separately():
    def slow(r, a):
        if a == "2":
            time.sleep(2)
        return r == a

    card = run(slow, cases=CASES, timeout=0.2)
    kinds = {r.case.id: r.error_kind for r in card.results}
    assert kinds["n1"] == "timeout" and card.metrics.timeouts == 1


def test_mcnemar_identical_checkers_is_not_significant():
    a = run(lambda r, x: True, cases=CASES).results
    assert mcnemar(a, a)["p_value"] == 1.0


def test_mcnemar_counts_discordant_pairs():
    a = run(lambda r, x: True, cases=CASES).results  # right on p1, p2
    b = run(lambda r, x: False, cases=CASES).results  # right on n1, n2
    t = mcnemar(a, b)
    assert (t["only_a_correct"], t["only_b_correct"]) == (2, 2) and t["p_value"] == 1.0


def test_cohen_kappa():
    assert cohen_kappa([True, False, True, False], [True, False, True, False]) == 1.0
    assert cohen_kappa([True, True, False, False], [True, False, True, False]) == 0.0


def test_json_report_is_reproducible_record(capsys):
    assert main(["run", "--checker", "string-normalize", "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert len(report["environment"]["suite_sha256"]) == 64
    assert len(report["checkers"][0]["results"]) == report["environment"]["cases"]


def test_blind_then_agreement_roundtrip(tmp_path, capsys):
    assert main(["blind", "--sample", "5", "--seed", "1"]) == 0
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == 5 and all(r["equivalent"] is None for r in rows)
    from mathcheck_bench import load_cases
    gold = {c.id: c.equivalent for c in load_cases()}
    for r in rows:
        r["equivalent"] = gold[r["id"]]
    f = tmp_path / "labels.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows))
    assert main(["agreement", str(f)]) == 0
    assert "raw agreement: 100.0%" in capsys.readouterr().out
