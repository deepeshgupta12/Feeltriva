# Clinical review package: urgency screening and the clinical behaviour around it (P3)

> For a qualified clinician reviewing Feeltriva before any patient-facing use (E172). Prepared on 2026-12-23
> (decisions E194 and E195; updated in milestone 1B). Every clinical decision in it is the clinician's; the engineering facts are stated as built and
> tested. Nothing here is approved by this document. The responsible clinician is to be confirmed by the owner; the
> doctor named earlier (D-C2) is not assumed to have accepted responsibility for the product or approved its behaviour.

## What to read with this package

- [`urgency_rules_final.md`](urgency_rules_final.md): the 20 rules in full, each with when it fires (every symptom
  name it reads), the exact words shown, its published basis (NHS website pages, Open Government Licence v3.0), the
  telephone numbers, what the rules do not cover, and what stays true after approval.
- [`product_walkthrough.md`](product_walkthrough.md): the product as it runs, with screenshots of the urgent messages.
- [`../INTENDED_USE.md`](../INTENDED_USE.md): who the product is for, and who is excluded.
- [`urgency_vocabulary.md`](urgency_vocabulary.md): the proposed everyday expressions for every warning sign.
- [`urgency_evaluation.md`](urgency_evaluation.md): the engineering results of the urgency evaluation suite.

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

## Two readers: deterministic screening and model-assisted screening

| | Deterministic (word matcher) | Model-assisted (Claude) |
|---|---|---|
| What it reads | The words the vocabulary holds, as whole words, after normalising characters | The meaning of the message, against the same vocabulary |
| When | Every message and every free-text answer, first | Every message unless the words alone already meet an emergency rule |
| Without an outside service | Yes | No |
| Known misses | Wording outside the vocabulary ("crushing pain in the middle of my chest", "short of breath") | When unavailable, nothing |
| What the person is told | "What you just wrote was read by matching its words only … Some details may be missing" when only it read the message | Nothing extra |

Recognised today without the model: every rule's own symptom names and their everyday names (`urgency_evaluation.md`:
all 20 rules, available and unavailable). Not recognised without the model: 129 of the 140 everyday expressions
proposed in [`urgency_vocabulary.md`](urgency_vocabulary.md), and the walkthrough's crushing-chest-pain wording (a
mandatory regression case, expected to fail until the vocabulary is approved).

## Defects found by the owner's independent verification, and their state

| Defect | Example | State |
|---|---|---|
| A "where" answer with a warning sign but no recognised place was refused before screening | "I have chest pain and sweating" in "Where is the pain?" | Fixed (E195): free-text answers are screened first; an emergency skips the place reading |
| A curly apostrophe changed the outcome | "I don’t have chest pain and sweating" | Fixed (E195): characters normalised before matching |
| A denial ran past "but" | "I have no fever but I have chest pain and sweating" | Fixed (E195): a denial stops at a turn word as at a comma |

## How negation, conflicts, the past and corrections are read today

- "I don't have chest pain and sweating": both denied; nothing fires.
- "I have no fever but I have chest pain and sweating": fever denied, chest pain and sweating present; emergency.
- "I have chest pain but I am not sweating": chest pain present, sweating denied; the urgent chest-pain message.
- "I'm not sure if I have chest pain": uncertain; nothing fires (decision U3).
- "My father has chest pain and sweating": read as present; emergency (decision U6).
- "I had chest pain yesterday but I do not have it now": chest pain read as present ("it" is not resolved); urgent
  (decision U14).
- A detail the person later marks "I don't have this": screened again at once; an earlier emergency message is not kept
  (decision U4).

## Decisions for the clinician (structured review form)

For each decision: **Approve** the current behaviour, **Amend** (say how), or **Reject** (say what instead), with a
rationale. The completed form is recorded in the decision register under the reviewer's name and date; nothing here is
approved by the engineering team or by the owner on the clinician's behalf.

| No. | Question | Current behaviour | Decision (approve / amend / reject) | Rationale | Reviewer, date |
|---|---|---|---|---|---|
| U1 | Are the 20 rules right (each, and the set)? | Drafted from NHS pages; approved by the owner without clinical review | | | |
| U2 | Is each rule at the right level (emergency or urgent)? | 12 emergency, 8 urgent | | | |
| U3 | Should an uncertain sign ("I'm not sure if …") escalate, ask, or neither? | Neither | | | |
| U4 | Should an emergency message stay after the sign is removed? | No: it follows the corrected details | | | |
| U5 | Is escalation on a word match alone acceptable during an outage? | Yes | | | |
| U6 | How should a sign about someone else be treated? | As the person's own | | | |
| U7 | Which signs need severity, duration or speed of change, and with what wording? | None used; no threshold invented | | | |
| U8 | Are any rules age-dependent? | No; under 18 excluded from routine assessment | | | |
| U9 | What should an excluded pregnant person see? | Excluded from routine assessment; emergency guidance kept | | | |
| U10 | Is the mental-health wording (112, Tele MANAS 14416) right; should more be covered? | Rule 10 only | | | |
| U11 | Which missing warning-sign categories must exist before a pilot? | See "What these rules do not cover" | | | |
| U12 | What should a result without an urgent finding say? | "Urgency not assessed … does not mean low urgency" | | | |
| U13 | Is the wording right for India; should 108 appear? | NHS-based wording; 112 and 14416 | | | |
| U14 | Should a sign described as past ("I had … but not now") escalate? | Yes, read as present | | | |
| U15 | The 140 proposed everyday expressions (`urgency_vocabulary.md`): approve, amend or reject each | All pending, none active | | | |
| U16 | The four concepts shown in the same words as a sign (trouble speaking; trouble swallowing; sensitivity to light): are they the sign? (`concept_consistency.md`) | Screened as the sign since E200 (shown alike to the person); stored rules unchanged | | | |
| U17 | The 58 pairs that may mean the same and differ in urgency coverage (for example "a cough" and "coughing up blood"): which, if any, should a rule also name? | Listed only; none screened alike | | | |
| U18 | Safety questions first (E201): when a detail of an urgency rule is said, the rule's other unknown details are asked before anything else. Is that the right order, and should any rule not prompt questions? | Asked first, within the limit of ten questions | | | |
| U19 | The details that open the detailed questions (pain, skin, swelling) are never asked: ask them in the source's words, or open the questions from the pain, skin or swelling the person reports? | Neither; proposed only | | | |
| U20 | When chest pain alone makes a conversation urgent ("see a doctor today"), the routine questions pause, so the details that would make it an emergency (breathlessness, sweating, pressure, spreading pain) are not asked; the urgent message tells the person to call 112 if any of them appear. Should those details still be asked after an urgent message, and how? (the owner's audit of 2026-12-24) | Not asked; the immediate guidance stays | | | |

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
| The owner's seven sentences (apostrophes, "but", someone else, the past) | As listed above | `tests/unit/test_word_matcher.py`, `tests/api/test_urgency_without_model.py` |
| A warning sign in a "where" answer naming no place | Urgent message, the answer not stored | `tests/api/test_urgency_without_model.py` |
| The whole suite by dimension and model mode | Counts, misses, timings, model requests | `python -m evaluations.urgency` → `urgency_evaluation.md` |
| Real cases labelled by a clinician | — | not yet: no clinician-labelled case set exists (M6.2) |

## How approval, rejection and amendment work

- Each rule and the rule set are decided in the review workspace ("Urgency rules"), saved under the reviewer's name with
  a note and the time; an approval is for the rule file with its fingerprint (SHA-256), so any change needs a new
  approval.
- An amended rule is a new rule file: it is checked against the symptom vocabulary, stored pending, decided again, and
  published as a new numbered release; the previous release can be restored (rollback).
- A rejected rule is not served. Clinical mode starts only on a current, approved release.
- The clinician's decisions on the 13 points above are recorded in the decision register beside the rules they change.
