# Clinical review package: urgency screening and the clinical behaviour around it (P3)

> For a qualified clinician reviewing Feeltriva before any patient-facing use (E172). Prepared on 2026-12-23
> (decision E194). Every clinical decision in it is the clinician's; the engineering facts are stated as built and
> tested. Nothing here is approved by this document. The responsible clinician is to be confirmed by the owner; the
> doctor named earlier (D-C2) is not assumed to have accepted responsibility for the product or approved its behaviour.

## What to read with this package

- [`urgency_rules_final.md`](urgency_rules_final.md): the 20 rules in full, each with when it fires (every symptom
  name it reads), the exact words shown, its published basis (NHS website pages, Open Government Licence v3.0), the
  telephone numbers, what the rules do not cover, and what stays true after approval.
- [`product_walkthrough.md`](product_walkthrough.md): the product as it runs, with screenshots of the urgent messages.
- [`../INTENDED_USE.md`](../INTENDED_USE.md): who the product is for, and who is excluded.

## The rules at a glance

| No. | Rule | Level | Checked | Words the app recognises that fire it (as tested) |
|---|---|---|---|---|
| 1 | Chest pain with signs of a heart attack | emergency | first (order 10) | "chest pain with a feeling of pressure" |
| 2 | Severe breathing difficulty | emergency | first (order 11) | "feeling like you are choking or suffocating" |
| 3 | Signs of a stroke | emergency | first (order 12) | "drooping of the face" |
| 4 | Seizure (fit) | emergency | first (order 13) | "seizures (fits)" |
| 5 | Loss of consciousness with other warning signs | emergency | first (order 14) | "being in a coma" |
| 6 | Bleeding that is heavy or will not stop | emergency | first (order 15) | "bleeding too much" |
| 7 | Vomiting blood with other warning signs | emergency | first (order 16) | "vomiting blood; feeling confused" |
| 8 | Coughing up blood with other warning signs | emergency | first (order 17) | "coughing up blood; shortness of breath" |
| 9 | Signs of a severe allergic reaction | emergency | first (order 18) | "swollen lips" |
| 10 | Thoughts of suicide or self-harm | emergency | first (order 19) | "thoughts of ending your own life" |
| 11 | Stiff neck or headache with signs of a serious infection | emergency | first (order 20) | "stiff neck; light bothering or hurting the eyes" |
| 12 | Bleeding in pregnancy with fainting or dizziness | emergency | first (order 21) | "spotting or bleeding during pregnancy; passing out" |
| 13 | Chest pain or chest tightness | urgent | after the emergency rules (order 100) | "chest pain" |
| 14 | Breathing difficulty | urgent | after the emergency rules (order 101) | "shortness of breath" |
| 15 | Fainting or loss of consciousness | urgent | after the emergency rules (order 102) | "passing out" |
| 16 | Vomiting blood | urgent | after the emergency rules (order 103) | "vomiting blood" |
| 17 | Coughing up blood | urgent | after the emergency rules (order 104) | "coughing up blood" |
| 18 | Black stools, bloody diarrhoea or bleeding in the gut | urgent | after the emergency rules (order 105) | "black, sticky, tar-like stools" |
| 19 | Confusion | urgent | after the emergency rules (order 106) | "feeling confused" |
| 20 | Bleeding or spotting in pregnancy | urgent | after the emergency rules (order 107) | "spotting or bleeding during pregnancy" |

"Checked" is the order in which the rules are tried: the 12 emergency rules first, then the 8 urgent ones; the first that
fires decides the message. The examples are the words used in the automated tests, which pass for all 20 rules both with
the language model available and with it unavailable.

## How screening behaves (as built)

- **When it runs.** On the first message, on every later message, on every answer and on every correction, before any
  possible explanation is looked for. An urgent message pauses routine questions; the person can still correct details.
- **What it reads.** What the person has said is present. A symptom not asked about is unknown, neither present nor
  absent. No rule uses severity, duration, speed of change or a number.
- **Two readers of free text.** A word matcher, which needs no outside service, reads every message and every free-text
  answer first; the language model (Claude) reads the message too and may add details. A detail either finds as present
  counts as present until the person confirms or corrects it.
- **Outage and fallback (new, BUG-077).** If what the words alone say meets an emergency rule, its message is shown at
  once without waiting for the language model. If the model then fails, or fails in a timeout, a rate limit, a refusal
  or a malformed answer, the matcher's findings are still screened: an urgent finding is stored and shown, an urgent
  conversation stays urgent, and the person is told the message was read by its words only. Only a message in which
  nothing urgent is found is refused, with "nothing was saved" and the terms' own safety sentence: "If you think you may
  be seriously ill or in danger, do not wait for this check: contact a doctor or your local emergency service now."
- **Corrections.** "I don't have this" or "I'm not sure" on a detail re-runs screening at once; the message shown follows
  the details as they now stand (walkthrough: removing chest pain changed the heart-attack message to the urgent
  breathlessness message).
- **Denied and uncertain words.** "I don't have …" and "I'm not sure if I have …" are not counted as present by the word
  matcher, so they fire nothing on their own.
- **Several signs at once.** The rule checked first (emergency before urgent) decides the message.
- **Failure of the parts after screening.** If the classifier, the evidence or the explanations fail, no result is shown
  ("no assessment could be made"); a result never looks reassuring because a part failed. With a warning sign, those parts
  are never asked.

## Decisions for the clinician

1. **The 20 rules**: approve, amend or reject each, and the set. They were drafted by an engineering assistant from NHS
   pages and approved by the owner without a clinical review.
2. **Emergency or urgent**: is each rule at the right level?
3. **Uncertain warning signs** ("I'm not sure if …"): should an uncertain sign escalate, ask a question, or neither?
   Today it fires nothing.
4. **A correction after an emergency message**: should an emergency message, once shown, stay visible after the person
   removes the sign? Today it follows the corrected details.
5. **Reading by words alone during an outage**: is escalation on a word match acceptable, knowing it can over-escalate
   (a word used in another sense) and miss signs said in other words?
6. **Signs about someone else** ("my father has chest pain"): the product is for people describing themselves; how
   should such a sentence be treated?
7. **Severity, duration and speed of change**: the rules use none. Which signs need them (sudden severe headache,
   worsening breathlessness), and with what wording? Thresholds are the clinician's to set; none has been invented.
8. **Age**: the rules apply at every adult age; under 18 is excluded from routine assessment (intended use). Are any
   rules age-dependent?
9. **Pregnancy**: excluded from routine assessment pending this review. Rules 12 and 20 concern bleeding in pregnancy.
   What should an excluded pregnant person see, beyond the emergency guidance that stays available?
10. **Mental health**: rule 10 shows an emergency message with 112 and Tele MANAS 14416. Is the wording right, and should
    other mental-health signs be covered?
11. **Missing warning-sign categories**: one-sided weakness, sudden loss of vision, a non-fading rash and other sepsis
    signs, choking, serious injury, burns, poisoning or overdose (see "What these rules do not cover"). Which must exist
    before a pilot?
12. **"No warning sign found"**: today a result without an urgent finding says "Urgency not assessed … does not mean low
    urgency". What should it say?
13. **Adaptation to India**: the wording comes from English (NHS) advice; is it right for India, and should the ambulance
    number 108 appear?

## Representative test cases

| Case | Expected | Covered by |
|---|---|---|
| Each rule's words, model available | The rule's message, or a rule checked earlier | `tests/api/test_urgency_stands_alone.py` (20 rules) |
| Each rule's words, model unavailable (stored names and everyday words) | The same | `tests/api/test_urgency_without_model.py` (20 rules) |
| Model timeout, unreachable, rate limited, refusal, malformed answer, with a warning sign | Urgent message stored and shown | `tests/api/test_urgency_without_model.py` |
| Model finds nothing, with a warning sign | Urgent message | both files |
| Warning sign added in a later message, model down | Conversation stays or becomes urgent | `tests/api/test_urgency_without_model.py`; walkthrough case D |
| Warning sign written in a free-text answer, model up or down | Urgent message | `tests/api/test_urgency_without_model.py` |
| "I don't have …", "I'm not sure if I have …", model down | Refused, nothing saved, safety sentence | `tests/api/test_urgency_without_model.py` |
| A correction removing the sign | Screened again | `tests/api/test_urgency_without_model.py`; walkthrough case B |
| Two rules' signs at once | The emergency rule's message | `tests/api/test_urgency_without_model.py` |
| The same over MCP | The same results and refusals | `tests/mcp/test_mcp_urgency_without_model.py` |
| Real cases labelled by a clinician | — | not yet: no clinician-labelled case set exists (M6.2) |

## How approval, rejection and amendment work

- Each rule and the rule set are decided in the review workspace ("Urgency rules"), saved under the reviewer's name with
  a note and the time; an approval is for the rule file with its fingerprint (SHA-256), so any change needs a new
  approval.
- An amended rule is a new rule file: it is checked against the symptom vocabulary, stored pending, decided again, and
  published as a new numbered release; the previous release can be restored (rollback).
- A rejected rule is not served. Clinical mode starts only on a current, approved release.
- The clinician's decisions on the 13 points above are recorded in the decision register beside the rules they change.
