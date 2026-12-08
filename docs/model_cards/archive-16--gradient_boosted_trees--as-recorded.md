# Model card: archive 16, gradient boosted trees (as recorded)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `acad479dc4412108`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 583 columns (583 items, 0 answer columns); missing cells read as recorded; 803 labels; learned from 135011 training cases only
- **Trained on** 135011 cases, **measured on** 18509 validation cases, in 11115.0 s

| Validation | Value |
|---|---|
| first choice right | 82.80 % |
| right among the first three | 94.49 % |
| macro F1 | 0.7425 |
| balanced accuracy | 0.7579 |
| log loss (labels seen in training) | 0.47137919005275747 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
