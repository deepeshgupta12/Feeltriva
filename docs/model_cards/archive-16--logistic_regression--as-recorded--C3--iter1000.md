# Model card: archive 16, logistic regression (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `c1dd68537a53ebbc`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"C": 3.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 1000}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 583 columns (583 items, 0 answer columns); missing cells read as recorded; 803 labels; learned from 135011 training cases only
- **Trained on** 135011 cases, **measured on** 18509 validation cases, in 936.6 s

| Validation | Value |
|---|---|
| first choice right | 85.19 % |
| right among the first three | 95.95 % |
| macro F1 | 0.7913 |
| balanced accuracy | 0.8133 |
| log loss (labels seen in training) | 0.3307004013685823 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
