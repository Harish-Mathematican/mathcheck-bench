"""Generate template cases whose labels are computed exactly, not judged.

Run from the repo root:  python scripts/generate_cases.py
It appends to src/mathcheck_bench/data/cases.jsonl, skipping pairs already present, and marks
every new case with "source": "generated:<family>". Fixed seed, so reruns are reproducible.
"""

from __future__ import annotations

import json
import math
import random
import sys
from fractions import Fraction
from pathlib import Path

SEED = 20261206
DATA = Path("src/mathcheck_bench/data/cases.jsonl")
PREFIX = {
    "fraction_decimal": "frac", "latex_format": "fmt", "whitespace_punct": "ws", "units": "unit",
    "angles": "ang", "intervals_sets": "int", "combinatorics": "comb", "large_numbers": "big",
    "multiple_answers": "multi", "expressions": "expr", "equations_relations": "eq",
    "complex_numbers": "cplx", "matrices_vectors": "mat", "text_answers": "text",
    "constants_irrational": "const",
}

rng = random.Random(SEED)
OUT: list[dict] = []


def add(family, category, ref, ans, eq, note, **extra):
    OUT.append({"category": category, "reference": ref, "answer": ans, "equivalent": eq,
                "note": note, "source": f"generated:{family}", **extra})


def frac_tex(f: Fraction, style: str = "frac") -> str:
    sign = "-" if f < 0 else ""
    p, q = abs(f.numerator), f.denominator
    if q == 1:
        return f"{sign}{p}"
    return {"frac": f"{sign}\\frac{{{p}}}{{{q}}}", "dfrac": f"{sign}\\dfrac{{{p}}}{{{q}}}",
            "slash": f"{sign}{p}/{q}"}[style]


def dec(f: Fraction, places: int | None = None) -> str:
    """Exact decimal string for a terminating fraction (or rounded when places is given)."""
    if places is not None:
        return f"{float(f):.{places}f}"
    k = next(k for k in range(13) if (10**k) % f.denominator == 0)  # digits needed
    return f"{float(f):.{k}f}" if k else str(int(f))


def is_terminating(f: Fraction) -> bool:
    q = f.denominator
    for p in (2, 5):
        while q % p == 0:
            q //= p
    return q == 1


# ---------------------------------------------------------------- fractions and decimals
def fractions_family():
    seen = set()
    while len(seen) < 45:
        q = rng.choice([2, 4, 5, 8, 10, 16, 20, 25, 40, 50, 80, 125])
        p = rng.randint(1, 3 * q)
        f = Fraction(p, q)
        if f.denominator == 1 or f in seen:
            continue
        seen.add(f)
        ref = frac_tex(f, rng.choice(["frac", "frac", "dfrac"]))
        add("fraction-decimal", "fraction_decimal", ref, dec(f), True, "fraction vs its exact decimal")
        # near miss: last digit changed
        d = dec(f)
        last = int(d[-1])
        wrong = d[:-1] + str((last + rng.choice([1, 9])) % 10)
        if Fraction(wrong) != f:
            add("fraction-decimal", "fraction_decimal", ref, wrong, False, "last decimal digit wrong")
    # unreduced fractions and percents
    for _ in range(20):
        q = rng.choice([4, 5, 8, 20, 25])
        p = rng.randint(1, q - 1)
        f = Fraction(p, q)
        k = rng.randint(2, 6)
        add("fraction-percent", "fraction_decimal", frac_tex(f),
            f"{float(f * 100):g}\\%", True, "fraction vs percent")
        add("fraction-unreduced", "fraction_decimal", frac_tex(f),
            f"\\frac{{{f.numerator * k}}}{{{f.denominator * k}}}", True, "unreduced equivalent fraction")
        add("fraction-percent", "fraction_decimal", frac_tex(f),
            f"{float(f * 10):g}\\%", False, "percent off by a factor of ten")
    # repeating decimals: exact with overline vs truncated
    for q in [3, 6, 9, 11, 12, 15]:
        p = rng.randint(1, q - 1)
        f = Fraction(p, q)
        if f.denominator == 1 or is_terminating(f):
            continue
        trunc = f"{float(f):.4f}"
        add("repeating-decimal", "fraction_decimal", frac_tex(f), trunc, False,
            "rounded repeating decimal is not exact",
            variants=[{"context": {"tolerance": {"decimal_places": 4}}, "equivalent": True,
                       "note": "correct to 4 decimal places"}])


# ---------------------------------------------------------------- units
LENGTH = {"km": 1000, "m": 1, "cm": Fraction(1, 100), "mm": Fraction(1, 1000)}
MASS = {"kg": 1000, "g": 1, "mg": Fraction(1, 1000)}
TIME = {"hours": 3600, "minutes": 60, "seconds": 1}
VOLUME = {"L": 1000, "mL": 1}


def num(f: Fraction) -> str:
    f = Fraction(f)
    if f.denominator == 1:
        return str(f.numerator)
    return dec(f) if is_terminating(f) else None


def units_family():
    made = 0
    tables = [LENGTH, MASS, TIME, VOLUME]
    while made < 70:
        table = rng.choice(tables)
        a, b = rng.sample(list(table), 2)
        value = Fraction(rng.choice([1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 45, 50, 90]))
        conv = value * Fraction(table[a]) / Fraction(table[b])
        vs, cs = num(value), num(conv)
        if cs is None or len(cs) > 10:
            continue
        ref = f"{vs} \\text{{ {a}}}"
        add("unit-conversion", "units", ref, f"{cs} \\text{{ {b}}}", True, f"{a} converted to {b}",
            variants=[{"context": {"units": "ignore"}, "equivalent": vs == cs,
                       "note": "units ignored: compare the bare numbers"}])
        wrong = num(conv * 10)
        if wrong:
            add("unit-conversion", "units", ref, f"{wrong} \\text{{ {b}}}", False,
                "conversion off by a factor of ten")
        add("unit-same-number", "units", ref, f"{vs} \\text{{ {b}}}", False,
            "same number, different unit",
            variants=[{"context": {"units": "ignore"}, "equivalent": True,
                       "note": "units ignored: the numbers match"}])
        made += 3


# ---------------------------------------------------------------- angles
def angles_family():
    done = set()
    while len(done) < 20:
        k = Fraction(rng.randint(1, 23), 12)  # multiples of pi/12 up to 23pi/12
        if k in done:
            continue
        done.add(k)
        deg = k * 180
        p, q = k.numerator, k.denominator
        rad = ("\\pi" if p == 1 else f"{p}\\pi") if q == 1 else (
            f"\\frac{{\\pi}}{{{q}}}" if p == 1 else f"\\frac{{{p}\\pi}}{{{q}}}")
        add("degree-radian", "angles", rad, f"{num(deg)}^\\circ", True, "radians vs degrees")
        add("degree-radian", "angles", rad, f"{num(deg + 15)}^\\circ", False, "off by 15 degrees")
        approx = f"{float(k) * math.pi:.3f}"
        add("radian-decimal", "angles", rad, approx, False, "decimal approximation of radians",
            variants=[{"context": {"tolerance": {"decimal_places": 3}}, "equivalent": True,
                       "note": "correct to 3 decimal places"}])


# ---------------------------------------------------------------- large numbers
def commas(n: int) -> str:
    return f"{n:,}"


def large_family():
    for _ in range(25):
        n = rng.randint(10**5, 10**12)
        add("big-separators", "large_numbers", str(n), commas(n), True, "thousands separators")
        off = n + rng.choice([-1, 1])
        add("big-off-by-one", "large_numbers", str(n), commas(off), False, "off by one at large magnitude")
        s = str(n)
        i = rng.randrange(len(s) - 1)
        if s[i] != s[i + 1]:
            t = s[:i] + s[i + 1] + s[i] + s[i + 2:]
            add("big-transposed", "large_numbers", str(n), t, False, "two adjacent digits swapped")
    for _ in range(15):
        mant = rng.randint(11, 99)
        e = rng.randint(6, 20)
        value = mant * 10 ** (e - 1)
        sci = f"{mant / 10:g} \\times 10^{{{e}}}"
        add("big-scientific", "large_numbers", sci, str(value), True, "scientific notation expanded")
        add("big-scientific", "large_numbers", sci, f"{mant / 10:g} \\times 10^{{{e - 1}}}", False,
            "exponent off by one")
    for _ in range(10):
        b, e = rng.choice([2, 3, 5, 7]), rng.randint(15, 40)
        add("big-power", "large_numbers", f"{b}^{{{e}}}", str(b**e), True, "exact power")
        add("big-power", "large_numbers", f"{b}^{{{e}}}", str(b**e - 1), False, "power minus one")


# ---------------------------------------------------------------- combinatorics
def comb_family():
    pairs = set()
    while len(pairs) < 20:
        n = rng.randint(5, 20)
        k = rng.randint(2, n - 2)
        if (n, k) in pairs:
            continue
        pairs.add((n, k))
        c = math.comb(n, k)
        add("binomial", "combinatorics", f"\\binom{{{n}}}{{{k}}}", str(c), True, "binomial coefficient value")
        near = math.comb(n, k - 1)
        add("binomial", "combinatorics", f"\\binom{{{n}}}{{{k}}}", str(near if near != c else c + 1),
            False, "value for a neighbouring k")
    for n in rng.sample(range(5, 16), 8):
        add("factorial", "combinatorics", f"{n}!", str(math.factorial(n)), True, "factorial value")
        add("factorial", "combinatorics", f"{n}!", str(math.factorial(n - 1)), False, "(n-1)! instead of n!")
    for _ in range(6):
        n = rng.randint(6, 12)
        k = rng.randint(2, 4)
        add("permutation", "combinatorics", f"\\frac{{{n}!}}{{{n - k}!}}", str(math.perm(n, k)), True,
            "permutation count")


# ---------------------------------------------------------------- intervals
def interval_tex(a, b, lo_closed, hi_closed):
    return f"{'[' if lo_closed else '('}{a}, {b}{']' if hi_closed else ')'}"


def ineq_tex(a, b, lo_closed, hi_closed):
    le, lt = "\\le", "<"
    return f"{a} {le if lo_closed else lt} x {le if hi_closed else lt} {b}"


def intervals_family():
    for _ in range(25):
        a = rng.randint(-9, 5)
        b = a + rng.randint(1, 9)
        lc, hc = rng.random() < 0.5, rng.random() < 0.5
        ref = interval_tex(a, b, lc, hc)
        add("interval-inequality", "intervals_sets", ref, ineq_tex(a, b, lc, hc), True,
            "interval vs inequality")
        add("interval-inequality", "intervals_sets", ref, ineq_tex(a, b, not lc, hc), False,
            "left endpoint strictness flipped")
        add("interval-brackets", "intervals_sets", ref, interval_tex(a, b, lc, not hc), False,
            "right bracket flipped")


# ---------------------------------------------------------------- complex numbers
def cx(z: complex) -> str:
    a, b = int(z.real), int(z.imag)
    if b == 0:
        return str(a)
    bi = "i" if b == 1 else "-i" if b == -1 else f"{b}i"
    if a == 0:
        return bi
    return f"{a}{'+' if b > 0 else ''}{bi}"


def complex_family():
    for _ in range(15):
        z = complex(rng.randint(-5, 5), rng.choice([-4, -3, -2, -1, 1, 2, 3, 4]))
        w = complex(rng.randint(-5, 5), rng.choice([-4, -3, -2, -1, 1, 2, 3, 4]))
        ref = f"({cx(z)})({cx(w)})"
        add("complex-product", "complex_numbers", ref, cx(z * w), True, "product expanded")
        conj = (z * w).conjugate()
        if conj != z * w:
            add("complex-product", "complex_numbers", ref, cx(conj), False, "conjugate of the product")


# ---------------------------------------------------------------- matrices
def pm(m, env="pmatrix"):
    rows = " \\\\ ".join(" & ".join(str(x) for x in r) for r in m)
    return f"\\begin{{{env}}} {rows} \\end{{{env}}}"


def matrices_family():
    for _ in range(12):
        m = [[rng.randint(-5, 9) for _ in range(2)] for _ in range(2)]
        t = [[m[0][0], m[1][0]], [m[0][1], m[1][1]]]
        add("matrix-env", "matrices_vectors", pm(m), pm(m, "bmatrix"), True, "pmatrix vs bmatrix")
        if t != m:
            add("matrix-transpose", "matrices_vectors", pm(m), pm(t), False, "transpose")
        det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
        add("determinant", "matrices_vectors", pm(m, "vmatrix"), str(det), True, "2x2 determinant")
        if m[0][1] * m[1][0] != 0:
            add("determinant", "matrices_vectors", pm(m, "vmatrix"),
                str(m[0][0] * m[1][1] + m[0][1] * m[1][0]), False, "determinant with the wrong sign")


# ---------------------------------------------------------------- expressions
def lin(a: int, var="x") -> str:
    return f"({var}{'+' if a > 0 else '-'}{abs(a)})"


def poly2(b: int, c: int) -> str:
    s = "x^2"
    if b:
        s += f"{'+' if b > 0 else '-'}{'' if abs(b) == 1 else abs(b)}x"
    if c:
        s += f"{'+' if c > 0 else '-'}{abs(c)}"
    return s


def expressions_family():
    seen = set()
    while len(seen) < 30:
        a, b = rng.choice([i for i in range(-9, 10) if i]), rng.choice([i for i in range(-9, 10) if i])
        if (a, b) in seen or (b, a) in seen:
            continue
        seen.add((a, b))
        ref = poly2(a + b, a * b)
        add("factoring", "expressions", ref, f"{lin(a)}{lin(b)}", True, "quadratic factored")
        if a + b != 0:
            add("factoring", "expressions", ref, f"{lin(-a)}{lin(-b)}", False,
                "factors with signs flipped")


# ---------------------------------------------------------------- equations
def equations_family():
    for _ in range(20):
        m = rng.choice([i for i in range(-6, 7) if i not in (0,)])
        c = rng.randint(-9, 9)
        mx = "x" if m == 1 else "-x" if m == -1 else f"{m}x"
        ax = "x" if abs(m) == 1 else f"{abs(m)}x"
        ref = f"y = {mx} {'+' if c >= 0 else '-'} {abs(c)}"
        # y = m x + c  <=>  y - m x = c
        alt = f"y {'-' if m > 0 else '+'} {ax} = {c}"
        add("line-rearranged", "equations_relations", ref, alt, True, "line rearranged")
        wrong = f"y {'+' if m > 0 else '-'} {ax} = {c}"
        add("line-rearranged", "equations_relations", ref, wrong, False, "sign of the x term flipped")


# ---------------------------------------------------------------- multiple answers
def roots_family():
    seen = set()
    while len(seen) < 15:
        a, b = sorted(rng.sample([i for i in range(-9, 10)], 2))
        if (a, b) in seen:
            continue
        seen.add((a, b))
        ref = f"x = {a}, x = {b}"
        add("roots", "multiple_answers", ref, f"{b}, {a}", True, "roots in another order")
        add("roots", "multiple_answers", ref, f"{a}", False, "one root missing")


# ---------------------------------------------------------------- whitespace / punctuation
def punct_family():
    for _ in range(15):
        n = rng.randint(1000, 999999)
        style = rng.choice(["{} .", "{}.", "\\boxed{{{}}}.", " {} ", "{}\\,"])
        add("punctuation", "whitespace_punct", str(n), style.format(commas(n)), True,
            "separators and punctuation around the number")
        m = n + 10 ** rng.randint(0, 2)
        add("punctuation", "whitespace_punct", str(n), style.format(commas(m)), False,
            "formatting fine, digits wrong")


# ---------------------------------------------------------------- constants
def constants_family():
    for k in [Fraction(1, 3), Fraction(2, 3), Fraction(3, 2), Fraction(5, 4), Fraction(1, 6), Fraction(7, 6), 2, 3]:
        k = Fraction(k)
        p, q = k.numerator, k.denominator
        rad = (f"{p}\\pi" if p != 1 else "\\pi") if q == 1 else f"\\frac{{{'' if p == 1 else p}\\pi}}{{{q}}}"
        val = float(k) * math.pi
        coef = str(p) if q == 1 else f"\\frac{{{p}}}{{{q}}}"
        if q != 1:
            add("pi-forms", "constants_irrational", rad, f"{coef}\\pi", True, "coefficient written outside")
        add("pi-forms", "constants_irrational", rad, f"\\pi \\cdot {num(k) or coef}", True,
            "commuted product")
        add("pi-decimal", "constants_irrational", rad, f"{val:.4f}", False, "decimal approximation of a multiple of pi",
            variants=[{"context": {"tolerance": {"decimal_places": 4}}, "equivalent": True,
                       "note": "correct to 4 decimal places"},
                      {"context": {"tolerance": {"decimal_places": 6}}, "equivalent": False,
                       "note": "not correct to 6 decimal places"}])
    for n in [2, 3, 5, 6, 7, 10]:
        add("sqrt-forms", "constants_irrational", f"\\sqrt{{{n}}}", f"{n}^{{1/2}}", True,
            "square root as a fractional power")
        add("sqrt-decimal", "constants_irrational", f"\\sqrt{{{n}}}", f"{math.sqrt(n):.3f}", False,
            "decimal approximation of a square root",
            variants=[{"context": {"tolerance": {"decimal_places": 3}}, "equivalent": True,
                       "note": "correct to 3 decimal places"}])


FAMILIES = [fractions_family, units_family, angles_family, large_family, comb_family,
            intervals_family, complex_family, matrices_family, expressions_family,
            equations_family, roots_family, punct_family, constants_family]


def main() -> int:
    for fam in FAMILIES:
        fam()
    rows = [json.loads(line) for line in DATA.read_text("utf-8").splitlines() if line.strip()]
    seen = {(r["reference"], r["answer"]) for r in rows}
    counts: dict[str, int] = {}
    for r in rows:
        p, n = r["id"].rsplit("-", 1)
        counts[p] = max(counts.get(p, 0), int(n))
    added = 0
    with DATA.open("a", encoding="utf-8") as f:
        for case in OUT:
            key = (case["reference"], case["answer"])
            if key in seen or case["reference"].strip() == case["answer"].strip():
                continue
            seen.add(key)
            p = PREFIX[case["category"]]
            counts[p] = counts.get(p, 0) + 1
            row = {"id": f"{p}-{counts[p]:03d}", **case}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            added += 1
    print(f"added {added} generated cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
