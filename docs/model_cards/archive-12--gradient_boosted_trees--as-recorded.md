# Model card: archive 12, gradient boosted trees (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `799eaeb8704dac2a`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 375 columns (375 items, 0 answer columns); missing cells read as recorded; 710 labels; learned from 172893 training cases only
- **Trained on** 172893 cases, **measured on** 24730 validation cases, in 9614.3 s

| Validation | Value |
|---|---|
| first choice right | 84.88 % |
| right among the first three | 95.17 % |
| macro F1 | 0.8042 |
| balanced accuracy | 0.8128 |
| log loss (labels seen in training) | 0.42699622843235313 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
