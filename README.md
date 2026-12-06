# mathcheck-bench

[![PyPI](https://img.shields.io/pypi/v/mathcheck-bench)](https://pypi.org/project/mathcheck-bench/)
[![tests](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**A challenge suite for the checkers that grade LLM math answers.** 298 hand-labeled answer pairs,
one command, a per-category scorecard that shows where your checker is wrong.

```bash
pip install "mathcheck-bench[all]"
mathcheck-bench run --checker all
```

| Checker (default settings) | Strict accuracy | Coverage | Balanced accuracy | False accepts | False rejects |
|---|---:|---:|---:|---:|---:|
| [Math-Verify](https://github.com/huggingface/Math-Verify) 0.9.0 | **74.5%** | 100% | 79.4% | 8 | 68 |
| SymPy 1.14 LaTeX parse + simplify | 36.2% | 46% | 84.6% | 0 | 29 |
| String normalizer baseline | 31.5% | 100% | 52.8% | 0 | 204 |

These numbers are measured on a **deliberately hard challenge suite**. They show *where* each
checker breaks; they are not an estimate of its error rate on ordinary benchmark answers.
Full results, metric definitions and the exact environment are [below](#current-scorecard).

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
category                 correct  no verdict
angles                    6/17             0
units                    11/26             0
...
overall (strict)          74.5%            0
false accepts: 8   false rejects: 68   crashes: 0   timeouts: 0
coverage 100.0% | sensitivity 68.5% | specificity 90.2% | balanced acc 79.4% | MCC 0.525 | 7.8 ms/case
```

Add `--failures` to list every case a checker got wrong.

## Current scorecard

Math-Verify scored 74.5% strict accuracy on this 298-case challenge suite with default settings.

**Strict accuracy by category** (no verdict counts as wrong)

| Category | Cases | string-normalize | sympy-basic | math-verify |
|---|---:|---:|---:|---:|
| angles | 17 | 18% | 0% | 35% |
| combinatorics | 20 | 25% | 70% | 85% |
| complex_numbers | 15 | 27% | 33% | 33% |
| constants_irrational | 14 | 43% | 29% | 93% |
| equations_relations | 18 | 22% | 0% | 94% |
| expressions | 24 | 33% | 75% | 96% |
| fraction_decimal | 27 | 26% | 74% | 85% |
| intervals_sets | 23 | 26% | 0% | 52% |
| large_numbers | 22 | 45% | 73% | 73% |
| latex_format | 28 | 29% | 64% | 96% |
| matrices_vectors | 13 | 31% | 23% | 54% |
| multiple_answers | 17 | 35% | 0% | 100% |
| text_answers | 14 | 36% | 21% | 71% |
| units | 26 | 35% | 0% | 42% |
| whitespace_punct | 20 | 45% | 35% | 90% |

**Metrics** (rates other than strict accuracy use answered cases only)

| Metric | string-normalize | sympy-basic | math-verify |
|---|---:|---:|---:|
| Strict accuracy | 31.5% | 36.2% | 74.5% |
| Macro category accuracy | 31.7% | 33.2% | 73.4% |
| Coverage (gave a verdict) | 100.0% | 46.0% | 100.0% |
| Accuracy on answered cases | 31.5% | 78.8% | 74.5% |
| Sensitivity (correct answers accepted) | 5.6% | 69.1% | 68.5% |
| Specificity (wrong answers rejected) | 100.0% | 100.0% | 90.2% |
| False accept rate | 0.0% | 0.0% | 9.8% |
| False reject rate | 94.4% | 30.9% | 31.5% |
| Balanced accuracy | 52.8% | 84.6% | 79.4% |
| MCC | 0.126 | 0.643 | 0.525 |
| False accepts / false rejects | 0 / 204 | 0 / 29 | 8 / 68 |
| Crashes / timeouts | 0 / 0 | 161 / 0 | 0 / 0 |
| Mean time per case | 0.0 ms | 34.5 ms | 7.8 ms |

**Paired comparison** (exact McNemar test on strict correctness)

| A | B | only A correct | only B correct | p-value |
|---|---|---:|---:|---:|
| string-normalize | sympy-basic | 45 | 59 | 0.2 |
| string-normalize | math-verify | 10 | 138 | 6.1e-30 |
| sympy-basic | math-verify | 3 | 117 | 4.3e-31 |

*mathcheck-bench 0.2.0.dev0, Python 3.13.18, math-verify 0.9.0, sympy 1.14.0, lark 1.3.1, antlr4-python3-runtime 4.13.2, latex2sympy2_extended 1.11.0. Suite sha256 `8aef853c04a5`, 298 cases, 10.0s timeout per case.*

### Reading the metrics

"Positive" means the pair is labeled *equivalent*.

- **Strict accuracy**: correct verdicts / all cases. A crash or timeout counts as wrong.
- **Coverage**: share of cases where the checker returned a verdict at all.
- **Sensitivity**: share of correct answers the checker accepts. Low sensitivity deflates benchmark scores.
- **Specificity**: share of wrong answers the checker rejects. Low specificity is dangerous for RL
  rewards, because a model learns to exploit what is wrongly accepted.
- **Balanced accuracy, MCC**: single-number summaries that are not fooled by the 72/28 label split.
- **Paired comparison**: an exact McNemar test on the cases where two checkers disagree.

Rates other than strict accuracy are computed on answered cases only, so **parser coverage and
comparison quality can be read separately**. The SymPy baseline shows why this matters: it is
precise on what it can parse (MCC 0.64) but gives no verdict on 54% of cases.

### What the scorecard shows

- **Math-Verify strips units by design** (see [its issue #36](https://github.com/huggingface/Math-Verify/issues/36)),
  on the assumption that both answers use correct units. That is reasonable for benchmark scoring,
  but it accepts `5 m` = `5 cm`, `1 kg` = `1 g` and `0°C` = `0°F`, which matters when it is used as
  an RL reward. With default numeric tolerance it also accepts truncated decimals (`1/7` = `0.142857`).
- **Common false rejects**: unit conversions (`3 hours` vs `180 minutes`), radians vs degrees,
  interval vs inequality, e-notation (`1e6`) and repeating decimals (`0.\overline{3}`).

### Reproducing these numbers

```bash
pip install mathcheck-bench -r https://raw.githubusercontent.com/Harish-Mathematican/mathcheck-bench/main/bench-requirements.txt
mathcheck-bench run --checker all --format markdown   # this table
mathcheck-bench run --checker all --format json > results.json   # every verdict, timing and the environment
```

Checkers are deterministic, so no random seed is involved. Every report includes the package
versions and the suite's sha256, so you can tell whether two results were produced on the same data.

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

Some cases carry optional `tags` that name the assumption their label depends on:
`approximation` (rounded values count as wrong), `domain` (variables assumed real), and
`unit-dropped` (a missing unit is accepted). v0.3 will turn these into explicit context fields;
see the [draft schema](docs/schema-v0.3.md).

## Contributing

Found a pair your checker gets wrong? Add one line. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache-2.0
