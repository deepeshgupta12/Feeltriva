# Consultations with a complete history, layer by layer (E211)

Written by `uv run python -m evaluations.histories`. 200 synthetic people (100 conditions, saying one or two present details; seed 20261229), each with a history of present, absent and unknown details; a detail outside it is answered not sure. Through the product's result path with the classifier; stand-in models; nothing sent.

| Measure | alternatives-once (alternatives-once) | minimum-two (minimum-two) | no-weighs-less (no-weighs-less) | product (the product) | signs-first (signs-first) | specificity (specificity) |
|---|---|---|---|---|---|---|
| consultations | 200 | 200 | 200 | 200 | 200 | 200 |
| urgent or emergency handoffs (no shortlist shown) | 34 | 30 | 34 | 32 | 37 | 30 |
| 1. reading: details named in the first message, read | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 |
| 2. questions about the person's condition | 532 of 1602 (33.2 %) | 450 of 1573 (28.6 %) | 584 of 1642 (35.6 %) | 491 of 1623 (30.3 %) | 369 of 1601 (23.0 %) | 491 of 1605 (30.6 %) |
| 2. yes answers per consultation (mean) | 1.02 | 0.81 | 1.04 | 0.94 | 0.68 | 0.94 |
| 3. routine: the person's condition has the details it needs | 86 of 166 (51.8 %) | 133 of 170 (78.2 %) | 90 of 166 (54.2 %) | 79 of 168 (47.0 %) | 57 of 163 (35.0 %) | 83 of 170 (48.8 %) |
| 4. of those, the condition among the three shown | 51 of 86 (59.3 %) | 67 of 133 (50.4 %) | 56 of 90 (62.2 %) | 50 of 79 (63.3 %) | 40 of 57 (70.2 %) | 54 of 83 (65.1 %) |
| 5. routine: the person's condition shown to the person | 51 of 166 (30.7 %) | 67 of 170 (39.4 %) | 56 of 166 (33.7 %) | 50 of 168 (29.8 %) | 40 of 163 (24.5 %) | 54 of 170 (31.8 %) |
| 5. routine: no condition shown | 80 of 166 (48.2 %) | 37 of 170 (21.8 %) | 76 of 166 (45.8 %) | 89 of 168 (53.0 %) | 106 of 163 (65.0 %) | 87 of 170 (51.2 %) |
| 1. reading the first message: read as absent / uncertain / missed | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 |
| 1b. reading the second message: read (of named) / as absent / uncertain / missed | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 |
| 6. after an empty result, one more detail: condition shown / any shown | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| intimate questions (not about the person's condition) | 104 (53) | 96 (56) | 91 (37) | 102 (52) | 77 (41) | 106 (57) |
| routine: why the questions ended | {'enough to rank: no answer would change what is shown': 18, 'no remaining useful question': 9, 'question limit': 139} | {'enough to rank: no answer would change what is shown': 23, 'no remaining useful question': 3, 'question limit': 144} | {'enough to rank: no answer would change what is shown': 15, 'no remaining useful question': 1, 'question limit': 150} | {'enough to rank: no answer would change what is shown': 13, 'no remaining useful question': 9, 'question limit': 146} | {'enough to rank: no answer would change what is shown': 12, 'no remaining useful question': 6, 'question limit': 145} | {'enough to rank: no answer would change what is shown': 16, 'no remaining useful question': 11, 'question limit': 143} |

## The same histories said four ways (`presentations`, E212)

Each of the 100 histories said with one, two or three of its present details, and with one and then one more when invited to add anything else (a second message before the questions). The person's answers follow the same history in every presentation.

| Measure | history, one detail | history, two details | history, three details | history, one detail, then one more when invited |
|---|---|---|---|---|
| consultations | 100 | 100 | 100 | 100 |
| urgent or emergency handoffs (no shortlist shown) | 14 | 18 | 23 | 18 |
| 1. reading: details named in the first message, read | 100 of 100 | 199 of 200 | 295 of 300 | 100 of 100 |
| 2. questions about the person's condition | 240 of 869 (27.6 %) | 251 of 754 (33.3 %) | 196 of 666 (29.4 %) | 251 of 754 (33.3 %) |
| 2. yes answers per consultation (mean) | 1.01 | 0.86 | 0.33 | 0.86 |
| 3. routine: the person's condition has the details it needs | 23 of 86 (26.7 %) | 56 of 82 (68.3 %) | 77 of 77 (100.0 %) | 56 of 82 (68.3 %) |
| 4. of those, the condition among the three shown | 9 of 23 (39.1 %) | 41 of 56 (73.2 %) | 60 of 77 (77.9 %) | 41 of 56 (73.2 %) |
| 5. routine: the person's condition shown to the person | 9 of 86 (10.5 %) | 41 of 82 (50.0 %) | 60 of 77 (77.9 %) | 41 of 82 (50.0 %) |
| 5. routine: no condition shown | 63 of 86 (73.3 %) | 26 of 82 (31.7 %) | 0 of 77 (0.0 %) | 26 of 82 (31.7 %) |
| 1. reading the first message: read as absent / uncertain / missed | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 5 | 0 / 0 / 0 |
| 1b. reading the second message: read (of named) / as absent / uncertain / missed | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 0 of 0 / 0 / 0 / 0 | 100 of 100 / 0 / 0 / 0 |
| 6. after an empty result, one more detail: condition shown / any shown | 11 / 14 of 63 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| intimate questions (not about the person's condition) | 58 (34) | 44 (18) | 38 (15) | 44 (18) |
| routine: why the questions ended | {'enough to rank: no answer would change what is shown': 3, 'no remaining useful question': 5, 'question limit': 78} | {'enough to rank: no answer would change what is shown': 10, 'no remaining useful question': 4, 'question limit': 68} | {'enough to rank: no answer would change what is shown': 15, 'question limit': 62} | {'enough to rank: no answer would change what is shown': 10, 'no remaining useful question': 4, 'question limit': 68} |
| urgent or emergency outcome lost compared with one detail | 0 | 0 | 0 | 0 |
