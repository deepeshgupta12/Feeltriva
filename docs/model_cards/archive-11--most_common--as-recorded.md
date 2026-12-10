# Model card: archive 11, most common (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `cbe7cddabb034f43`, seed 42, data hash `14d990284b7d9f9f`
- **Settings:** `{}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 172 columns (172 items, 0 answer columns); missing cells read as recorded; 45 labels; learned from 70157 training cases only
- **Trained on** 70157 cases, **measured on** 9918 validation cases, in 0.0 s

| Validation | Value |
|---|---|
| first choice right | 21.26 % |
| right among the first three | unavailable |
| macro F1 | 0.0095 |
| balanced accuracy | 0.0270 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
