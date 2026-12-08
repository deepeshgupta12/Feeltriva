# Model card: archive 16, logistic regression (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `9fd42879a03b2b1f`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"C": 3.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 583 columns (583 items, 0 answer columns); missing cells read as recorded; 803 labels; learned from 135011 training cases only
- **Trained on** 135011 cases, **measured on** 18509 validation cases, in 605.2 s

| Validation | Value |
|---|---|
| first choice right | 85.09 % |
| right among the first three | 95.78 % |
| macro F1 | 0.7897 |
| balanced accuracy | 0.8105 |
| log loss (labels seen in training) | 0.3501260007831351 |

## Chosen for its source, then calibrated and tested once (M4.5)

Chosen on validation top-1. Calibration partition (9822 cases): temperature 1.0. Frozen before the test partition was read: `{"model": "logistic_regression", "run_id": "9fd42879a03b2b1f", "temperature": 1.0, "abstain_below_top_score": 0.5764556249068064, "coverage_aimed_at": 0.8}`.

| Test | This model | Always the most common label |
|---|---|---|
| first choice right | 84.90 % (84.04 % to 85.75 %) | 0.58 % (0.27 % to 0.95 %) |
| right among the first three / five | 95.58 % / 97.65 % | — |
| macro F1 | 0.7497 | 0.0000 |
| rare labels right | 36.88 % | 0.00 % |
| Brier score / log loss | 0.1706708387302327 / 0.3569954982012492 | — |
| expected calibration error | 0.014442318412238479 | — |

Test cases: 27330; 95 % intervals by resampling whole groups (10962 groups).

Abstaining below the frozen top score: answers 81.96 % of the test cases, right for 96.23 % of those.
Missingness (5000 test cases): right 85.64 % with nothing hidden, 69.20 % with 25 % of the known cells hidden, 43.30 % with 50 % of the known cells hidden.
Slices by sex and age: unavailable (the source records neither).

Not measurable here: leave one source out: no two independent sources share their items: only archives 12 and 16 do, and they are not independent (E134); urgency: the data hold no urgency labels; external population: the owner's case set is not supplied (E35)

Failure sample: 50 of the 4127 wrongly named test cases, written outside Git for a person to review; **not yet reviewed by a person**.

Learning curve (validation top-1): 75.08 % with 14144 cases, 81.55 % with 34055 cases, 83.97 % with 69997 cases, 85.09 % with 135011 cases.

## Promotion decision: not a candidate

- it was not tested on independent data: the owner's case set is not supplied (E35)
- no safety measure exists for it: the data hold no urgency labels

![archive-16--logistic_regression--as-recorded--C3--reliability.svg](archive-16--logistic_regression--as-recorded--C3--reliability.svg)
![archive-16--logistic_regression--as-recorded--C3--risk-coverage.svg](archive-16--logistic_regression--as-recorded--C3--risk-coverage.svg)
![archive-16--logistic_regression--as-recorded--C3--confusions.svg](archive-16--logistic_regression--as-recorded--C3--confusions.svg)
![archive-16--logistic_regression--as-recorded--C3--learning-curve.svg](archive-16--logistic_regression--as-recorded--C3--learning-curve.svg)
