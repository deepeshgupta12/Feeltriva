# Model card: archive 15, nearest profile (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `46dc031ff810c621`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"distance": "cells that disagree among those known in both", "ties": "the first of the nearest profiles in the order of their bit patterns (known cells, then cells that are 1)", "shared_profile": "its most common training label; on a tie, the label first in alphabetical order"}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 513 columns (208 items, 302 answer columns, age, F/M); missing cells read as recorded; 49 labels; learned from 343054 training cases only
- **Trained on** 343054 cases, **measured on** 52536 validation cases, in 1516.8 s

| Validation | Value |
|---|---|
| first choice right | 63.28 % |
| right among the first three | unavailable |
| macro F1 | 0.5935 |
| balanced accuracy | 0.6458 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
