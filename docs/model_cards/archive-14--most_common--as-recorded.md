# Model card: archive 14, most common (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `61d1542deec76018`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 32 columns (28 items, 0 answer columns, age, Female/Male/Other); missing cells read as recorded; 30 labels; learned from 17439 training cases only
- **Trained on** 17439 cases, **measured on** 2529 validation cases, in 0.0 s

| Validation | Value |
|---|---|
| first choice right | 3.28 % |
| right among the first three | unavailable |
| macro F1 | 0.0021 |
| balanced accuracy | 0.0333 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
