# Contributing

Thanks for helping! The most valuable contribution is a new test case.

## Adding a case

1. Add one line to `src/mathcheck_bench/data/cases.jsonl`.
2. Use the next free id in its category (for example `unit-027`). Ids are never reused,
   so removed cases leave gaps.
3. Fill every field:
   - `reference`: the gold answer, bare LaTeX, no `$`.
   - `answer`: what a model might output.
   - `equivalent`: `true` only if a careful human grader would give full credit.
   - `note`: one short phrase on why the case is tricky.
   - `tags` (optional): `approximation`, `domain` or `unit-dropped` when the label depends on that assumption.
4. Run `pytest` and `mathcheck-bench run --checker all --failures`.
5. Open a pull request. Mention which checkers get your case wrong.

## Generated cases

`scripts/generate_cases.py` builds template cases with exactly computed labels (fixed seed).
Don't edit generated lines by hand; change the template and regenerate instead. New template
families are welcome when each true pair comes with a realistic near-miss false pair.

## Adding context and variants

When a label depends on an assumption, say so instead of picking one silently:

```json
{"id": "expr-015", ..., "equivalent": false,
 "variants": [{"context": {"domain": {"x": "nonnegative"}}, "equivalent": true,
               "note": "sqrt(x^2) = x when x >= 0"}]}
```

- `context` on the case itself states non-default assumptions for the base label.
- Each variant changes one or more context fields and gives the label under them.
- Fields and allowed values are listed in `src/mathcheck_bench/context.py`; the loader rejects
  anything else.
- Prefer variants that **flip** the label: those are the ones that tell context-aware checkers
  apart from context-blind ones.

## Labeling rules

- Judge as a fair human grader would, given only the reference answer.
- Exact values only: a rounded decimal is not equal to an irrational or repeating value
  unless the problem says to round.
- A unit on the answer is fine when the reference has none; a different unit with the same
  number is not.
- Order does not matter for sets and lists of solutions; it does for tuples and coordinates.
- Mixed numbers are read the way a person reads them: `2\frac{1}{2}` means 2.5.
- Different angle units are fine when the value is the same (`\frac{\pi}{4}` = `45^\circ`);
  a coterminal angle (`-\frac{\pi}{2}` vs `\frac{3\pi}{2}`) is a different answer.
- Approximations of irrational or repeating values are not equivalent (`3.14` is not `\pi`).
- A percent sign changes the value: `50` is not `\frac{1}{2}`, but `50\%` is.
- If the reference includes a constant of integration, the answer must too (any letter is fine).
- Skip cases a fair grader could reasonably mark either way; a test suite is only useful if its
  labels are uncontroversial.
- If you are unsure, say so in the pull request so we can discuss.

Good cases come in pairs: a "should be equivalent" case and a nearby "should NOT be
equivalent" case, so a checker cannot score well by saying yes to everything.

## Checking label quality (second annotator)

Labels should be uncontroversial. To measure that, label a blind sample yourself:

```bash
mathcheck-bench blind --sample 50 --seed 0 > my_labels.jsonl
# set "equivalent" to true or false on every line, without looking at the suite
mathcheck-bench agreement my_labels.jsonl
```

It prints raw agreement, Cohen's kappa, and every case where you disagree. Disagreements are
worth an issue: either the label is wrong or the case is ambiguous and should be removed.

## Categories and id prefixes

| Category | Prefix | | Category | Prefix |
|---|---|---|---|---|
| fraction_decimal | frac | | expressions | expr |
| latex_format | fmt | | equations_relations | eq |
| whitespace_punct | ws | | complex_numbers | cplx |
| units | unit | | matrices_vectors | mat |
| angles | ang | | text_answers | text |
| intervals_sets | int | | constants_irrational | const |
| combinatorics | comb | | multiple_answers | multi |
| large_numbers | big | | | |

Want a new category? Open an issue first.

## Development

```bash
pip install -e ".[dev]"
pytest
```
