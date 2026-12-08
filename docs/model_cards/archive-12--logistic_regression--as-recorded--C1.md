# Model card: archive 12, logistic regression (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `727cd7781061c910`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"C": 1.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 375 columns (375 items, 0 answer columns); missing cells read as recorded; 710 labels; learned from 172893 training cases only
- **Trained on** 172893 cases, **measured on** 24730 validation cases, in 391.5 s

| Validation | Value |
|---|---|
| first choice right | 86.45 % |
| right among the first three | 96.12 % |
| macro F1 | 0.8400 |
| balanced accuracy | 0.8568 |
| log loss (labels seen in training) | 0.32015284043678033 |

## Chosen for its source, then calibrated and tested once (M4.5)

Chosen on validation top-1. Calibration partition (12635 cases): temperature 0.9438743126816933. Frozen before the test partition was read: `{"model": "logistic_regression", "run_id": "727cd7781061c910", "temperature": 0.9438743126816933, "abstain_below_top_score": 0.722903298589925, "coverage_aimed_at": 0.8}`.

| Test | This model | Always the most common label |
|---|---|---|
| first choice right | 87.13 % (86.66 % to 87.58 %) | 0.43 % (0.37 % to 0.50 %) |
| right among the first three / five | 96.29 % / 98.17 % | — |
| macro F1 | 0.8433 | 0.0000 |
| rare labels right | 80.68 % | 0.00 % |
| Brier score / log loss | 0.1531624576138217 / 0.30437604608394225 | — |
| expected calibration error | 0.009278147304557498 | — |

Test cases: 36687; 95 % intervals by resampling whole groups (25094 groups).

Abstaining below the frozen top score: answers 79.58 % of the test cases, right for 98.51 % of those.
Missingness (5000 test cases): right 87.18 % with nothing hidden, 72.44 % with 25 % of the known cells hidden, 48.80 % with 50 % of the known cells hidden.
Slices by sex and age: unavailable (the source records neither).

Not measurable here: leave one source out: no two independent sources share their items: only archives 12 and 16 do, and they are not independent (E134); urgency: the data hold no urgency labels; external population: the owner's case set is not supplied (E35)

Failure sample: 50 of the 4721 wrongly named test cases, written outside Git for a person to review; **not yet reviewed by a person**.

Learning curve (validation top-1): 80.42 % with 17234 cases, 84.94 % with 43346 cases, 85.66 % with 86497 cases, 86.45 % with 172893 cases.

## Promotion decision: not a candidate

- it was not tested on independent data: the owner's case set is not supplied (E35)
- no safety measure exists for it: the data hold no urgency labels

![archive-12--logistic_regression--as-recorded--C1--reliability.svg](archive-12--logistic_regression--as-recorded--C1--reliability.svg)
![archive-12--logistic_regression--as-recorded--C1--risk-coverage.svg](archive-12--logistic_regression--as-recorded--C1--risk-coverage.svg)
![archive-12--logistic_regression--as-recorded--C1--confusions.svg](archive-12--logistic_regression--as-recorded--C1--confusions.svg)
![archive-12--logistic_regression--as-recorded--C1--learning-curve.svg](archive-12--logistic_regression--as-recorded--C1--learning-curve.svg)
