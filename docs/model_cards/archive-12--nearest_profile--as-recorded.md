# Model card: archive 12, nearest profile (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `8246a1b97e52f1ba`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"distance": "cells that disagree among those known in both", "ties": "the first of the nearest profiles in the order of their bit patterns (known cells, then cells that are 1)", "shared_profile": "its most common training label; on a tie, the label first in alphabetical order"}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 375 columns (375 items, 0 answer columns); missing cells read as recorded; 710 labels; learned from 172893 training cases only
- **Trained on** 172893 cases, **measured on** 24730 validation cases, in 96.5 s

| Validation | Value |
|---|---|
| first choice right | 71.47 % |
| right among the first three | unavailable |
| macro F1 | 0.6452 |
| balanced accuracy | 0.6685 |
| log loss (labels seen in training) | unavailable |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
