# Model card: archive 14, nearest profile (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `7225573b7b5edd64`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"distance": "cells that disagree among those known in both", "ties": "the first of the nearest profiles in the order of their bit patterns (known cells, then cells that are 1)", "shared_profile": "its most common training label; on a tie, the label first in alphabetical order"}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 32 columns (28 items, 0 answer columns, age, Female/Male/Other); missing cells read as recorded; 30 labels; learned from 17439 training cases only
- **Trained on** 17439 cases, **measured on** 2529 validation cases, in 0.5 s

| Validation | Value |
|---|---|
| first choice right | 3.48 % |
| right among the first three | unavailable |
| macro F1 | 0.0348 |
| balanced accuracy | 0.0350 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
