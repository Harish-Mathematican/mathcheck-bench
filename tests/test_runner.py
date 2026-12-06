from mathcheck_bench import Case, run
from mathcheck_bench.checkers import string_normalize
from mathcheck_bench.cli import main

CASES = [
    Case("a", "x", "1", "1", True, ""),
    Case("b", "x", "1", "2", False, ""),
    Case("c", "y", "1", "1.0", True, ""),
]


def test_perfect_checker_scores_100():
    card = run(lambda ref, ans: ref == ans or ans == "1.0", cases=CASES)
    assert card.accuracy == 1.0


def test_always_yes_is_caught_by_negatives():
    card = run(lambda ref, ans: True, cases=CASES)
    assert [r.case.id for r in card.failures] == ["b"]


def test_crash_is_an_error_not_a_verdict():
    def boom(ref, ans):
        raise RuntimeError("parse failed")

    card = run(boom, cases=CASES)
    assert len(card.errors) == 3 and card.failures == [] and card.accuracy == 0.0


def test_string_normalize_basics():
    assert string_normalize("42", " 42. ")
    assert string_normalize("\\frac{1}{2}", "\\boxed{\\dfrac{1}{2}}")
    assert not string_normalize("1/2", "0.5")


def test_cli_runs_builtin(capsys):
    assert main(["run", "--checker", "string-normalize"]) == 0
    assert "overall" in capsys.readouterr().out


def test_false_accepts_and_rejects_are_split():
    card = run(lambda ref, ans: ref == "1", cases=CASES)
    assert [r.case.id for r in card.false_accepts] == ["b"]
    assert card.false_rejects == []
    card = run(lambda ref, ans: False, cases=CASES)
    assert [r.case.id for r in card.false_rejects] == ["a", "c"]


def test_cli_markdown(capsys):
    assert main(["run", "--checker", "string-normalize", "--format", "markdown"]) == 0
    out = capsys.readouterr().out
    assert "| Category |" in out and "Balanced accuracy" in out and "sha256" in out
