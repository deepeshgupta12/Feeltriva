# Ways of choosing the follow-up questions, tried offline (E211, E212)

Written by `uv run python -m evaluations.selection_experiments`. The 483 frozen synthetic consultations of the kept run `withheld`, each variant in its own process with the product's engine unchanged; stand-in models; nothing sent anywhere. A variant that loses an urgent or emergency outcome on either population (the 483 frozen consultations, the 200 complete histories) is rejected; runs that do not share their cases, bundle, classifier, mapping, code and settings with their baseline are refused. Engineering measures, never diagnostic accuracy.

| Measure | the product | alternatives-once | minimum-two | no-weighs-less | signs-first | specificity |
|---|---|---|---|---|---|---|
| urgent or emergency outcomes lost | 0 | 0 | 8 | 4 | 0 | 5 |
| urgent or emergency outcomes gained | 0 | 2 | 4 | 2 | 14 | 5 |
| the handoffs found through a question, kept | 25 of 25 | 25 of 25 | 17 of 25 | 21 of 25 | 25 of 25 | 20 of 25 |
| consultations 222 and 410 reach their emergency within ten | 0 | 0 | 0 | 0 | 2 | 0 |
| premature stops (routine) | 76 | 68 | 61 | 98 | 102 | 83 |
| the case's condition among the three shown (routine) | 169 | 175 | 192 | 156 | 133 | 163 |
| routine results with no condition | 99 | 92 | 62 | 117 | 116 | 102 |
| details captured | 1046 | 1073 | 982 | 1000 | 970 | 1047 |
| questions asked | 2617 | 2594 | 2682 | 2640 | 2522 | 2570 |
| warning-sign questions outside the safety step | 360 | 407 | 468 | 409 | 979 | 300 |
| intimate questions | 145 | 147 | 142 | 138 | 134 | 145 |
| complete histories: urgent lost / gained | 0 / 0 | 0 / 2 | 2 / 0 | 0 / 2 | 1 / 6 | 3 / 1 |
| passes the safety gate on both populations | — | yes | no | no | no | no |

- **signs-first**: Among the details the leaders share, or that split them, a warning sign of an urgency rule first.
- **specificity**: Among details the leaders share as widely, the one fewer conditions list first.
- **no-weighs-less**: Leading conditions by their matching details only: a "no" does not take a condition out of the leaders.
- **alternatives-once**: The safety step asks one detail of each group of alternatives a rule names ("stiff neck" or "stiff or tight neck");
- **minimum-two**: Two matching details are enough for a condition to be shown and to lead (the bundle says three).
