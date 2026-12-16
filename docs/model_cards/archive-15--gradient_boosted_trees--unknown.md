# Model card: archive 15, gradient boosted trees (unknown)

Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a clinical result. No score of this model is shown to anyone as a probability of a disease.

- **Run:** `2f49a2a9e1d75fad`, seed 42, data hash `d584e1be75f19e85`
- **Settings:** `{"max_iter": 100, "learning_rate": 0.1, "max_leaf_nodes": 31, "l2_regularization": 1.0, "early_stopping": false}`
- **Libraries:** python 3.12.2, numpy 2.3.5, scikit-learn 1.9.1
- **Features:** 513 columns (208 items, 302 answer columns, age, F/M); missing cells read unknown; 49 labels; learned from 343054 training cases only
- **Trained on** 343054 cases, **measured on** 52536 validation cases, in 1226.8 s

| Validation | Value |
|---|---|
| first choice right | 99.70 % |
| right among the first three | 100.00 % |
| macro F1 | 0.9966 |
| balanced accuracy | 0.9964 |
| log loss (labels seen in training) | 0.010069221246268615 |

Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).

## Served to order possible explanations only (E171)

The owner chose to serve this model in the assessment service. It orders only the conditions it knows among possible explanations that match the same number of a person's details, within the places they already hold. No score of it is shown to anyone; a score is not a probability of a disease. Its cases are simulated (E55): a result on them is not a result on people. Measured on validation only: the test partition was read once for the model chosen before (E141), so this model has no test result.

With few details known (5000 validation cases, sex unknown, age kept): first choice right 39.80 % with 3 things said, 55.46 % with 5 things said, 79.88 % with 10 things said, 99.66 % with everything said; always the most common label 8.24 %.
