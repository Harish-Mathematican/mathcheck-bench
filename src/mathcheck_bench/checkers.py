"""Adapters that give every checker the same shape: (reference, answer) -> bool.

To test your own checker, write one function with that signature and pass it
to `mathcheck_bench.run`, or name it on the command line as `module:function`.
"""

from __future__ import annotations

import importlib
import re
from typing import Callable, Dict

Checker = Callable[[str, str], bool]


def string_normalize(reference: str, answer: str) -> bool:
    """A deliberately simple baseline: strip spaces, $, \\boxed, trailing dots."""

    def norm(s: str) -> str:
        s = s.strip().strip("$")
        m = re.fullmatch(r"\\boxed\{(.*)\}", s)
        if m:
            s = m.group(1)
        s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
        s = re.sub(r"\s+", "", s)
        return s.rstrip(".")

    return norm(reference) == norm(answer)


def sympy_basic(reference: str, answer: str) -> bool:
    """Parse both sides with SymPy's LaTeX parser and check the difference simplifies to 0.

    Uses SymPy's Lark backend, which avoids the antlr4 version clash with Math-Verify.
    """
    import sympy
    from sympy.parsing.latex import parse_latex

    a = parse_latex(reference, backend="lark")
    b = parse_latex(answer, backend="lark")
    return sympy.simplify(a - b) == 0


def math_verify(reference: str, answer: str) -> bool:
    """Hugging Face Math-Verify. Bare answers are wrapped in $...$ so it can extract them."""
    from math_verify import parse, verify

    gold = parse(f"${reference}$")
    pred = parse(f"${answer}$")
    return bool(verify(gold, pred))


BUILTIN: Dict[str, Checker] = {
    "string-normalize": string_normalize,
    "sympy-basic": sympy_basic,
    "math-verify": math_verify,
}


def get_checker(name: str) -> Checker:
    """Look up a built-in checker by name, or import one given as 'module:function'."""
    if name in BUILTIN:
        return BUILTIN[name]
    if ":" in name:
        module, func = name.split(":", 1)
        return getattr(importlib.import_module(module), func)
    raise KeyError(f"unknown checker {name!r}; built-ins: {', '.join(BUILTIN)}")
