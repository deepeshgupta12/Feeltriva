# Emergency discovery through questioning (E211)

The owner's audit of `f6964ce` (2026-12-29) replayed the 221 routine frozen consultations that reach the limit of ten
questions with up to fifteen (offline, in an isolated process): two reach an emergency. Reproduced here at ten and at
fifteen questions, through the harness and through the product's result path. The product's limit stays ten. Synthetic
cases; every finding needs clinical review; nothing here is active.

## The two consultations

| Frozen consultation | Said | The person's condition (synthetic) | At ten questions | At fifteen |
|---|---|---|---|---|
| 222 | "I have headache." | intracranial abscess: headache, seizures, feeling very low or losing touch with reality | routine, no condition | emergency at question 15 ("do you have seizures (fits)?") |
| 410 | "I have double vision." | myasthenia gravis: double vision, trouble speaking, slurring words, drooping eyelids, weakness | routine, no condition | emergency at question 13 ("are you slurring your words?") |

Both are permanent tests (`tests/unit/test_question_dependent_handoffs.py`): the emergency at fifteen is checked, and at ten
each is a strict expected failure, so that a change that finds them earlier is noticed.

**Why 222 misses it.** "Headache" is a detail of the meningitis rule, so the safety step asks that rule's signs first: seven
questions, among them two pairs the rule names as alternatives of one sign ("do you have a stiff neck?" and "does your neck
feel stiff or tight?"; "does light bother or hurt your eyes?" and "are you sensitive to light?"). Three questions are left
for the leading conditions; the seizure sign (another rule, not opened by a headache) comes at question 15.

**Why 410 misses it.** Nothing said opens a rule. The ten questions are the details most leading conditions share (eye
pain, dizziness, tiredness, eyesight, headache …); "do you feel weak?" (yes) comes at question 10, "slurring words" at 13.

## Repeated safety questions

In the 483 frozen consultations, 226 of the 290 safety questions (in 39 consultations) asked a sign after another sign of
a group of alternatives it shares had been answered (corrected in E212: the first count, 183, kept only one group per sign;
a sign can belong to several). The groups mix the same sign in other words ("passing out", "fainting",
"syncope"; "stiff neck", "stiff or tight neck") with different signs ("swollen lips", "swelling in the throat"; "chest
pain", "sharp chest pain"). Which pairs are the same sign is a clinician's decision: the 108 pairs actually asked one after
the other are put to the clinician, all pending (`safety_alternatives_review.md`; 62 before the correction). Nothing is merged; the rules are not
changed.

## Ways to find warning signs earlier, tried offline

All on the 483 frozen consultations and on 200 people with a complete history (`selection_experiments.md`,
`consultation_layers.md`); a lost urgent outcome rejects a variant.

| Variant | Urgent lost / gained | 222 and 410 within ten | Premature stops | Condition shown (routine) | Warning-sign questions outside the safety step |
|---|---|---|---|---|---|
| The product (E210) | — | 0 of 2 | 77 | 168 | 360 |
| A warning sign first among the leaders' shared details (signs-first) | 0 / 14 | **2 of 2** | 103 | 132 | 984 |
| One question per group of alternatives in the safety step (alternatives-once) | 0 / 2 | 0 of 2 | 69 | 174 | 407 |
| Two matching details enough (minimum-two) | **8** / 4 | 0 | 62 | 191 | 468 |
| A "no" does not take a condition out of the leaders (no-weighs-less) | **4** / 2 | 0 | 99 | 155 | 408 |
| Ties to the detail fewer conditions list (specificity) | **5** / 5 | 0 | 84 | 162 | 299 |

- **signs-first** is rejected for activation (the owner's decision, E212): on the 200 complete histories it loses an urgent
  handoff the product finds (case 24, df1c052be914fd0b, "I have bloated stomach."). On the 483 frozen cases it finds both and
  fourteen more urgent outcomes, at a cost: almost three times as many warning-sign
  questions, more premature stops, fewer conditions shown. A decision for the owner and a clinician (safety against the
  person's burden and the result), not an engineering default.
- **alternatives-once** is the only variant better on completion without losing an urgent outcome, but as measured it
  treats every group of alternatives as one sign, which it is not (the swollen lips and the throat). It could be used only
  for the pairs a clinician marks as the same sign.
- The other three are rejected.

## For clinical review (all pending; nothing active)

1. The 108 pairs of alternatives (`safety_alternatives_review.md`): same sign in other words, or a different sign?
2. Whether a warning sign the leading conditions list should be asked before their other shared details (signs-first), and
   at what cost in questions.
3. The 13 safety-question proposals of E209 (`safety_question_proposals.md`), and from these two consultations: whether
   "seizures" should be asked after a headache, and "slurring words" or "trouble speaking" after double vision, whatever the
   conditions. Engineering findings on synthetic people; many may rightly be declined.
