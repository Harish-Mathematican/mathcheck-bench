"""Load the labeled test cases that ship with the package."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from .context import resolve, validate_context

REQUIRED_FIELDS = ("id", "category", "reference", "answer", "equivalent", "note")
KNOWN_TAGS = {
    "approximation",  # answer is a rounded/truncated value; label assumes exact answers are required
    "domain",  # label depends on an assumption about the variables (e.g. real, positive)
    "unit-dropped",  # answer omits or adds a unit relative to the reference
}


@dataclass(frozen=True)
class Case:
    """One labeled pair: is `answer` equivalent to `reference` under `context`?

    `context` is always fully resolved (defaults filled in). For a variant, `variant_of` names
    the base case and `id` is "<base id>~<n>".
    """

    id: str
    category: str
    reference: str
    answer: str
    equivalent: bool
    note: str
    tags: Tuple[str, ...] = ()
    context: Dict[str, Any] = field(default_factory=resolve, compare=False, hash=False)
    variant_of: Optional[str] = None
    source: str = "curated"  # "curated" (hand-written) or "generated:<family>"

    @property
    def family(self) -> str:
        """The base case id shared by a case and all its variants."""
        return self.variant_of or self.id


def _read(path: Optional[Union[str, Path]]) -> str:
    if path is None:
        return resources.files("mathcheck_bench").joinpath("data/cases.jsonl").read_text("utf-8")
    return Path(path).read_text("utf-8")


def load_cases(path: Optional[Union[str, Path]] = None, variants: bool = False) -> List[Case]:
    """Read cases from a JSONL file (one JSON object per line).

    With no path, reads the suite bundled with the package. With `variants=True`, each case's
    context variants are added as extra cases right after it.
    """
    cases = []
    for lineno, line in enumerate(_read(path).splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        where = f"line {lineno}: "
        missing = [f for f in REQUIRED_FIELDS if f not in row]
        if missing:
            raise ValueError(f"{where}missing fields {missing}")
        if not isinstance(row["equivalent"], bool):
            raise ValueError(f"{where}'equivalent' must be true or false")
        tags = tuple(row.get("tags", ()))
        unknown = set(tags) - KNOWN_TAGS
        if unknown:
            raise ValueError(f"{where}unknown tags {sorted(unknown)}")
        base_ctx = row.get("context", {})
        validate_context(base_ctx, where)
        source = row.get("source", "curated")
        if source != "curated" and not source.startswith("generated:"):
            raise ValueError(f"{where}source must be 'curated' or 'generated:<family>'")
        base = Case(**{f: row[f] for f in REQUIRED_FIELDS}, tags=tags, context=resolve(base_ctx),
                    source=source)
        cases.append(base)

        for n, var in enumerate(row.get("variants", ()), start=1):
            vwhere = f"{where}variant {n}: "
            if not isinstance(var.get("equivalent"), bool) or not var.get("context"):
                raise ValueError(f"{vwhere}needs 'context' and a true/false 'equivalent'")
            validate_context(var["context"], vwhere)
            if variants:
                cases.append(Case(
                    id=f"{base.id}~{n}", category=base.category, reference=base.reference,
                    answer=base.answer, equivalent=var["equivalent"],
                    note=var.get("note", base.note), tags=tags,
                    context=resolve(base_ctx, var["context"]), variant_of=base.id, source=source,
                ))
    return cases
