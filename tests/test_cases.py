"""Checks on the data itself, so a bad contribution fails CI."""

from collections import Counter

from mathcheck_bench import load_cases


def test_suite_loads_and_is_not_empty():
    assert len(load_cases()) >= 30


def test_ids_are_unique():
    counts = Counter(c.id for c in load_cases())
    assert [i for i, n in counts.items() if n > 1] == []


def test_every_case_has_a_note():
    assert all(c.note.strip() for c in load_cases())


def test_every_category_has_a_negative_or_is_listed():
    # Categories with only "equivalent" cases reward checkers that say yes to everything.
    # This list should shrink as contributors add negative cases.
    allowed_all_positive = {"latex_format", "whitespace_punct", "angles", "combinatorics"}
    cats = {c.category for c in load_cases()}
    for cat in cats - allowed_all_positive:
        assert any(not c.equivalent for c in load_cases() if c.category == cat), cat
