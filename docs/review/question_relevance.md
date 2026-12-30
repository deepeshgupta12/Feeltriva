# Question relevance: what was found, what was tried, what changed (E210)

The owner's audit of `cc8b383` (2026-12-29) asked to improve the consultation without risking an urgent outcome: complaint
relevance, missing details, questions that tell conditions apart, unnecessary intimate questions, semantically repeated
questions, the 100 routine consultations with no condition, the 77 premature stops (75 at the question limit), and reading
measured apart from question selection and from the classifier. Everything below is measured on the 483 frozen synthetic
consultations (`evaluations.consultation`, the same cases as the runs of E208 and E209), with stand-in models: engineering
measures, never diagnostic accuracy. Nothing was sent anywhere.

## 1. Why consultations end without the person's condition

| Finding (run of E209) | Measured |
|---|---|
| Premature stops (the condition not shown, a detail of it unknown) | 77 of 294 routine; 75 at the limit of ten questions, 2 with no useful question left |
| Their conditions | every one needs 3 matching details; median 12 linked details; the person has a median of 5, of which 2 are captured |
| Their questions | 10 asked, about 3 on the person's own condition, **0.4 "yes" answers on average** |
| The person's condition among the leading conditions (the conditions the questions are chosen for) | 57 of 77 before the first answer, 38 after it, 20 – 25 afterwards |
| Why it leaves the leaders | in all 521 later decisions where it is not a leader, it has as many matching details as the leaders and more "no" answers |
| Routine consultations with no condition shown | 100 of 294: 81 captured fewer details than the condition needs, 16 natural complaints (no condition), 3 whose details include two concepts shown in the same words (counted once by design, E200) |

A "no" to one listed detail weighs as much as a "yes": a condition with many listed details collects "no" answers and drops
out of the leaders, and the questions then serve the others. The ten questions are spent; the condition needs three of its
details known.

## 2. What was tried, and rejected

Each was run on all 483 frozen cases against the run of E209; a lost or lowered urgent outcome rejects it.

| Question selection tried (offline only) | Urgent lost | Premature stops | No condition | Own condition among the three shown |
|---|---|---|---|---|
| The product (E209) | — | 77 | 100 | 181 (169 routine, shown to the person; see the correction below) |
| Leaders by matching details only (a "no" weighs nothing) | **4** | 98 | 117 | 167 |
| Information gain over all conditions with a matching detail (a "no" weakens, a listed detail as likely as not) | **11** | 141 | 170 | 124 |
| Leaders that tolerate one more "no" | **2** | 83 | 102 | 176 |

All three lose urgent outcomes (16 of the 24 question-dependent handoffs are found by the step "details the leaders share",
the step all three change) and none reduces premature stops. Under a limit of ten questions, confirming the details most
leading conditions share is what gets a condition its three details; spreading the questions to tell conditions apart
leaves each with fewer. The selection of E209 was kept.

The limit itself is the owner's (ten questions, the review after five off): not changed.

## 3. What changed: intimate questions wait for a reason (E210)

An intimate question (genitals, sex, pregnancy and periods, urine and bladder, breasts, the anus and rectum: a list of words,
`engine._INTIMATE`) is not asked in the ordinary steps until the person has said something intimate, or about the lower belly,
pelvis, groin or stool (`engine._OPENS_INTIMATE`). Nothing is inferred about sex, pregnancy or whether a question applies.
A warning-sign question is never held back; an intimate detail every leading condition lists is still asked; when nothing
else is left the intimate question is asked. The two word lists are pending a reviewer.

| Measure (the 483 frozen cases) | E209 | E210 |
|---|---|---|
| Urgent or emergency outcomes lost or lowered | — | **0** (paired comparison passed on both paths) |
| Urgent or emergency handoffs | 91 | 92 (one more found) |
| The 24 handoffs found through a question | 24 | 24 kept (`test_question_dependent_handoffs`) |
| Intimate questions | 215 of 2,624 (8.2 %) | **145 of 2,617 (5.5 %)** |
| Intimate questions not about the case's condition | 125 | **68** |
| Consultations with an intimate question | 97 | **48** |
| Own condition among the three shown | 181 | 181 (one lost, one gained: below) |
| Of them, on the routine path, shown to the person (the owner's correction) | 169 | 168 |
| Premature stops | 77 of 294 | 77 of 293 |
| Details of the truth captured | 1,043 of 1,643 | 1,043 of 1,643 |
| Routine consultations with no condition | 100 | 100 |

The one consultation that lost its condition: "I have emotional symptoms", a synthetic person whose condition lists pain
when peeing and vaginal discharge; before, the 9th and 10th questions asked them by chance; now they wait, since nothing
intimate was said. The one that gained: "I have sharp pain in the belly", whose questions went to the belly and the back
instead of the bladder. Measured, not tuned away.

Demonstration in the running app (desktop and phone, an invented person on the local identity provider, the local stand-in
for the language model): "I have a skin rash." Before, the third question was "Do you have itching in your vagina?"; after,
"Do you have a sore or unusual patch on your skin?" ([before, desktop](../images/question_relevance/1-before-desktop-question-3.png),
[after, desktop](../images/question_relevance/2-after-desktop-question-3.png),
[before, phone](../images/question_relevance/3-before-phone-question-3.png),
[after, phone](../images/question_relevance/4-after-phone-question-3.png)). "I have lower abdominal pain." still gets the
intimate questions its complaint opens ([question 4](../images/question_relevance/5-after-lower-abdominal-pain-question-4.png)).

## 4. Questions asked again

Exact repeats: 0. In other words (three quarters of the words the same): 5, all one pair, "have the whites of your eyes turned
yellow?" and "are your eyes turning yellow?", two concepts that are not shown alike. They are not merged (a reviewer's
decision, E200); the pair is put to the reviewer.

## 5. Reading, apart from the questions and the classifier

| Layer | What measures it | Result |
|---|---|---|
| Reading what the person says, the offline stand-in | details named in the first message and read from it | everyday names 196 of 200, other words 199 of 200, one detail 100 of 100, the model unavailable (words only) 26 of 36, **natural complaints 6 of 27** |
| Reading, the real language model | `evaluations.language --online` | **not measured**: it sends text to Anthropic and costs money; it runs only on the owner's instruction |
| Question selection | the frozen consultations (`withheld`) | the table of section 3 |
| Ordering with the classifier | the same through the product's path (`withheld-integrated`) | the same outcomes; the classifier orders ties only (E171) |

The natural complaints show the limit: the stand-in reads the bundle's names and aliases, not free wording ("my stomach has
been burning", "it burns when I pee"). How the real model reads them is the measurement that would tell whether capture, the
cause of the premature stops, improves in the product; it waits for the owner's authorisation.

## Correction (the owner's audit of `f6964ce`, E211)

The figure 181 counted the condition among the three ranked internally in 12 (E209) and 13 (E210) urgent handoffs, where the
person is shown no shortlist. What the person is shown, on the routine path through the product's result path with the
classifier: **169 before, 168 after**. The conclusion of section 5 (premature stops can be improved only by better reading)
is withdrawn: in the 70 measurable premature stops every detail named in the first message was already read, and the 16
natural complaints show no condition even with all 27 expected details supplied (the owner's experiments, reproduced). See
`consultation_layers.md` and `selection_experiments.md` (E211).
