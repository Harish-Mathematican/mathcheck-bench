"""Load the labeled test cases that ship with the package."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import List, Optional, Union

REQUIRED_FIELDS = ("id", "category", "reference", "answer", "equivalent", "note")


@dataclass(frozen=True)
class Case:
    """One labeled pair: is `answer` mathematically equivalent to `reference`?"""

    id: str
    category: str
    reference: str
    answer: str
    equivalent: bool
    note: str


def load_cases(path: Optional[Union[str, Path]] = None) -> List[Case]:
    """Read cases from a JSONL file (one JSON object per line).

    With no path, reads the suite bundled with the package.
    """
    if path is None:
        text = resources.files("mathcheck_bench").joinpath("data/cases.jsonl").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")

    cases = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        missing = [f for f in REQUIRED_FIELDS if f not in row]
        if missing:
            raise ValueError(f"line {lineno}: missing fields {missing}")
        if not isinstance(row["equivalent"], bool):
            raise ValueError(f"line {lineno}: 'equivalent' must be true or false")
        cases.append(Case(**{f: row[f] for f in REQUIRED_FIELDS}))
    return cases
