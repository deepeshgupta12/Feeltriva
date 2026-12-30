# Consultations with a complete history, layer by layer (E211)

Written by `uv run python -m evaluations.histories`. 200 synthetic people (100 conditions, saying one or two present details; seed 20261229), each with a history of present, absent and unknown details; a detail outside it is answered not sure. Through the product's result path with the classifier; stand-in models; nothing sent.

| Measure | alternatives-once (alternatives-once) | minimum-two (minimum-two) | no-weighs-less (no-weighs-less) | product (the product) | signs-first (signs-first) | specificity (specificity) |
|---|---|---|---|---|---|---|
| consultations | 200 | 200 | 200 | 200 | 200 | 200 |
| urgent or emergency handoffs (no shortlist shown) | 34 | 30 | 34 | 32 | 37 | 30 |
| 1. reading: details named in the first message, read | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 |
| 2. questions about the person's condition | 531 of 1607 (33.0 %) | 453 of 1583 (28.6 %) | 584 of 1651 (35.4 %) | 490 of 1628 (30.1 %) | 369 of 1605 (23.0 %) | 490 of 1610 (30.4 %) |
| 2. yes answers per consultation (mean) | 1.01 | 0.81 | 1.04 | 0.93 | 0.67 | 0.94 |
| 3. routine: the person's condition has the details it needs | 84 of 166 (50.6 %) | 66 of 170 (38.8 %) | 89 of 166 (53.6 %) | 77 of 168 (45.8 %) | 55 of 163 (33.7 %) | 81 of 170 (47.6 %) |
| 4. of those, the condition among the three shown | 49 of 84 (58.3 %) | 39 of 66 (59.1 %) | 55 of 89 (61.8 %) | 48 of 77 (62.3 %) | 38 of 55 (69.1 %) | 52 of 81 (64.2 %) |
| 5. routine: the person's condition shown to the person | 49 of 166 (29.5 %) | 66 of 170 (38.8 %) | 55 of 166 (33.1 %) | 48 of 168 (28.6 %) | 38 of 163 (23.3 %) | 52 of 170 (30.6 %) |
| 5. routine: no condition shown | 82 of 166 (49.4 %) | 38 of 170 (22.4 %) | 77 of 166 (46.4 %) | 91 of 168 (54.2 %) | 108 of 163 (66.3 %) | 89 of 170 (52.4 %) |
| routine: why the questions ended | {'enough to rank: no answer would change what is shown': 17, 'no remaining useful question': 10, 'question limit': 139} | {'enough to rank: no answer would change what is shown': 22, 'no remaining useful question': 3, 'question limit': 145} | {'enough to rank: no answer would change what is shown': 14, 'no remaining useful question': 1, 'question limit': 151} | {'enough to rank: no answer would change what is shown': 12, 'no remaining useful question': 10, 'question limit': 146} | {'enough to rank: no answer would change what is shown': 11, 'no remaining useful question': 7, 'question limit': 145} | {'enough to rank: no answer would change what is shown': 15, 'no remaining useful question': 12, 'question limit': 143} |
