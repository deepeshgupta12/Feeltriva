# Model card: archive 15, gradient boosted trees (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `0934aa66d110e70a`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 513 columns (208 items, 302 answer columns, age, F/M); missing cells read as recorded; 49 labels; learned from 343054 training cases only
- **Trained on** 343054 cases, **measured on** 52536 validation cases, in 1325.9 s

| Validation | Value |
|---|---|
| first choice right | 99.70 % |
| right among the first three | 100.00 % |
| macro F1 | 0.9966 |
| balanced accuracy | 0.9964 |
| log loss (labels seen in training) | 0.01014075632819373 |

## Chosen for its source, then calibrated and tested once (M4.5)

Chosen on validation top-1. Calibration partition (52554 cases): temperature 1.1224620483093728. Frozen before the test partition was read: `{"model": "gradient_boosted_trees", "run_id": "0934aa66d110e70a", "temperature": 1.1224620483093728, "abstain_below_top_score": 0.9998949876361926, "coverage_aimed_at": 0.8}`.

| Test | This model | Always the most common label |
|---|---|---|
| first choice right | 99.73 % (99.70 % to 99.76 %) | 7.33 % (7.16 % to 7.48 %) |
| right among the first three / five | 100.00 % / 100.00 % | — |
| macro F1 | 0.9969 | 0.0028 |
| rare labels right | 96.90 % | 0.00 % |
| Brier score / log loss | 0.004582458466102484 / 0.008736504897211363 | — |
| expected calibration error | 0.0004784303890329227 | — |

Test cases: 100939; 95 % intervals by resampling whole groups (98521 groups).

Abstaining below the frozen top score: answers 79.75 % of the test cases, right for 100.00 % of those.
Missingness (5000 test cases): right 99.64 % with nothing hidden, 93.92 % with 25 % of the known cells hidden, 80.38 % with 50 % of the known cells hidden.

| Slice | Test cases | First choice right |
|---|---|---|
| sex or gender F | 52113 | 99.70 % |
| sex or gender M | 48826 | 99.76 % |
| age under 18 | 18436 | 99.71 % |
| age 18 to 39 | 31994 | 99.72 % |
| age 40 to 64 | 33570 | 99.74 % |
| age 65 and over | 16939 | 99.74 % |

Not measurable here: leave one source out: no two independent sources share their items: only archives 12 and 16 do, and they are not independent (E134); urgency: the data hold no urgency labels; external population: the owner's case set is not supplied (E35)
Archive 15's published test cases whose profile is in training (33590): right 99.74 %, reported apart; contaminated, not a test result.

Failure sample: 50 of the 273 wrongly named test cases, written outside Git for a person to review; **not yet reviewed by a person**.

Learning curve (validation top-1): 99.63 % with 34211 cases, 99.65 % with 85594 cases, 99.67 % with 171314 cases, 99.70 % with 343054 cases.

## Promotion decision: not a candidate

- it was not tested on independent data: the owner's case set is not supplied (E35)
- no safety measure exists for it: the data hold no urgency labels
- its cases are simulated (E55): a result on them is not a result on people

![archive-15--gradient_boosted_trees--as-recorded--reliability.svg](archive-15--gradient_boosted_trees--as-recorded--reliability.svg)
![archive-15--gradient_boosted_trees--as-recorded--risk-coverage.svg](archive-15--gradient_boosted_trees--as-recorded--risk-coverage.svg)
![archive-15--gradient_boosted_trees--as-recorded--confusions.svg](archive-15--gradient_boosted_trees--as-recorded--confusions.svg)
![archive-15--gradient_boosted_trees--as-recorded--learning-curve.svg](archive-15--gradient_boosted_trees--as-recorded--learning-curve.svg)
