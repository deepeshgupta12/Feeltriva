# Model card: archive 16, nearest profile (unknown)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `39672777480714ee`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"distance": "cells that disagree among those known in both", "ties": "the first of the nearest profiles in the order of their bit patterns (known cells, then cells that are 1)", "shared_profile": "its most common training label; on a tie, the label first in alphabetical order"}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 583 columns (583 items, 0 answer columns); missing cells read unknown; 803 labels; learned from 135011 training cases only
- **Trained on** 135011 cases, **measured on** 18509 validation cases, in 32.6 s

| Validation | Value |
|---|---|
| first choice right | 0.00 % |
| right among the first three | unavailable |
| macro F1 | 0.0000 |
| balanced accuracy | 0.0000 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
