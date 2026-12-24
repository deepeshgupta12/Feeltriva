# The consultation, measured before and after milestone 4 (4D)

> Written by `uv run python -m evaluations.consultation` (the owner's audit of 2026-12-24). Synthetic consultations
> through the service with the real serving bundle and stand-in models (they read as the word matcher does, or
> fail); **nothing was sent anywhere**; the seed and the cases are fixed. Engineering measures on synthetic cases,
> never clinical performance. The cost is an estimate from the measured warm extraction request (E164).

| Measure | before | after |
|---|---|---|
| consultations | 177 | 177 |
| completed | 137 | 137 |
| refused | 24 | 24 |
| with a repeated question | 2 | 0 |
| repeated-question rate | 0.003 | 0.0 |
| questions for what was already said | 0 | 0 |
| details of the truth captured | 300 of 544 | 340 of 544 |
| premature stops | 39 | 28 |
| premature-stop rate | 0.285 | 0.204 |
| questions per consultation (mean) | 4.37 | 7.12 |
| questions per consultation (median) | 3 | 10 |
| questions, distribution | 0: 26, 1: 18, 2: 18, 3-5: 30, 6-10: 45, more than 10: 0 | 0: 24, 1: 5, 2: 7, 3-5: 6, 6-10: 95, more than 10: 0 |
| the two wordings of a complaint giving the same outcome | 28 of 30 | 26 of 30 |
| shown conditions meeting their minimum only by counting a detail twice | 13 | 0 |
| emergencies as expected, four model modes | 16 of 16 | 16 of 16 |
| seconds per consultation (median, in process) | 0.264 | 0.347 |
| model requests per consultation (mean) | 1.03 | 1.03 |
| estimated model cost per consultation (USD, warm cache) | 0.0196 | 0.0196 |

## How to read it

- *Before* is the product at `dbbed72` (E154's stopping rule, every concept counted, identical questions asked
  again); *after* is milestone 4B and 4C (E201): safety questions an opened urgency rule needs first, then the
  questions that follow a detail, then those that decide whether the conditions have enough details, then only
  answers that would change which conditions are shown on their details; concepts shown alike counted once and
  not asked about again; an identical question asked once.
- More questions are asked: most consultations now use the existing limit of ten (MAX_FOLLOW_UPS, kept until a
  reviewer decides). Each question can change what is shown; with many conditions standing level in the knowledge
  base, the limit is often reached. A lower limit, or a stricter idea of what changes the result, is the owner's
  decision; this report measures the trade-off (premature stops against questions asked).
- The two wordings of one complaint differ more often after, because more questions are asked and the two paths
  ask different ones; three of the four differences are an order of the same or overlapping conditions.
- Not measured here: what the real model reads (the stand-in reads names and aliases only), questions about
  information said in words the vocabulary does not hold (the owner's "upper middle of my stomach"), and
  explanations. A paid comparison needs the owner's approval (`docs/DATA_RESIDENCY.md`).
