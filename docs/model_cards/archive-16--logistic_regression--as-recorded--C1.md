# Model card: archive 16, logistic regression (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `5afd883d8739cec2`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"C": 1.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 583 columns (583 items, 0 answer columns); missing cells read as recorded; 803 labels; learned from 135011 training cases only
- **Trained on** 135011 cases, **measured on** 18509 validation cases, in 650.0 s

| Validation | Value |
|---|---|
| first choice right | 85.06 % |
| right among the first three | 95.91 % |
| macro F1 | 0.7845 |
| balanced accuracy | 0.8017 |
| log loss (labels seen in training) | 0.3384920034972512 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
