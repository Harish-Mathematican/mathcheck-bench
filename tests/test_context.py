import json

import pytest

from mathcheck_bench import load_cases, run
from mathcheck_bench.context import DEFAULT_CONTEXT, resolve, validate_context
from mathcheck_bench.runner import accepts_context

ROW = {
    "id": "t-001", "category": "t", "reference": "\\frac{1}{3}", "answer": "0.33",
    "equivalent": False, "note": "rounded",
    "variants": [{"context": {"tolerance": {"decimal_places": 2}}, "equivalent": True}],
}


def write(tmp_path, *rows):
    f = tmp_path / "cases.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows))
    return f


def test_defaults_fill_missing_fields():
    ctx = resolve({"units": "ignore"})
    assert ctx["units"] == "ignore" and ctx["tolerance"] is None
    assert set(ctx) == set(DEFAULT_CONTEXT)


@pytest.mark.parametrize("bad", [
    {"colour": "red"},
    {"tolerance": {"decimal_places": 2, "relative": 0.1}},
    {"domain": {"x": "imaginary"}},
    {"units": "sometimes"},
    {"answer_type": "essay"},
    {"accept_coterminal": "yes"},
])
def test_invalid_context_is_rejected(bad):
    with pytest.raises(ValueError):
        validate_context(bad)


def test_variants_load_only_when_asked(tmp_path):
    f = write(tmp_path, ROW)
    assert [c.id for c in load_cases(f)] == ["t-001"]
    cases = load_cases(f, variants=True)
    assert [c.id for c in cases] == ["t-001", "t-001~1"]
    assert cases[1].variant_of == "t-001" and cases[1].family == "t-001"
    assert cases[1].context["tolerance"] == {"decimal_places": 2} and cases[1].equivalent


def test_context_is_passed_only_to_checkers_that_accept_it(tmp_path):
    seen = []

    def aware(ref, ans, context=None):
        seen.append(context["tolerance"])
        tol = context["tolerance"]
        return bool(tol) and round(1 / 3, tol["decimal_places"]) == float(ans)

    def blind(ref, ans):
        return False

    assert accepts_context(aware) and not accepts_context(blind)
    cases = load_cases(write(tmp_path, ROW), variants=True)
    card = run(aware, cases=cases)
    assert seen == [None, {"decimal_places": 2}]
    rep = card.context_report()
    assert rep["family_accuracy"] == 1.0 and rep["by_field"] == {"tolerance": 1.0}
    assert run(blind, cases=cases).context_report()["family_accuracy"] == 0.0


def test_bundled_variants_are_valid():
    base = load_cases()
    allc = load_cases(variants=True)
    assert len(allc) > len(base)
    ids = [c.id for c in allc]
    assert len(ids) == len(set(ids))
