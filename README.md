# mathcheck-bench

**How often does your math answer checker get it wrong?**

When we evaluate or train LLMs on math, a *checker* decides whether the model's answer
matches the reference (`1/2` vs `0.5`, `\binom{5}{2}` vs `10`, `(0,1]` vs `0 < x \le 1`).
Benchmark scores are only as good as that checker, and studies show checkers wrongly reject
about 14% of correct answers ([Huang et al.](https://arxiv.org/abs/2505.22203)) and disagree
with each other by up to 41 points on identical inputs ([verifier audit](https://arxiv.org/abs/2609.01354)).

`mathcheck-bench` is a small, hand-labeled suite of tricky answer pairs plus a one-command
scorecard, so you can see **where** a checker fails before you trust its numbers.

> Status: early development (v0.1 in progress). Contributions of new cases are very welcome.

## Quick start

```bash
pip install "mathcheck-bench[all]"
mathcheck-bench run --checker all
```

```
== math-verify ==
category               correct  errors
angles                  1/2          0
units                   1/3          0
intervals_sets          2/3          0
...
overall                 86.7%       0
```

Add `--failures` to list every case a checker got wrong.

## Current scorecard (30 cases)

| Checker | Overall | Crashed | Notable misses |
|---|---|---|---|
| [Math-Verify](https://github.com/huggingface/Math-Verify) 0.9 | 86.7% | 0 | accepts `5 m` = `5 cm`; rejects `3 hours` = `180 minutes`, `\pi/4` = `45°`, `(0,1]` = `0<x\le1` |
| SymPy LaTeX parse + simplify | 46.7% | 16 | cannot parse units, sets, intervals, lists |
| String normalizer baseline | 26.7% | 0 | anything that is not textually identical |

Crashes are reported separately and never counted as a correct "not equivalent" verdict.

## Test your own checker

A checker is any function `(reference: str, answer: str) -> bool`:

```python
# my_checker.py
def check(reference, answer):
    return reference.strip() == answer.strip()
```

```bash
mathcheck-bench run --checker my_checker:check --failures
```

Or from Python:

```python
from mathcheck_bench import run
card = run(check, name="mine")
print(card.accuracy, card.by_category())
```

## The data

Cases live in [`src/mathcheck_bench/data/cases.jsonl`](src/mathcheck_bench/data/cases.jsonl),
one JSON object per line:

```json
{"id": "unit-003", "category": "units", "reference": "5 \\text{ m}", "answer": "5 \\text{ cm}", "equivalent": false, "note": "same number, different unit"}
```

Answers are bare final answers (no surrounding solution text), written in LaTeX without `$`.
Adapters add whatever wrapping their checker needs.

## Contributing

Found a pair your checker gets wrong? Add one line. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache-2.0
