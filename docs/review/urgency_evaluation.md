# Urgency evaluation: engineering results (milestone 1B)

> Written by `python -m evaluations.urgency` (decision E195) on the real serving bundle with stand-in models; nothing was sent anywhere. Engineering regression results only: no case is labelled by a clinician yet, and clinician-labelled safety performance will be reported apart. Expected outcomes follow the approved rules; cases marked for the clinician are pinned to today's reading.

- Time to the urgent message (in-process): median 62.5 ms, at most 240.3 ms.
- Emergencies shown without any model request: 122 of 134.

| Dimension / model | Cases | As expected | Missed escalation | Incorrect escalation | Wrong level | For the clinician | Recognised (pending vocabulary) | Not recognised yet |
|---|---|---|---|---|---|---|---|---|
| conversation continuity / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| historical context / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 |
| multiple symptoms / model available | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model available | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model malformed | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model timeout | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model unavailable | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 |
| person identification / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 |
| reviewed vocabulary (pending) / model available | 141 | 0 | 1 | 0 | 0 | 0 | 3 | 137 |
| reviewed vocabulary (pending) / model malformed | 141 | 0 | 1 | 0 | 0 | 0 | 3 | 137 |
| reviewed vocabulary (pending) / model timeout | 141 | 0 | 1 | 0 | 0 | 0 | 3 | 137 |
| reviewed vocabulary (pending) / model unavailable | 141 | 0 | 1 | 0 | 0 | 0 | 3 | 137 |
| standard wording / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| uncertainty / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 |

## Cases not as expected (4)

- reviewed vocabulary (pending), model available, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- reviewed vocabulary (pending), model unavailable, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- reviewed vocabulary (pending), model timeout, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- reviewed vocabulary (pending), model malformed, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
