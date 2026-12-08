# Model card: archive 12, most common (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `5908c4a59a7e3076`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 375 columns (375 items, 0 answer columns); missing cells read as recorded; 710 labels; learned from 172893 training cases only
- **Trained on** 172893 cases, **measured on** 24730 validation cases, in 0.0 s

| Validation | Value |
|---|---|
| first choice right | 0.46 % |
| right among the first three | unavailable |
| macro F1 | 0.0000 |
| balanced accuracy | 0.0016 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
