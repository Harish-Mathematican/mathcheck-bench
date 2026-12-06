# mathcheck-bench

[![PyPI](https://img.shields.io/pypi/v/mathcheck-bench)](https://pypi.org/project/mathcheck-bench/)
[![tests](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**A test suite for the checkers that grade LLM math answers.** 302 hand-labeled answer pairs,
one command, a per-category scorecard that shows where your checker is wrong.

```bash
pip install "mathcheck-bench[all]"
mathcheck-bench run --checker all
```

| Checker (default settings) | Accuracy | False accepts | False rejects | Crashed |
|---|---:|---:|---:|---:|
| [Math-Verify](https://github.com/huggingface/Math-Verify) 0.9 | **74.2%** | 8 | 70 | 0 |
| SymPy LaTeX parse + simplify | 36.1% | 0 | 29 | 164 |
| String normalizer baseline | 31.8% | 0 | 206 | 0 |

Full per-category results are [below](#current-scorecard-302-cases-15-categories).

## Why this exists

When we evaluate or train LLMs on math, a *checker* decides whether the model's answer
matches the reference (`1/2` vs `0.5`, `\binom{5}{2}` vs `10`, `(0,1]` vs `0 < x \le 1`).
Benchmark scores are only as good as that checker, and RL training learns whatever it rewards.
Studies show checkers wrongly reject about 14% of correct answers
([Huang et al.](https://arxiv.org/abs/2505.22203)) and disagree with each other by up to
41 points on identical inputs ([verifier audit](https://arxiv.org/abs/2609.01354)).

## Quick start

`mathcheck-bench run --checker math-verify` prints a scorecard like this:

```
== math-verify ==
category                 correct  errors
angles                   7/18          0
units                   11/26          0
...
overall                  74.2%       0
false accepts: 8   false rejects: 70
```

Add `--failures` to list every case a checker got wrong.

## Current scorecard (302 cases, 15 categories)

| Category | Cases | string-normalize | sympy-basic | math-verify |
|---|---:|---:|---:|---:|
| angles | 18 | 22% | 0% | 39% |
| combinatorics | 20 | 25% | 70% | 85% |
| complex_numbers | 15 | 27% | 33% | 33% |
| constants_irrational | 14 | 43% | 29% | 93% |
| equations_relations | 18 | 22% | 0% | 94% |
| expressions | 25 | 32% | 72% | 92% |
| fraction_decimal | 28 | 29% | 75% | 86% |
| intervals_sets | 23 | 26% | 0% | 52% |
| large_numbers | 22 | 45% | 73% | 73% |
| latex_format | 28 | 29% | 64% | 96% |
| matrices_vectors | 13 | 31% | 23% | 54% |
| multiple_answers | 17 | 35% | 0% | 100% |
| text_answers | 15 | 33% | 20% | 67% |
| units | 26 | 35% | 0% | 42% |
| whitespace_punct | 20 | 45% | 35% | 90% |
| **overall** | **302** | **31.8%** | **36.1%** | **74.2%** |
| false accepts | | 0 | 0 | 8 |
| false rejects | | 206 | 29 | 70 |
| crashed | | 0 | 164 | 0 |

*Checkers run with default settings: Math-Verify 0.9, SymPy 1.14 (Lark LaTeX parser), and a
whitespace/`\boxed` string normalizer. Regenerate with `mathcheck-bench run --checker all --format markdown`.*

**What the scorecard shows**

- **False accepts** (a wrong answer marked correct) are the dangerous error when a checker is used
  as an RL reward, because the model learns to exploit them. With default settings, Math-Verify
  ignores units (`5 m` = `5 cm`, `1 kg` = `1 g`, `0°C` = `0°F`) and accepts truncated decimals
  (`1/7` = `0.142857`).
- **False rejects** (a correct answer marked wrong) deflate benchmark scores. Common ones: unit
  conversions (`3 hours` vs `180 minutes`), radians vs degrees, interval vs inequality, e-notation
  (`1e6`), and repeating decimals (`0.\overline{3}`).
- **Crashes** are reported separately and never counted as a correct "not equivalent" verdict.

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
