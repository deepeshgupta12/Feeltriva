# Model card: archive 12, logistic regression (unknown)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `0f03e02bb4f92e9e`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"C": 1.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 375 columns (375 items, 0 answer columns); missing cells read unknown; 710 labels; learned from 172893 training cases only
- **Trained on** 172893 cases, **measured on** 24730 validation cases, in 1660.9 s

| Validation | Value |
|---|---|
| first choice right | 85.62 % |
| right among the first three | 95.63 % |
| macro F1 | 0.7704 |
| balanced accuracy | 0.7829 |
| log loss (labels seen in training) | 0.3943166622035201 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
