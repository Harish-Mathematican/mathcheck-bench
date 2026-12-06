# Contributing

Thanks for helping! The most valuable contribution is a new test case.

## Adding a case

1. Add one line to `src/mathcheck_bench/data/cases.jsonl`.
2. Use the next free id in its category (for example `unit-004`).
3. Fill every field:
   - `reference`: the gold answer, bare LaTeX, no `$`.
   - `answer`: what a model might output.
   - `equivalent`: `true` only if a careful human grader would give full credit.
   - `note`: one short phrase on why the case is tricky.
4. Run `pytest` and `mathcheck-bench run --checker all --failures`.
5. Open a pull request. Mention which checkers get your case wrong.

## Labeling rules

- Judge as a fair human grader would, given only the reference answer.
- Exact values only: a rounded decimal is not equal to an irrational or repeating value
  unless the problem says to round.
- A unit on the answer is fine when the reference has none; a different unit with the same
  number is not.
- Order does not matter for sets and lists of solutions; it does for tuples and coordinates.
- If you are unsure, say so in the pull request so we can discuss.

Good cases come in pairs: a "should be equivalent" case and a nearby "should NOT be
equivalent" case, so a checker cannot score well by saying yes to everything.

## Development

```bash
pip install -e ".[dev]"
pytest
```
