# Context-aware cases (v0.3)

Status: **implemented in v0.3** (`src/mathcheck_bench/context.py`). The design notes below are
kept for reference; where they differ from the code, the code wins. Differences from the draft:
`units` takes `compare` / `ignore` / `require`, and `tolerance` holds exactly one of
`decimal_places`, `relative` or `absolute`.

## Why

Whether two answers are "equivalent" sometimes depends on context that a bare pair cannot carry:

| Reference | Answer | Equivalent? |
|---|---|---|
| `1/3` | `0.333333` | only if the problem allows rounding |
| `\sqrt{x^2}` | `x` | only if `x >= 0` |
| `\ln(ab)` | `\ln a + \ln b` | only if `a, b > 0` |
| `1/2` | `50` | only if the question asks for a percent |
| `-\pi/2` | `3\pi/2` | only if any coterminal angle is accepted |

v0.2 removed four such cases and tagged others. v0.3 makes the context explicit, so a case
states its assumptions and a checker can be scored under each one.

## Proposed optional fields

All new fields are optional. A case without them means "exact equivalence, no extra assumptions",
which is what every v0.2 case already is.

```json
{
  "id": "frac-029",
  "category": "fraction_decimal",
  "reference": "\\frac{1}{3}",
  "answer": "0.333",
  "equivalent": false,
  "note": "rounded decimal",
  "context": {
    "tolerance": {"relative": null, "absolute": null, "decimal_places": null},
    "domain": {"x": "real"},
    "units": "required",
    "answer_type": "percent",
    "accept_coterminal": false
  },
  "variants": [
    {"context": {"tolerance": {"decimal_places": 3}}, "equivalent": true}
  ]
}
```

| Field | Values | Meaning |
|---|---|---|
| `tolerance` | relative, absolute or decimal places | how close a numeric answer must be |
| `domain` | per variable: `real`, `positive`, `integer`, `complex` | assumptions under which the label holds |
| `units` | `required`, `optional`, `ignored` | whether a missing or different unit is acceptable |
| `answer_type` | `number`, `percent`, `set`, `interval`, `tuple`, `expression`, `choice` | what the question asked for |
| `accept_coterminal` | boolean | angles equal modulo 2π are accepted |
| `variants` | list | the same pair re-labeled under a different context |

## How scoring would change

- The default scorecard stays exactly as in v0.2 (base context only), so results stay comparable.
- `mathcheck-bench run --context all` would also score every variant, and report per-context
  accuracy: for example, "accuracy when units are required" vs "when units are ignored".
- Checkers that accept options (tolerance, unit handling) could receive the context through an
  optional third argument: `check(reference, answer, context=None)`.

## Open questions

1. Should `variants` live inline, or in a separate file keyed by case id?
2. Is a three-level `units` field enough, or do we need unit systems (SI vs imperial)?
3. How many annotators should agree before a variant label is accepted?
