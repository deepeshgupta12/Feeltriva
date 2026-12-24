# The consultation on frozen synthetic cases: stopping strategies compared (milestone 4D)

> Written by `uv run python -m evaluations.consultation` (the owner's audits of 2026-12-24). Synthetic consultations
> through the service with the real serving bundle and stand-in models (they read the everyday names and aliases, or
> fail); **nothing was sent anywhere**; the seed and the cases are fixed. Engineering measures on synthetic cases,
> never diagnostic accuracy. The cost is an estimate from the measured warm extraction request (E164).

- **current**: no review after five questions (the rule of E202), concepts counted once, overlapping phrases once
- **adaptive**: the review after five questions (the owner's decision of 2026-12-24), otherwise as current
- **adaptive-integrated**: the review after five questions (the owner's decision of 2026-12-24), otherwise as current; the result as the product builds it (classifier on)
- **current-with-relevance-rejected**: no review after five questions (the rule of E202), concepts counted once, overlapping phrases once; with a weighting of questions by how specific a detail is to the complaint, tried on 2026-12-24 and rejected: worse on premature stops, relevance and consistency

| Measure | current | adaptive | adaptive-integrated | current-with-relevance-rejected |
|---|---|---|---|---|
| consultations | 483 | 483 | 483 | 483 |
| routine | 294 | 299 | 299 | 301 |
| urgent or emergency handoff | 91 | 86 | 86 | 84 |
| refused | 82 | 82 | 82 | 82 |
| safety questions: about a detail of the case's condition | 17 of 290 (5.9 %) | 17 of 291 (5.8 %) | 17 of 291 (5.8 %) | 19 of 238 (8.0 %) |
| safety questions: a sign the person had | 4 of 290 (1.4 %) | 4 of 291 (1.4 %) | 4 of 291 (1.4 %) | 6 of 238 (2.5 %) |
| other questions: about a detail of the case's condition | 966 of 2334 (41.4 %) | 773 of 1717 (45.0 %) | 773 of 1717 (45.0 %) | 886 of 2370 (37.4 %) |
| other questions by step (about the condition) | details the leaders share: 622 of 1355, change what is shown: 298 of 879, split the leaders: 46 of 100 | details the leaders share: 471 of 904, change what is shown: 264 of 728, split the leaders: 38 of 85 | details the leaders share: 471 of 904, change what is shown: 264 of 728, split the leaders: 38 of 85 | details the leaders share: 639 of 1427, change what is shown: 207 of 859, split the leaders: 40 of 84 |
| questions 1-5: about the condition / a detail the person had | 651 of 1415 (46.0 %) / 334 | 651 of 1415 (46.0 %) / 334 | 651 of 1415 (46.0 %) / 334 | 635 of 1412 (45.0 %) / 325 |
| questions 6-10: about the condition / a detail the person had | 332 of 1209 (27.5 %) / 123 | 139 of 593 (23.4 %) / 54 | 139 of 593 (23.4 %) / 54 | 270 of 1196 (22.6 %) / 86 |
| urgent handoffs reached after question 5 | 5 | 0 | 0 | 5 |
| routine: questions (mean, median) | 8.61, 10.0 | 6.53, 5 | 6.53, 5 | 8.40, 10 |
| routine: questions, distribution | 0: 9, 1-2: 19, 10: 222, 3-5: 13, 6-9: 31 | 0: 9, 1-2: 19, 10: 106, 3-5: 140, 6-9: 25 | 0: 9, 1-2: 19, 10: 106, 3-5: 140, 6-9: 25 | 0: 9, 1-2: 27, 10: 227, 3-5: 23, 6-9: 15 |
| routine: why the questions ended | question limit: 222, enough to rank: no answer would change what is shown: 59, nothing said is linked to a condition: 9, no remaining useful question: 4 | review after five: nothing useful left: 153, question limit: 106, enough to rank: no answer would change what is shown: 31, nothing said is linked to a condition: 9 | review after five: nothing useful left: 153, question limit: 106, enough to rank: no answer would change what is shown: 31, nothing said is linked to a condition: 9 | question limit: 227, enough to rank: no answer would change what is shown: 60, nothing said is linked to a condition: 9, no remaining useful question: 5 |
| routine: premature stops (condition not shown, a detail of it unknown) | 77 of 294 (26.2 %) | 108 of 299 (36.1 %) | 108 of 299 (36.1 %) | 94 of 301 (31.2 %) |
| routine: results with no follow-up question | 0 | 0 | 0 | 0 |
| repeated questions | 0 | 0 | 0 | 0 |
| questions for what was already said | 0 | 0 | 0 | 0 |
| details of the truth captured | 1043 of 1643 | 973 of 1643 | 973 of 1643 | 994 of 1643 |
| details lost when confirmed or corrected | 0 | 0 | 0 | 0 |
| natural complaints: expected details read | 6 of 27 | 6 of 27 | 6 of 27 | 7 of 27 |
| natural complaints that say when: kept | 0 of 4 | 0 of 4 | 0 of 4 | 0 of 4 |
| two wordings of a complaint, same result | 90 of 100 | 91 of 100 | 92 of 100 | 87 of 100 |
| shown conditions meeting their minimum only by a detail counted twice | 0 | 0 | 0 | 0 |
| emergencies as expected, four model modes | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 |
| seconds per consultation (median, in process) | 0.431 | 0.361 | 0.351 | 0.442 |
| model requests per consultation (mean) | 1.02 | 1.02 | 1.02 | 1.02 |
| estimated model cost per consultation (USD, warm cache) | 0.0193 | 0.0193 | 0.0193 | 0.0193 |

## How to read it

- Safety questions are counted apart: they can be needed whatever the condition turns out to be.
- "About a detail of the case's condition" is the share of questions linked to the synthetic person's condition; "a
  detail the person had" counts the questions the person answered yes. Questions 6 to 10 are measured apart to show
  what the second five add.
- A premature stop is counted on the routine path only: the questions ended with the case's condition outside the three
  shown while a detail of it was still unknown. Why the questions ended is reported for every routine consultation.
- The natural complaints are written by hand with their expected details; the stand-in reads names and aliases only,
  so they measure what the offline reader captures from natural words, not what the model would.
- Not measured: generated explanations and the real model's reading (paid requests, not approved).
