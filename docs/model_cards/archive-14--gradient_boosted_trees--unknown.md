# Model card: archive 14, gradient boosted trees (unknown)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `4f15ffca5cc8fa90`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 32 columns (28 items, 0 answer columns, age, Female/Male/Other); missing cells read unknown; 30 labels; learned from 17439 training cases only
- **Trained on** 17439 cases, **measured on** 2529 validation cases, in 27.8 s

| Validation | Value |
|---|---|
| first choice right | 3.64 % |
| right among the first three | 10.48 % |
| macro F1 | 0.0358 |
| balanced accuracy | 0.0362 |
| log loss (labels seen in training) | 3.5580943248104226 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).
