# Model card: archive 11, logistic regression (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `593bc585b1f3b567`, seed 42, data hash `14d990284b7d9f9f`
- **Settings:** `{"C": 1.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 172 columns (172 items, 0 answer columns); missing cells read as recorded; 45 labels; learned from 70157 training cases only
- **Trained on** 70157 cases, **measured on** 9918 validation cases, in 10.4 s

| Validation | Value |
|---|---|
| first choice right | 42.97 % |
| right among the first three | 74.17 % |
| macro F1 | 0.2845 |
| balanced accuracy | 0.2804 |
| log loss (labels seen in training) | 1.7393259277765978 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
