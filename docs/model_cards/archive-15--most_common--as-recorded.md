# Model card: archive 15, most common (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `c3793011d513cc6c`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 513 columns (208 items, 302 answer columns, age, F/M); missing cells read as recorded; 49 labels; learned from 343054 training cases only
- **Trained on** 343054 cases, **measured on** 52536 validation cases, in 0.1 s

| Validation | Value |
|---|---|
| first choice right | 7.40 % |
| right among the first three | unavailable |
| macro F1 | 0.0028 |
| balanced accuracy | 0.0204 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
