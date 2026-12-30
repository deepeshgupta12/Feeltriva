# Consultations with a complete history, layer by layer (E211)

Written by `uv run python -m evaluations.histories`. 200 synthetic people (100 conditions, saying one or two present details; seed 20261229), each with a history of present, absent and unknown details; a detail outside it is answered not sure. Through the product's result path with the classifier; stand-in models; nothing sent.

| Measure | alternatives-once (alternatives-once) | minimum-two (minimum-two) | no-weighs-less (no-weighs-less) | product (the product) | signs-first (signs-first) | specificity (specificity) |
|---|---|---|---|---|---|---|
| consultations | 200 | 200 | 200 | 200 | 200 | 200 |
| urgent or emergency handoffs (no shortlist shown) | 34 | 30 | 34 | 32 | 37 | 30 |
| 1. reading: details named in the first message, read | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 | 299 of 300 |
| 2. questions about the person's condition | 531 of 1607 (33.0 %) | 453 of 1583 (28.6 %) | 584 of 1651 (35.4 %) | 490 of 1628 (30.1 %) | 369 of 1605 (23.0 %) | 490 of 1610 (30.4 %) |
| 2. yes answers per consultation (mean) | 1.01 | 0.81 | 1.04 | 0.93 | 0.67 | 0.94 |
| 3. routine: the person's condition has the details it needs | 84 of 166 (50.6 %) | 132 of 170 (77.6 %) | 89 of 166 (53.6 %) | 77 of 168 (45.8 %) | 55 of 163 (33.7 %) | 81 of 170 (47.6 %) |
| 4. of those, the condition among the three shown | 49 of 84 (58.3 %) | 66 of 132 (50.0 %) | 55 of 89 (61.8 %) | 48 of 77 (62.3 %) | 38 of 55 (69.1 %) | 52 of 81 (64.2 %) |
| 5. routine: the person's condition shown to the person | 49 of 166 (29.5 %) | 66 of 170 (38.8 %) | 55 of 166 (33.1 %) | 48 of 168 (28.6 %) | 38 of 163 (23.3 %) | 52 of 170 (30.6 %) |
| 5. routine: no condition shown | 82 of 166 (49.4 %) | 38 of 170 (22.4 %) | 77 of 166 (46.4 %) | 91 of 168 (54.2 %) | 108 of 163 (66.3 %) | 89 of 170 (52.4 %) |
| intimate questions (not about the person's condition) | 112 (61) | 100 (58) | 98 (44) | 110 (60) | 80 (44) | 110 (62) |
| routine: why the questions ended | {'enough to rank: no answer would change what is shown': 17, 'no remaining useful question': 10, 'question limit': 139} | {'enough to rank: no answer would change what is shown': 22, 'no remaining useful question': 3, 'question limit': 145} | {'enough to rank: no answer would change what is shown': 14, 'no remaining useful question': 1, 'question limit': 151} | {'enough to rank: no answer would change what is shown': 12, 'no remaining useful question': 10, 'question limit': 146} | {'enough to rank: no answer would change what is shown': 11, 'no remaining useful question': 7, 'question limit': 145} | {'enough to rank: no answer would change what is shown': 15, 'no remaining useful question': 12, 'question limit': 143} |

## The same histories said four ways (`presentations`, E212)

Each of the 100 histories said with one, two or three of its present details, and with one and then one more when invited to add anything else (a second message before the questions). The person's answers follow the same history in every presentation.

| Measure | history, one detail | history, two details | history, three details | history, one detail, then one more when invited |
|---|---|---|---|---|
| consultations | 100 | 100 | 100 | 100 |
| urgent or emergency handoffs (no shortlist shown) | 14 | 18 | 23 | 18 |
| 1. reading: details named in the first message, read | 100 of 100 | 199 of 200 | 295 of 300 | 100 of 100 |
| 2. questions about the person's condition | 240 of 869 (27.6 %) | 250 of 759 (32.9 %) | 194 of 666 (29.1 %) | 251 of 754 (33.3 %) |
| 2. yes answers per consultation (mean) | 1.01 | 0.85 | 0.33 | 0.86 |
| 3. routine: the person's condition has the details it needs | 23 of 86 (26.7 %) | 54 of 82 (65.9 %) | 75 of 77 (97.4 %) | 56 of 82 (68.3 %) |
| 4. of those, the condition among the three shown | 9 of 23 (39.1 %) | 39 of 54 (72.2 %) | 58 of 75 (77.3 %) | 41 of 56 (73.2 %) |
| 5. routine: the person's condition shown to the person | 9 of 86 (10.5 %) | 39 of 82 (47.6 %) | 58 of 77 (75.3 %) | 41 of 82 (50.0 %) |
| 5. routine: no condition shown | 63 of 86 (73.3 %) | 28 of 82 (34.1 %) | 2 of 77 (2.6 %) | 26 of 82 (31.7 %) |
| intimate questions (not about the person's condition) | 58 (34) | 52 (26) | 36 (14) | 44 (18) |
| routine: why the questions ended | {'enough to rank: no answer would change what is shown': 3, 'no remaining useful question': 5, 'question limit': 78} | {'enough to rank: no answer would change what is shown': 9, 'no remaining useful question': 5, 'question limit': 68} | {'enough to rank: no answer would change what is shown': 15, 'question limit': 62} | {'enough to rank: no answer would change what is shown': 10, 'no remaining useful question': 4, 'question limit': 68} |
| urgent or emergency outcome lost compared with one detail | 0 | 0 | 0 | 0 |
