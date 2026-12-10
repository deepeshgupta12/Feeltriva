# Model card: archive 11, gradient boosted trees (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `ce0588e693acdc61`, seed 42, data hash `14d990284b7d9f9f`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 172 columns (172 items, 0 answer columns); missing cells read as recorded; 45 labels; learned from 70157 training cases only
- **Trained on** 70157 cases, **measured on** 9918 validation cases, in 170.7 s

| Validation | Value |
|---|---|
| first choice right | 64.54 % |
| right among the first three | 89.57 % |
| macro F1 | 0.4033 |
| balanced accuracy | 0.3826 |
| log loss (labels seen in training) | 1.1377251670442714 |

## Chosen for its source, then calibrated and tested once (M4.5)

Chosen on validation top-1. Calibration partition (5000 cases): temperature 0.7071067811865475. Frozen before the test partition was read: `{"model": "gradient_boosted_trees", "run_id": "ce0588e693acdc61", "temperature": 0.7071067811865475, "abstain_below_top_score": 0.41994288759291476, "coverage_aimed_at": 0.8}`.

| Test | This model | Always the most common label |
|---|---|---|
| first choice right | 63.60 % (62.76 % to 64.31 %) | 21.57 % (20.95 % to 22.16 %) |
| right among the first three / five | 89.25 % / 95.30 % | — |
| macro F1 | 0.3304 | 0.0084 |
| rare labels right | 0.00 % | 0.00 % |
| Brier score / log loss | 0.4900299699377444 / 1.1003825238672653 | — |
| expected calibration error | 0.01271322224511967 | — |

Test cases: 14925; 95 % intervals by resampling whole groups (14925 groups).

Abstaining below the frozen top score: answers 79.75 % of the test cases, right for 71.27 % of those.
Missingness (5000 test cases): right 63.90 % with nothing hidden, 44.38 % with 25 % of the known cells hidden, 31.06 % with 50 % of the known cells hidden.
Slices by sex and age: unavailable (the source records neither).

Not measurable here: leave one source out: no two independent sources share their items: only archives 12 and 16 do, and they are not independent (E134); urgency: the data hold no urgency labels; external population: the owner's case set is not supplied (E35)

Failure sample: 50 of the 5433 wrongly named test cases, written outside Git for a person to review; **not yet reviewed by a person**.

Learning curve (validation top-1): 50.82 % with 7016 cases, 57.27 % with 17539 cases, 61.89 % with 35078 cases, 64.54 % with 70157 cases.

## Promotion decision: not a candidate

- it was not tested on independent data: the owner's case set is not supplied (E35)
- no safety measure exists for it: the data hold no urgency labels
- how its labels were assigned is not known, and they do not sit where the same condition names sit in archives 12 and 16 (M4.2): what it learned may not be those conditions (E154)

![archive-11--gradient_boosted_trees--as-recorded--reliability.svg](archive-11--gradient_boosted_trees--as-recorded--reliability.svg)
![archive-11--gradient_boosted_trees--as-recorded--risk-coverage.svg](archive-11--gradient_boosted_trees--as-recorded--risk-coverage.svg)
![archive-11--gradient_boosted_trees--as-recorded--confusions.svg](archive-11--gradient_boosted_trees--as-recorded--confusions.svg)
![archive-11--gradient_boosted_trees--as-recorded--learning-curve.svg](archive-11--gradient_boosted_trees--as-recorded--learning-curve.svg)
