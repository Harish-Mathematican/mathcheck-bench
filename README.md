# mathcheck-bench

[![PyPI](https://img.shields.io/pypi/v/mathcheck-bench)](https://pypi.org/project/mathcheck-bench/)
[![tests](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml/badge.svg)](https://github.com/Harish-Mathematican/mathcheck-bench/actions/workflows/tests.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**A challenge suite for the checkers that grade LLM math answers.** 1,076 labeled answer pairs (301 hand-curated, 775 generated with exactly computed labels) plus 122 context variants,
one command, a per-category scorecard that shows where your checker is wrong.

```bash
pip install "mathcheck-bench[all]"
mathcheck-bench run --checker all
```

| Checker | Strict accuracy | Coverage | Balanced accuracy | False accepts | False rejects |
|---|---:|---:|---:|---:|---:|
| [Math-Verify](https://github.com/huggingface/Math-Verify) 0.9.0, default settings | **74.4%** | 100% | 79.3% | 8 | 69 |
| Math-Verify 0.9.0, configured from context | 75.1% | 100% | 80.5% | 6 | 69 |
| SymPy 1.14 LaTeX parse + simplify | 36.2% | 46% | 84.6% | 0 | 29 |
| String normalizer baseline | 31.9% | 100% | 52.8% | 0 | 205 |

Headline numbers use the **301 hand-curated cases**; the full-suite numbers are [below](#full-suite-curated--generated).
They are measured on a **deliberately hard challenge suite**. They show *where* each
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

Math-Verify scored 74.4% strict accuracy on the 301 hand-curated cases with default settings
(`mathcheck-bench run --checker all --source curated --format markdown`).

<!-- scorecard:start -->
**Strict accuracy by category** (no verdict counts as wrong)

| Category | Cases | string-normalize | sympy-basic | math-verify | math-verify-context |
|---|---:|---:|---:|---:|---:|
| angles | 18 | 22% | 0% | 39% | 39% |
| combinatorics | 20 | 25% | 70% | 85% | 85% |
| complex_numbers | 15 | 27% | 33% | 33% | 33% |
| constants_irrational | 14 | 43% | 29% | 93% | 93% |
| equations_relations | 18 | 22% | 0% | 94% | 94% |
| expressions | 25 | 32% | 72% | 92% | 92% |
| fraction_decimal | 28 | 29% | 75% | 86% | 93% |
| intervals_sets | 23 | 26% | 0% | 52% | 52% |
| large_numbers | 22 | 45% | 73% | 73% | 73% |
| latex_format | 28 | 29% | 64% | 96% | 96% |
| matrices_vectors | 13 | 31% | 23% | 54% | 54% |
| multiple_answers | 17 | 35% | 0% | 100% | 100% |
| text_answers | 14 | 36% | 21% | 71% | 71% |
| units | 26 | 35% | 0% | 42% | 42% |
| whitespace_punct | 20 | 45% | 35% | 90% | 90% |

**Metrics** (rates other than strict accuracy use answered cases only)

| Metric | string-normalize | sympy-basic | math-verify | math-verify-context |
|---|---:|---:|---:|---:|
| Strict accuracy | 31.9% | 36.2% | 74.4% | 75.1% |
| Macro category accuracy | 32.1% | 33.0% | 73.4% | 73.9% |
| Coverage (gave a verdict) | 100.0% | 45.8% | 100.0% | 100.0% |
| Accuracy on answered cases | 31.9% | 79.0% | 74.4% | 75.1% |
| Sensitivity (correct answers accepted) | 5.5% | 69.1% | 68.2% | 68.2% |
| Specificity (wrong answers rejected) | 100.0% | 100.0% | 90.5% | 92.9% |
| False accept rate | 0.0% | 0.0% | 9.5% | 7.1% |
| False reject rate | 94.5% | 30.9% | 31.8% | 31.8% |
| Balanced accuracy | 52.8% | 84.6% | 79.3% | 80.5% |
| MCC | 0.127 | 0.646 | 0.527 | 0.548 |
| False accepts / false rejects | 0 / 205 | 0 / 29 | 8 / 69 | 6 / 69 |
| Crashes / timeouts | 0 / 0 | 163 / 0 | 0 / 0 | 0 / 0 |
| Mean time per case | 0.0 ms | 39.3 ms | 9.6 ms | 5.4 ms |

**Paired comparison** (exact McNemar test on strict correctness)

| A | B | only A correct | only B correct | p-value |
|---|---|---:|---:|---:|
| string-normalize | sympy-basic | 46 | 59 | 0.24 |
| string-normalize | math-verify | 10 | 138 | 6.1e-30 |
| string-normalize | math-verify-context | 8 | 138 | 1e-31 |
| sympy-basic | math-verify | 3 | 118 | 2.2e-31 |
| sympy-basic | math-verify-context | 1 | 118 | 3.6e-34 |
| math-verify | math-verify-context | 0 | 2 | 0.5 |

*mathcheck-bench 0.3.0.dev0, Python 3.13.18, math-verify 0.9.0, sympy 1.14.0, lark 1.3.1, antlr4-python3-runtime 4.13.2, latex2sympy2_extended 1.11.0. Suite sha256 `de164bcef7bd`, 301 cases, 10.0s timeout per case.*
<!-- scorecard:end -->

### Full suite (curated + generated)

775 more cases come from templates in [`scripts/generate_cases.py`](scripts/generate_cases.py):
fraction/decimal/percent conversions, unit conversions, degree/radian pairs, large numbers with
separators and off-by-one or transposed digits, binomials and factorials, interval vs inequality,
complex products, matrices and determinants, factored quadratics, rearranged lines, and roots.
Their labels are **computed exactly** (rational arithmetic, not judgment), and each true pair comes
with a near-miss false pair. They are marked `"source": "generated:<family>"`.

| Measure (Math-Verify 0.9.0, default) | Curated (301) | Generated (775) | All (1,076) |
|---|---:|---:|---:|
| Strict accuracy | 74.4% | 86.2% | 82.9% |
| Balanced accuracy | 79.3% | 85.4% | 83.5% |
| False accepts | 8 | 24 | 32 |
| False rejects | 69 | 83 | 152 |

Generated cases are more regular, so checkers score higher on them; the curated set stays the
headline. Use `--source curated|generated|all` to choose.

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

### Context-aware scoring

Some answers are only right under an assumption: `1/3` vs `0.33` is wrong if an exact value is
wanted and right to two decimal places; `\sqrt{x^2}` vs `x` is right only if `x \ge 0`. Cases can
state their `context` (tolerance, variable domains, unit handling, answer type, coterminal angles),
and `variants` re-label the same pair under a different context. Run them with `--variants`:

<!-- context:start -->
**Context handling** (cases with variants; a context-blind checker cannot pass a family whose labels differ)

| Measure | string-normalize | sympy-basic | math-verify | math-verify-context |
|---|---:|---:|---:|---:|
| Families where every context is judged right | 0.0% | 0.0% | 3.4% | 41.4% |
| Accuracy on variants | 26.7% | 6.7% | 46.7% | 76.7% |
| Variants that change `accept_coterminal` | 0.0% | 0.0% | 0.0% | 0.0% |
| Variants that change `answer_type` | 0.0% | 0.0% | 0.0% | 0.0% |
| Variants that change `domain` | 66.7% | 33.3% | 33.3% | 33.3% |
| Variants that change `tolerance` | 7.7% | 7.7% | 23.1% | 92.3% |
| Variants that change `units` | 41.7% | 0.0% | 83.3% | 83.3% |
<!-- context:end -->

A checker that ignores context gives the same verdict for a case and its variant, so it can never
pass a family whose labels differ. Math-Verify's high score on `units` variants reflects its design:
it strips units, which is exactly right when units are meant to be ignored. A checker opts in to
context by accepting a third argument: `check(reference, answer, context=None)`. See
[`context.py`](src/mathcheck_bench/context.py) for every field.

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

Cases may also carry `context` (the assumptions the label depends on) and `variants`
(the same pair re-labeled under another context):

```json
{"id": "frac-004", "reference": "\\frac{1}{3}", "answer": "0.33", "equivalent": false, ...,
 "variants": [{"context": {"tolerance": {"decimal_places": 2}}, "equivalent": true}]}
```

Optional `tags` (`approximation`, `domain`, `unit-dropped`) mark cases whose label rests on a
default assumption.

## Contributing

Found a pair your checker gets wrong? Add one line. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache-2.0
