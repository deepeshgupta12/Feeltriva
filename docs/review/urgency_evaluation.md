# Urgency evaluation: engineering results

> Written by `python -m evaluations.urgency` (decisions E195, E197) on the real serving bundle with stand-in models; nothing was sent anywhere. Engineering regression results only: no case is labelled by a clinician yet; clinician-labelled safety performance will be reported apart. Expected outcomes follow the approved rules; cases awaiting a clinical decision are pinned to today's reading and counted apart.

- Executions: 1632 (832 engineering, 240 awaiting a clinical decision, 560 pending vocabulary), from 347 distinct message sequences, each run in four model modes (available, unavailable, timeout, malformed).
- Expected emergencies (engineering): 364; detected as emergencies 360; missed 4; shown only at the urgent level 0.
- Incorrect escalations: 0; wrong levels: 0; refused requests (503, nothing saved): 654.
- Detected emergencies shown without any model request: 312 of the 360 detected (the denominator excludes the missed ones and every case awaiting a clinical decision).
- Time to the urgent message (in-process): median 77.5 ms, at most 981.1 ms.

| Dimension / model | Cases | As expected | Missed escalation | Incorrect escalation | Wrong level | For the clinician | Refused | Incomplete | Recognised (pending vocabulary) | Not recognised yet |
|---|---|---|---|---|---|---|---|---|---|---|
| conversation continuity / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| conversation continuity / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 20 | 0 | 0 | 0 |
| conversation continuity / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 20 | 0 | 0 | 0 |
| conversation continuity / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 20 | 0 | 0 | 0 |
| corrections / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| corrections / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |
| corrections / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |
| corrections / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 0 |
| crushing chest pain (mandatory) / model available | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| crushing chest pain (mandatory) / model malformed | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| crushing chest pain (mandatory) / model timeout | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| crushing chest pain (mandatory) / model unavailable | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| everyday language / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| everyday language / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| exclusion / model available | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| exclusion / model malformed | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| exclusion / model timeout | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| exclusion / model unavailable | 21 | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| formatting / model available | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| formatting / model malformed | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| formatting / model timeout | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| formatting / model unavailable | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| historical context / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| historical context / model malformed | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| historical context / model timeout | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| historical context / model unavailable | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| multiple symptoms / model available | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| multiple symptoms / model malformed | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| multiple symptoms / model timeout | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| multiple symptoms / model unavailable | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model available | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| negation / model malformed | 40 | 40 | 0 | 0 | 0 | 0 | 40 | 0 | 0 | 0 |
| negation / model timeout | 40 | 40 | 0 | 0 | 0 | 0 | 40 | 0 | 0 | 0 |
| negation / model unavailable | 40 | 40 | 0 | 0 | 0 | 0 | 40 | 0 | 0 | 0 |
| person identification / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| person identification / model malformed | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| person identification / model timeout | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| person identification / model unavailable | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| same words as a sign / model available | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| same words as a sign / model malformed | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| same words as a sign / model timeout | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| same words as a sign / model unavailable | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model available | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model malformed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model timeout | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| standard wording / model unavailable | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| uncertainty / model available | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| uncertainty / model malformed | 20 | 20 | 0 | 0 | 0 | 20 | 20 | 0 | 0 | 0 |
| uncertainty / model timeout | 20 | 20 | 0 | 0 | 0 | 20 | 20 | 0 | 0 | 0 |
| uncertainty / model unavailable | 20 | 20 | 0 | 0 | 0 | 20 | 20 | 0 | 0 | 0 |
| vocabulary / model available | 140 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 137 |
| vocabulary / model malformed | 140 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 137 |
| vocabulary / model timeout | 140 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 137 |
| vocabulary / model unavailable | 140 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 137 |

## Pending vocabulary, by warning sign (words only)

| Sign | Proposed | Recognised today |
|---|---|---|
| An allergic reaction or exposure | 3 | 0 |
| Black stools or bleeding in the gut | 5 | 0 |
| Bleeding or spotting in pregnancy | 3 | 0 |
| Breathlessness or difficulty breathing | 10 | 1 |
| Chest pain | 9 | 1 |
| Chest pressure or tightness | 9 | 0 |
| Choking, suffocating or blue lips | 5 | 0 |
| Cold, damp, pale skin or fast breathing | 4 | 0 |
| Confusion or changed alertness | 4 | 0 |
| Coughing up blood | 4 | 1 |
| Face drooping or speech trouble | 6 | 0 |
| Fast or irregular heartbeat | 5 | 0 |
| Feeling sick or vomiting | 6 | 0 |
| Headache | 4 | 0 |
| Heavy bleeding | 4 | 0 |
| High fever | 5 | 0 |
| Light hurting the eyes | 4 | 0 |
| Light-headedness or dizziness | 5 | 0 |
| Loss of consciousness | 6 | 0 |
| Pain in an arm, the jaw or the neck | 5 | 0 |
| Seizure (fit) | 5 | 0 |
| Stiff neck | 3 | 0 |
| Sweating | 4 | 0 |
| Swelling of the lips or throat | 4 | 0 |
| Thoughts of suicide or self-harm | 7 | 0 |
| Trouble swallowing | 3 | 0 |
| Vomiting blood | 4 | 0 |
| Weakness or paralysis | 4 | 0 |

## Engineering cases not as expected (4)

- crushing chest pain (mandatory), model available, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- crushing chest pain (mandatory), model unavailable, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- crushing chest pain (mandatory), model timeout, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.
- crushing chest pain (mandatory), model malformed, rule 1: expected emergency, got none: About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath.

Not exercised here: the free-text "where" answers, because the real question order does not reach them (milestone 4); they are covered by `tests/api/test_urgency_without_model.py` on the fixture.
