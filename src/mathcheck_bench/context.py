"""Context: the assumptions under which a label holds.

A bare pair like `1/3` vs `0.333` has no single right answer: it is wrong if the problem wants
an exact value and right if it asks for three decimal places. A case's `context` states those
assumptions explicitly, and `variants` re-label the same pair under a different context.

Every field is optional. Missing fields take the defaults below, which are the rules the suite
has always used (see CONTRIBUTING.md).
"""

from __future__ import annotations

import copy
from typing import Any, Dict, Mapping

DEFAULT_CONTEXT: Dict[str, Any] = {
    # How close a numeric answer must be. None means exact.
    # Otherwise one of {"decimal_places": int}, {"relative": float}, {"absolute": float}.
    "tolerance": None,
    # Assumptions about variables, e.g. {"x": "nonnegative"}. Unlisted variables are real.
    "domain": {},
    # "compare": convert units and compare values; a missing unit is accepted (default).
    # "ignore": strip units and compare the numbers only.
    # "require": like "compare", but the answer must carry a unit.
    "units": "compare",
    # What the question asked for, when that changes the meaning of a bare number.
    "answer_type": None,
    # Accept angles that differ by a multiple of a full turn.
    "accept_coterminal": False,
}

DOMAIN_VALUES = {"real", "positive", "nonnegative", "integer", "complex"}
UNITS_VALUES = {"compare", "ignore", "require"}
ANSWER_TYPES = {"number", "percent", "set", "interval", "tuple", "expression", "choice"}
TOLERANCE_KEYS = {"decimal_places", "relative", "absolute"}


def validate_context(ctx: Mapping[str, Any], where: str = "") -> None:
    """Raise ValueError if `ctx` uses an unknown field or value."""
    unknown = set(ctx) - set(DEFAULT_CONTEXT)
    if unknown:
        raise ValueError(f"{where}unknown context fields {sorted(unknown)}")
    tol = ctx.get("tolerance")
    if tol is not None:
        if not isinstance(tol, dict) or len(tol) != 1 or not set(tol) <= TOLERANCE_KEYS:
            raise ValueError(f"{where}tolerance must be one of {sorted(TOLERANCE_KEYS)}")
    for var, kind in (ctx.get("domain") or {}).items():
        if kind not in DOMAIN_VALUES:
            raise ValueError(f"{where}domain of {var!r} must be one of {sorted(DOMAIN_VALUES)}")
    if "units" in ctx and ctx["units"] not in UNITS_VALUES:
        raise ValueError(f"{where}units must be one of {sorted(UNITS_VALUES)}")
    if ctx.get("answer_type") not in (None, *ANSWER_TYPES):
        raise ValueError(f"{where}answer_type must be one of {sorted(ANSWER_TYPES)}")
    if "accept_coterminal" in ctx and not isinstance(ctx["accept_coterminal"], bool):
        raise ValueError(f"{where}accept_coterminal must be true or false")


def resolve(*layers: Mapping[str, Any]) -> Dict[str, Any]:
    """Defaults, overridden by each layer in turn (case context, then variant context)."""
    out = copy.deepcopy(DEFAULT_CONTEXT)
    for layer in layers:
        for key, value in (layer or {}).items():
            out[key] = copy.deepcopy(value)
    return out


def differs_from_default(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    """Only the fields that are not at their default value."""
    return {k: v for k, v in ctx.items() if v != DEFAULT_CONTEXT[k]}
