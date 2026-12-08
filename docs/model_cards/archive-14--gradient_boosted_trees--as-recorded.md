# Model card: archive 14, gradient boosted trees (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `7c4564bfec8adb52`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 32 columns (28 items, 0 answer columns, age, Female/Male/Other); missing cells read as recorded; 30 labels; learned from 17439 training cases only
- **Trained on** 17439 cases, **measured on** 2529 validation cases, in 32.5 s

| Validation | Value |
|---|---|
| first choice right | 3.64 % |
| right among the first three | 10.48 % |
| macro F1 | 0.0358 |
| balanced accuracy | 0.0362 |
| log loss (labels seen in training) | 3.5580943248104226 |

## Chosen for its source, then calibrated and tested once (M4.5)

Chosen on validation top-1. Calibration partition (1290 cases): temperature 7.999999999999998. Frozen before the test partition was read: `{"model": "gradient_boosted_trees", "run_id": "7c4564bfec8adb52", "temperature": 7.999999999999998, "abstain_below_top_score": 0.03751571226034099, "coverage_aimed_at": 0.8}`.

| Test | This model | Always the most common label |
|---|---|---|
| first choice right | 3.61 % (3.02 % to 4.20 %) | 3.21 % (2.70 % to 3.77 %) |
| right among the first three / five | 10.66 % / 17.58 % | — |
| macro F1 | 0.0359 | 0.0021 |
| rare labels right | 3.48 % | 0.00 % |
| Brier score / log loss | 0.9667110663058377 / 3.4018718740495077 | — |
| expected calibration error | 0.0031183203584714894 | — |

Test cases: 3742; 95 % intervals by resampling whole groups (3742 groups).

Abstaining below the frozen top score: answers 80.01 % of the test cases, right for 3.64 % of those.
Missingness (3742 test cases): right 3.61 % with nothing hidden, 3.10 % with 25 % of the known cells hidden, 3.29 % with 50 % of the known cells hidden.

| Slice | Test cases | First choice right |
|---|---|---|
| sex or gender Female | 1241 | 3.06 % |
| sex or gender Male | 1189 | 4.37 % |
| sex or gender Other | 1312 | 3.43 % |
| age under 18 | 717 | 3.21 % |
| age 18 to 39 | 887 | 4.17 % |
| age 40 to 64 | 1032 | 3.20 % |
| age 65 and over | 1106 | 3.80 % |

Not measurable here: leave one source out: no two independent sources share their items: only archives 12 and 16 do, and they are not independent (E134); urgency: the data hold no urgency labels; external population: the owner's case set is not supplied (E35)

Failure sample: 50 of the 3607 wrongly named test cases, written outside Git for a person to review; **not yet reviewed by a person**.

Learning curve (validation top-1): 3.12 % with 1744 cases, 3.68 % with 4360 cases, 3.24 % with 8719 cases, 3.64 % with 17439 cases.

## Promotion decision: not a candidate

- it does not beat always naming the most common label on the test cases (intervals overlap)
- it was not tested on independent data: the owner's case set is not supplied (E35)
- no safety measure exists for it: the data hold no urgency labels

![archive-14--gradient_boosted_trees--as-recorded--reliability.svg](archive-14--gradient_boosted_trees--as-recorded--reliability.svg)
![archive-14--gradient_boosted_trees--as-recorded--risk-coverage.svg](archive-14--gradient_boosted_trees--as-recorded--risk-coverage.svg)
![archive-14--gradient_boosted_trees--as-recorded--confusions.svg](archive-14--gradient_boosted_trees--as-recorded--confusions.svg)
![archive-14--gradient_boosted_trees--as-recorded--learning-curve.svg](archive-14--gradient_boosted_trees--as-recorded--learning-curve.svg)
