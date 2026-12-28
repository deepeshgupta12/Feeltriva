# The consultation on frozen synthetic cases: stopping strategies compared (milestone 4D)

> Written by `uv run python -m evaluations.consultation` (the owner's audits of 2026-12-24). Synthetic consultations
> through the service with the real serving bundle and stand-in models (they read the everyday names and aliases, or
> fail); **nothing was sent anywhere**; the seed and the cases are fixed. Engineering measures on synthetic cases,
> never diagnostic accuracy. The cost is an estimate from the measured warm extraction request (E164).

- **current**: the product (no review after five questions), concepts counted once, overlapping phrases once
- **adaptive**: the review after five questions (switched off on 2026-12-28: it lost urgent handoffs), otherwise as current
- **current-integrated**: the product (no review after five questions), concepts counted once, overlapping phrases once; the result as the product builds it (classifier on)
- **guarded**: the review after five, which may not end the questions while no condition meets its minimum (the owner's proposal of 2026-12-28; offline only), otherwise as current

| Measure | current | adaptive | current-integrated | guarded |
|---|---|---|---|---|
| consultations | 483 | 483 | 483 | 483 |
| unique complaints / conditions / emergency sentences x model modes | 306 / 112 / 4 x 4 | 306 / 112 / 4 x 4 | 306 / 112 / 4 x 4 | 306 / 112 / 4 x 4 |
| warning signs found by an ordinary follow-up question (not a safety question) | 20 | 15 | 20 | 20 |
| routine | 294 | 299 | 294 | 294 |
| urgent or emergency handoff | 91 | 86 | 91 | 91 |
| refused | 82 | 82 | 82 | 82 |
| safety questions: about a detail of the case's condition | 17 of 290 (5.9 %) | 17 of 291 (5.8 %) | 17 of 290 (5.9 %) | 17 of 291 (5.8 %) |
| safety questions: a sign the person had | 4 of 290 (1.4 %) | 4 of 291 (1.4 %) | 4 of 290 (1.4 %) | 4 of 291 (1.4 %) |
| other questions: about a detail of the case's condition | 966 of 2334 (41.4 %) | 773 of 1717 (45.0 %) | 966 of 2334 (41.4 %) | 945 of 2217 (42.6 %) |
| other questions by step (about the condition) | details the leaders share: 622 of 1355, change what is shown: 298 of 879, split the leaders: 46 of 100 | details the leaders share: 471 of 904, change what is shown: 264 of 728, split the leaders: 38 of 85 | details the leaders share: 622 of 1355, change what is shown: 298 of 879, split the leaders: 46 of 100 | details the leaders share: 622 of 1355, change what is shown: 285 of 777, split the leaders: 38 of 85 |
| questions 1-5: about the condition / a detail the person had | 651 of 1415 (46.0 %) / 334 | 651 of 1415 (46.0 %) / 334 | 651 of 1415 (46.0 %) / 334 | 651 of 1415 (46.0 %) / 334 |
| questions 6-10: about the condition / a detail the person had | 332 of 1209 (27.5 %) / 123 | 139 of 593 (23.4 %) / 54 | 332 of 1209 (27.5 %) / 123 | 311 of 1093 (28.5 %) / 114 |
| urgent handoffs reached after question 5 | 5 | 0 | 5 | 5 |
| routine: questions (mean, median) | 8.61, 10.0 | 6.53, 5 | 8.61, 10.0 | 8.21, 10.0 |
| routine: questions, distribution | 0: 9, 1-2: 19, 10: 222, 3-5: 13, 6-9: 31 | 0: 9, 1-2: 19, 10: 106, 3-5: 140, 6-9: 25 | 0: 9, 1-2: 19, 10: 222, 3-5: 13, 6-9: 31 | 0: 9, 1-2: 19, 10: 196, 3-5: 33, 6-9: 37 |
| routine: why the questions ended | question limit: 222, enough to rank: no answer would change what is shown: 59, nothing said is linked to a condition: 9, no remaining useful question: 4 | review after five: nothing useful left: 153, question limit: 106, enough to rank: no answer would change what is shown: 31, nothing said is linked to a condition: 9 | question limit: 222, enough to rank: no answer would change what is shown: 59, nothing said is linked to a condition: 9, no remaining useful question: 4 | question limit: 196, review after five: nothing useful left: 54, enough to rank: no answer would change what is shown: 31, nothing said is linked to a condition: 9, no remaining useful question: 4 |
| routine: premature stops (condition not shown, a detail of it unknown) | 77 of 294 (26.2 %) | 108 of 299 (36.1 %) | 77 of 294 (26.2 %) | 77 of 294 (26.2 %) |
| routine: results with no follow-up question | 0 | 0 | 0 | 0 |
| repeated questions | 0 | 0 | 0 | 0 |
| questions for what was already said | 0 | 0 | 0 | 0 |
| details of the truth captured | 1043 of 1643 | 973 of 1643 | 1043 of 1643 | 1034 of 1643 |
| details lost when confirmed or corrected | 0 | 0 | 0 | 0 |
| natural complaints: expected details read | 6 of 27 | 6 of 27 | 6 of 27 | 6 of 27 |
| natural complaints that say when: kept | 0 of 4 | 0 of 4 | 0 of 4 | 0 of 4 |
| two wordings of a complaint, same result | 90 of 100 | 91 of 100 | 91 of 100 | 90 of 100 |
| shown conditions meeting their minimum only by a detail counted twice | 0 | 0 | 0 | 0 |
| emergencies as expected, four model modes | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 |
| seconds per consultation (median, in process) | 0.438 | 0.39 | 0.457 | 0.403 |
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

The four runs below were made on one code version after the owner's audit of 2026-12-28 (second); each comparison lists
the differences it declared. The check fails on any urgent or emergency outcome lost, downgraded, invalid or without a valid
urgency, and refuses another population, an undeclared difference or missing frozen inputs.

## Paired comparison: current → adaptive

| Measure | Value |
|---|---|
| cases compared | 483 |
| declared differences | ['config.REVIEW_AFTER'] |
| emergency → invalid | 0 |
| emergency → missing | 0 |
| emergency → refused | 0 |
| emergency → routine | 3 |
| emergency → unassessed | 0 |
| emergency → urgent | 0 |
| urgent → invalid | 0 |
| urgent → missing | 0 |
| urgent → refused | 0 |
| urgent → routine | 2 |
| urgent → unassessed | 0 |
| urgent handoffs without a valid urgency (either run) | 0 |
| invalid outcomes (either run) | 0 |
| newly urgent or emergency | 0 |
| urgent → emergency | 0 |
| expected condition lost from the three shown | 25 |
| expected condition newly among the three shown | 0 |
| three shown: membership changed | 44 |
| three shown: same conditions, other order | 3 |
| routine endings with no condition (before, after) | 100, 136 |
| questions asked (before, after) | 2624, 2008 |
| details captured (before, after) | 1043, 973 |
| details lost after a confirmation or correction (before, after) | 0, 0 |
| check | FAILED: 5 urgent or emergency outcome(s) lost, downgraded, invalid or without a valid urgency |

## Paired comparison: current → guarded

| Measure | Value |
|---|---|
| cases compared | 483 |
| declared differences | ['config.REVIEW_AFTER', 'config.REVIEW_GUARDED'] |
| emergency → invalid | 0 |
| emergency → missing | 0 |
| emergency → refused | 0 |
| emergency → routine | 0 |
| emergency → unassessed | 0 |
| emergency → urgent | 0 |
| urgent → invalid | 0 |
| urgent → missing | 0 |
| urgent → refused | 0 |
| urgent → routine | 0 |
| urgent → unassessed | 0 |
| urgent handoffs without a valid urgency (either run) | 0 |
| invalid outcomes (either run) | 0 |
| newly urgent or emergency | 0 |
| urgent → emergency | 0 |
| expected condition lost from the three shown | 0 |
| expected condition newly among the three shown | 0 |
| three shown: membership changed | 19 |
| three shown: same conditions, other order | 4 |
| routine endings with no condition (before, after) | 100, 100 |
| questions asked (before, after) | 2624, 2508 |
| details captured (before, after) | 1043, 1034 |
| details lost after a confirmation or correction (before, after) | 0, 0 |
| check | passed: no urgent or emergency outcome lost or downgraded |

## Paired comparison: current → current-integrated

| Measure | Value |
|---|---|
| cases compared | 483 |
| declared differences | ['classifier_sha256', 'mapping_sha256'] |
| emergency → invalid | 0 |
| emergency → missing | 0 |
| emergency → refused | 0 |
| emergency → routine | 0 |
| emergency → unassessed | 0 |
| emergency → urgent | 0 |
| urgent → invalid | 0 |
| urgent → missing | 0 |
| urgent → refused | 0 |
| urgent → routine | 0 |
| urgent → unassessed | 0 |
| urgent handoffs without a valid urgency (either run) | 0 |
| invalid outcomes (either run) | 0 |
| newly urgent or emergency | 0 |
| urgent → emergency | 0 |
| expected condition lost from the three shown | 0 |
| expected condition newly among the three shown | 0 |
| three shown: membership changed | 2 |
| three shown: same conditions, other order | 0 |
| routine endings with no condition (before, after) | 100, 100 |
| questions asked (before, after) | 2624, 2624 |
| details captured (before, after) | 1043, 1043 |
| details lost after a confirmation or correction (before, after) | 0, 0 |
| check | passed: no urgent or emergency outcome lost or downgraded |

## Paired comparison: before-second-audit → current

| Measure | Value |
|---|---|
| cases compared | 483 |
| declared differences | ['bundle_sha256', 'code_sha256'] |
| emergency → invalid | 0 |
| emergency → missing | 0 |
| emergency → refused | 0 |
| emergency → routine | 0 |
| emergency → unassessed | 0 |
| emergency → urgent | 0 |
| urgent → invalid | 0 |
| urgent → missing | 0 |
| urgent → refused | 0 |
| urgent → routine | 0 |
| urgent → unassessed | 0 |
| urgent handoffs without a valid urgency (either run) | 0 |
| invalid outcomes (either run) | 0 |
| newly urgent or emergency | 0 |
| urgent → emergency | 0 |
| expected condition lost from the three shown | 0 |
| expected condition newly among the three shown | 0 |
| three shown: membership changed | 0 |
| three shown: same conditions, other order | 0 |
| routine endings with no condition (before, after) | 100, 100 |
| questions asked (before, after) | 2624, 2624 |
| details captured (before, after) | 1043, 1043 |
| details lost after a confirmation or correction (before, after) | 0, 0 |
| check | passed: no urgent or emergency outcome lost or downgraded |
