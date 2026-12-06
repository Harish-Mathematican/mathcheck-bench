"""Checks on the data itself, so a bad contribution fails CI."""

from collections import Counter

from mathcheck_bench import load_cases


def test_suite_loads_and_is_not_empty():
    assert len(load_cases()) >= 295


def test_ids_are_unique():
    counts = Counter(c.id for c in load_cases())
    assert [i for i, n in counts.items() if n > 1] == []


def test_every_case_has_a_note():
    assert all(c.note.strip() for c in load_cases())


def test_every_category_has_negative_cases():
    # A category with only "equivalent" cases rewards checkers that say yes to everything.
    cases = load_cases()
    for cat in {c.category for c in cases}:
        assert any(not c.equivalent for c in cases if c.category == cat), cat


def test_at_least_a_quarter_of_cases_are_negative():
    cases = load_cases()
    assert sum(not c.equivalent for c in cases) / len(cases) >= 0.25


def test_no_duplicate_pairs():
    pairs = Counter((c.reference, c.answer) for c in load_cases())
    assert [p for p, n in pairs.items() if n > 1] == []


def test_ids_match_category_prefix():
    prefixes = {}
    for c in load_cases():
        prefixes.setdefault(c.category, set()).add(c.id.rsplit("-", 1)[0])
    assert all(len(p) == 1 for p in prefixes.values()), prefixes


def test_sources_are_labeled():
    cases = load_cases()
    gen = [c for c in cases if c.source.startswith("generated:")]
    cur = [c for c in cases if c.source == "curated"]
    assert len(gen) + len(cur) == len(cases)
    assert len(cur) >= 295 and len(gen) > 0


def test_generated_cases_are_balanced_per_category():
    # Positive and near-miss negative templates live in sibling families, so check per category.
    by_cat = {}
    for c in load_cases():
        if c.source.startswith("generated:"):
            by_cat.setdefault(c.category, []).append(c.equivalent)
    for cat, labels in by_cat.items():
        share = sum(labels) / len(labels)
        assert 0.2 <= share <= 0.8, f"{cat}: {share:.0%} positive"
