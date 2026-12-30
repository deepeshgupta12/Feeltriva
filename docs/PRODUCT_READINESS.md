# Product readiness dashboard (P5)

> State on 2026-12-23 (decision E193). Each figure is marked **M** (measured, with its source), **E** (estimated, with
> its basis) or **U** (unavailable, with what would measure it). Update it at the end of every milestone. Nothing here is
> a clinical validation.

## Before and after, milestones 1 to 2 (2026-12-23)

| Measurement | Before (P1 walkthrough) | After | Kind and source |
|---|---|---|---|
| Rules that fire with the language model unavailable | 0 of 20 | 20 of 20 (stored and everyday names) | M, `tests/api/test_urgency_without_model.py` |
| Time to show an emergency the words alone meet | about 6 s (Claude first) | 0.5 – 1.3 s in the app; median 154 ms in-process | M, demonstrations; `urgency_evaluation.md` |
| Detected emergencies shown without any model request | 0 | 296 of the 344 detected (engineering cases; the 4 missed and the 240 cases awaiting a clinician are not in the denominator) | M, `urgency_evaluation.md` (E197) |
| Warning sign in an answer box naming no place | refused (422) | urgent message | M, E195 tests |
| "I don’t have …" (curly apostrophe) read as a denial | no | yes | M, `tests/unit/test_word_matcher.py` |
| "No fever but chest pain and sweating" | not screened | emergency | M, same |
| Urgency evaluation, engineering cases | not measured | 816 executions: expected emergencies 348, detected 344 (missed: the crushing-chest-pain case in 4 model modes), incorrect escalations 0, wrong levels 0 | M, `urgency_evaluation.md` (1,616 executions in all; the earlier 1,060 was a miscount of 966) |
| Everyday urgency expressions proposed for review | 0 | 140, all pending | M, `urgency_vocabulary.md` |
| Outage screen truthful about what was saved | no | yes, with the safety sentence | M, E194 |
| A correction after a words-only emergency | lost details (BUG-089) | the message read by the model first; said as incomplete when it cannot be | M, E197 tests and evaluation |
| Excluded people's words sent to a model or kept for learning | yes | no | M, E197 tests |
| Exclusions enforced by the service (under 18, someone else, pregnancy) | browser only, no pregnancy | service, with emergency guidance kept | M, `tests/api/test_scope_exclusions.py` |
| Public registration can be switched off | no | yes (`SIGN_UP_ENABLED`, `VITE_SIGN_UP`) | M, E196 tests |
| Clinical decisions written for a clinician | none | 15, in a structured form | M, `clinical_review_package.md` |
| Intended use, clinical responsibility, regulatory questions, data residency | drafts or none | engineering version and three documents | M, `docs/` |

## State after the owner's audits of `f6964ce`, `be9c47b` and `9fed09d` (2026-12-30, E211 – E213)

| Product area | State | Evidence |
|---|---|---|
| Local application and infrastructure | working | full suites, CI, the running app |
| Account, history and deletion | working (demonstrated earlier) | milestone 3 |
| Source withdrawal | working | E208, E209 regression tests (the owner's 12 pass) |
| Source review integrity | the owner's eleven tests pass | `test_e210_independent_audit` (codes kept to their condition, the written sheet compared whole) |
| Question relevance | improved | intimate questions 215 → 145 (E210) |
| Consultation completion | unresolved; the invitation to add more after the first message (E212) shows the person's condition in 50.0 % of routine synthetic histories against 10.5 % with one detail, with no urgent outcome lost; after an empty result one more detail shows it in 11 of 63 (E213) | the condition shown in 168 of 293 routine frozen consultations; on people with a complete history 28.6 %; the losses are at question selection and evidence sufficiency, not reading (`consultation_layers.md`) |
| Emergency discovery through questioning | two late emergencies recorded (222, 410), not yet found within ten; signs-first rejected (it loses case 24 on the complete histories); since E213 another warning sign can be told during a handoff and escalates (the same 64 urgent outcomes whether two details are said together, apart or reversed) | strict expected failures; a variant finds both offline at a cost, for a decision (`emergency_discovery.md`) |
| Real AI performance on the relevant cases | unmeasured | a 21-request reading-only plan prepared, not run; since E212 its spending guard reserves each request's worst case and refuses incomplete prices or an invalid cap |
| Clinical validation | pending | 13 proposals of E209, 62 pairs of alternatives, the signs-first decision |

Real-patient use remains blocked.

## Summary

| Area | State | Pilot blocker |
|---|---|---|
| Knowledge coverage | 750 of 917 conditions can be suggested; 167 cannot (87 too few linked symptoms, 80 no reviewed description, both groups outside the 750); descriptions not plain language and not from readable sources | Yes (sources) |
| Classifier | Can change the order of 23 of the 750 (3.07 %); the other 727 are ordered by the deterministic ranking alone; strong on its own synthetic data, weak with few details; no external test | Needs M6.2, M6.3, E2E1g5 |
| Conversation | Works end to end; questions repeat and stop early; no severity or change asked | Yes (question quality) |
| Urgency | 20 rules fire with the language model available and unavailable; corrections, formatting and excluded people handled (E194 – E197); everyday wording outside the vocabulary still missed without the model; not reviewed by a doctor | **Yes** (safety until the vocabulary and the clinical review are done) |
| Explanations | Present for each possibility; sources are internal file names | Yes |
| Performance | 3 – 8 s for a free-text message; concurrency unknown | Needs M6.5 |
| Reliability | Fails fast and clearly; urgency screening works without the language model (E194) | No longer for urgency |
| Operating cost | About $0.02 – 0.05 per consultation on a warm cache; infrastructure not priced by quote | No |
| Privacy and security | Consent, retention, deletion with receipt; earlier conversations cannot be deleted (milestone 3); no threat model; sign-up can be switched off for the pilot | Yes |
| Deployment | Local only; no images, monitoring or staging | Yes |
| Clinical readiness | No doctor's review yet; 15 decisions prepared for the clinician; intended use approved for engineering; exclusions enforced | Yes (clinical review) |

## Knowledge coverage

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Conditions in the mapping release | 917 | M | `docs/review/condition_coverage.md` (E173) |
| Conditions that can be suggested | 750 | M | same |
| Conditions that cannot be suggested, outside the 750 | 167 = 87 (fewer than 3 linked symptoms) + 80 (no reviewed description) | M | same |
| Condition–symptom links of suggestible conditions | 10,804 (each condition at least 3) | M | same |
| Data sources, and their approval | 14, all approved by the owner (rights decided by the owner, no licence verified by the assistant) | M | README, M2 row |
| Review status (condition names / symptom names / texts approved) | 3,117 / 1,962 / 6,477 approved; 121 vocabulary matches and 387 name pairs waiting | M | review workspace overview, 2026-12-23 ([screenshot](images/walkthrough/23-review-overview.png)) |
| Reviewed by a clinician | None of the groupings and matches; the doctor named by the owner approved lists (E102, E103) | M | review workspace, D-C2 |
| Descriptions with a readable, clickable source | 657 of 750 since E208: 93 withheld (87 by the owner's source review of 2026-12-29, 6 by the description checks: a biography, a tree's bark, a medicine, pages listing several meanings), each card saying "No reliable description of this condition is available yet."; before: 750 of 750 shown, 44 of 194 frozen results showing one of the 93 | M | `docs/review/source_review_2026-12-29.md` |
| A withheld description in a result shown again (reopened, or the same request answered again) | before E209 shown, with its source; now not shown, on REST and MCP; the stored record unchanged (E209) | M | `tests/unit/test_e208_independent_audit.py`, `tests/mcp/test_mcp_withdrawn_sources.py` |
| Descriptions in plain language | 0 of 750 (the shown text is encyclopedia-style); the condition page shows the opening description only (BUG-093 fixed, E207) | M | milestone 5 screenshots |
| Description sources specific to the condition (by words, unreviewed) | 400 of the 657 shown; 191 a broader page, 66 a page shared with other conditions; 145 of the 352 broader or shared read as aligned by the owner's AI-assisted review, 89 background only, 29 meaning to verify still shown (118 to resolve; 2 of the review's 31, barbiturates and opioids, are withheld by the checks; E209) | M | coverage audit; source review |
| Descriptions prepared from MedlinePlus, pending review | 307 (269 shown, 11 of the 80 without one, 27 of the 87 with too few links) | M | E207 |
| Condition names readable | 750 of 750 with a capital first letter; 22 with further casing from the cited title or the casing file (4 to be confirmed) | M | same |

## Classifier

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Conditions it knows / of them suggestible | 49 / 23 | M | E173 |
| First choice right, all details known (synthetic DDXPlus validation) | 99.70 % | M | run `2f49a2a9e1d75fad`, E171 |
| First choice right with 3 / 5 / 10 details known | 39.8 % / 55.5 % / 79.9 % | M | E171 |
| Top-3, top-5 | — | U | not measured for the served run; would need a run of `feeltriva_training.evaluate`-style measurement on few details |
| Performance on real patients or an external case set | — | U | M6.2, M6.3 |
| Conditions ordered without it (deterministic ranking only) | 727 of 750 (the classifier can reorder 23, 3.07 %) | M | E173 |
| How often the classifier changes the order shown | — | U | E2E1g5 assessment (milestone 6) |

## Conversation

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Cases completed to a result or an urgent message | 6 of 6 tried (plus 1 failure case, by design) | M | walkthrough, 8 invented cases |
| Follow-up questions per consultation | 1 (A), 1 asked (C, D before urgent), 5 (H) | M | walkthrough |
| Questions repeating what was said | 2 of 2 first questions in A and H | M | walkthrough |
| Intimate questions, 483 frozen consultations | 215 of 2,624 (8.2 %; 125 not about the case's condition; in 97 consultations) before E210; 145 of 2,617 (5.5 %; 68; in 48) after, no urgent outcome lost | M | `docs/review/question_relevance.md` |
| Questions asked again in other words, 483 frozen consultations | 5 (one pair of concepts, put to a reviewer); exact repeats 0 | M | same |
| Reading the first message (offline stand-in) | natural complaints 6 of 27 details; everyday names 196 of 200; other words 199 of 200; the real model not measured (needs the owner's authorisation) | M; U for the real model | same |
| Premature stops (routine, frozen) | 77 of 293 (26.3 %), 75 at the limit of ten; caused by capture (2 of a median 5 details), not by question order: three alternative selections were worse and lost urgent outcomes | M | same |
| Severity, duration or progression asked | 0 of 4 ordinary cases | M | walkthrough |
| Phrases not captured from the first message | 1 in B, 1 in H | M | walkthrough |
| 483 frozen synthetic consultations (100 conditions, 16 natural complaints; stand-in models; checksums frozen), the product (no review) against the alternatives, case by case | adaptive (review after five, switched off 2026-12-28): 5 urgent or emergency outcomes lost (FAILED), 25 expected conditions lost from the three shown, questions 2,624 → 2,008; guarded (offline only): 0 lost (passed), questions 2,508; integrated (classifier on): 0 lost, the three shown differ in 2. Product: routine premature stops 26.2 %, questions mean 8.6, details lost on correction 0, double counting 0, emergencies 16 of 16. Natural complaints: the offline reader read 6 of 27 expected details | M (synthetic) | `docs/review/consultation_evaluation.md` |
| Severity, duration or progression asked | questions exist for 3 details only (pain, skin, swelling), and those details are never asked (4C) | M | `concept_consistency.md` |
| When and how the person said it kept | yes since 4C ("for three days", "worse after eating"), in the session and both summaries | M | tests |
| Completion rate and question count with real people | — | U | needs the case set (M6.2) and real use |

## Urgency

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Rules | 20 (12 emergency, 8 urgent), approved by the owner; not reviewed by a doctor | M | `docs/review/urgency_rules_final.md`, E78 |
| Fires on every served rule's own terms, whatever else fails (model finding nothing) | yes, all 20 | M | `tests/api/test_urgency_stands_alone.py` (E2E1g1) |
| A warning-sign question reached whatever is shown or described | before E209 no (taking one condition off what is shown lost the emergency of frozen consultation 398); now yes: the questions are chosen over all 750 conditions apart from what is shown (E209); still dependent on the conditions' links: 13 of 24 frozen urgent consultations reached after a question lose it when one condition's links are removed, 13 safety-question proposals pending for a clinician | M | `docs/review/candidate_sensitivity.md`, `tests/unit/test_questioning_population.py` |
| Question-dependent urgent handoffs kept after a change to the questions | before E210 not tested; now 24 of 24, a permanent test (E210) | M | `tests/unit/test_question_dependent_handoffs.py` |
| Fires when the language model is unavailable | yes, all 20 (stored names and everyday words); before E194: no (walkthrough case F) | M | `tests/api/test_urgency_without_model.py` |
| Fires on signs added in a later message / after a correction | yes / re-screened | M | walkthrough cases D, B |
| Missed warning signs, false escalations on a case set | — | U | needs a clinician-labelled case set (P3, M6.2) |

## Explanation quality

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Possibilities with an explanation and a source line | all shown in case A | M | walkthrough |
| Sources a person can open | 0 ("No link was supplied for this source") | M | walkthrough |
| Unsupported claims, consistency | — | U | the M5.6 harnesses exist and run on invented cases with stand-ins; not run on the real models (needs the owner's approval to send requests) |

## Performance

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Account created and signed in | 3.0 s | M | walkthrough |
| A free-text message read and answered | 3.1 – 7.8 s (4 cases) | M | walkthrough |
| A yes/no answer | about 0.85 s | M | walkthrough |
| A result with explanations | under a minute in A; not timed precisely | M (rough) | walkthrough |
| Consultation completion time | 2 – 5 minutes for the cases tried, typing excluded | E | walkthrough |
| Concurrency, latency under load | — | U | M6.5 |

## Reliability

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Anthropic requests that failed | 0 of 10 | M | walkthrough, API log |
| Behaviour with the language model unreachable | urgent signs screened and shown; otherwise 503 with "nothing was saved" and the safety sentence | M | E194 tests |
| Conversation store restore | drill passes | M | `infra/cassandra/restore-drill.sh` |
| Availability of dependencies over time | — | U | M0.9 monitoring |

## Operating cost

Prices measured on the real API in E2E1p and E2E1p2 (Opus 5.5): a first message after a quiet hour $0.33 (the vocabulary
written to the cache), a further message within the hour about $0.011, an explanation $0.004 – 0.010.

| Measurement | Value | Kind | Basis |
|---|---|---|---|
| Per message | $0.011 warm, $0.33 first in an hour | M | E164 |
| Per consultation (1 – 2 messages, 2 – 3 explanations) | $0.02 – 0.05 warm; add $0.32 when it is the first in an hour | E | E164 and the walkthrough |
| 100 consultations a month | about $35 – 40 (most start a cold hour) | E | as above |
| 1,000 a month | about $150 – 250 | E | as above, about half the hours warm |
| 10,000 a month | about $550 – 750 (every hour warm: 720 cache writes plus $0.04 each) | E | as above |
| Infrastructure | see `docs/DEPLOYMENT_STRATEGY.md` | E | list-price estimates, not quotes |

## Privacy and security

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Consent before use, versioned terms | yes (terms v2) | M | E156, walkthrough |
| Retention | 30 days, applied by the store and a daily job | M | step C, retention command |
| Deletion by the person, with a receipt | yes, for every conversation of the person, kept in the list or not, from any visit (milestone 3) | M | tests, milestone 3 demonstration |
| Deletion of earlier conversations | from the privacy page, "Delete all my conversations" (BUG-080 fixed, E198); a conversation not kept is still not listed under Saved summaries | M | tests, milestone 3 demonstration |
| Access control | token per person, ownership enforced in the service, reviewer role | M | tests, M6.4a |
| Session encryption key | the development key is in use locally ("SESSION_ENCRYPTION_KEY unset") | M | API log |
| Threat model, outstanding findings | — | U | M6.6 |
| Dependency alerts (GitHub, 2026-12-24) | 2 open: Pillow 13.0.0 (medium; only `experiments/render_figures.py` of the supplied handoff, not in `uv.lock`, not imported by the service; no patched release yet) and minimatch 11.0.8 (low; a development dependency of ESLint and the API type generator, not in the built web app; fixed in 11.0.10, to be taken at the next dependency update). Neither is on a deployed runtime path | M | `gh api …/dependabot/alerts` |

## Deployment

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Environments | local only | M | — |
| Images, staging, monitoring, alerting | none | M | M0.9, M0.10 not started |
| Rollback | releases of rules, mapping and knowledge can be rolled back; application rollback none | M | M2.5 |
| Recovery | Cassandra restore drill; PostgreSQL backups not verified | M / U | — |

## Clinical readiness

| Measurement | Value | Kind | Source |
|---|---|---|---|
| Urgency rules reviewed by a qualified clinician | no | M | D-C2, E78 |
| Open clinical decisions | listed in P2 and P3 (thresholds, wording, corrections, age and pregnancy) | M | this milestone |
| External validation | none | M | M6.2, M6.3 |
| Intended use signed | draft (M6.1) | M | `docs/INTENDED_USE.md` |
