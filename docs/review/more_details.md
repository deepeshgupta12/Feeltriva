# Helping a person say more: the invitation after the first message, and the way back from an empty result (E212)

The owner's audit of `be9c47b` (2026-12-30) found the strongest lever in what a person can say, not in how questions are
chosen: of 82 synthetic histories routine with one and with two initial details, the person's condition was shown for 9
with one and 39 with two. This milestone makes it easy to say more, and measures it on the same histories said four ways.

## What changed in the app

1. **After the first message**, before the first follow-up question: "Is there anything else you've noticed? You can
   describe any other symptoms, when they started, or what makes them better or worse." with three choices: **Add more
   details** (the cursor goes to the message box), **Nothing else**, **I'm not sure** (both go on to the questions). It is
   shown once, only while one message has been sent and no question answered, never in an urgent handoff, out of scope,
   in a closed check or offline. What the person adds goes through the same path as any message: read, confirmed by the
   person, and screened for urgency at once (the service screens every message; nothing about urgency changed).
2. **When no explanation can be shown** (an incomplete result, or none identified): "Another symptom, when it started, or
   what makes it better or worse can help. You can add it and ask for an updated result." with **Add or correct details**,
   which goes back to the conversation; the result then says the details changed and offers an updated one.

Nothing changed on the server: the questions, the ranking, the thresholds, the urgency rules and the exclusions are as
before. The words are plain and infer nothing about the person.

Demonstration in the running app (an invented person on the local identity provider; the local stand-in for the language
model, which reads only the vocabulary's names): `docs/images/more_details/` — the invitation on desktop (1) and phone (4),
adding "fatigue" after "I have a cough." (2, 3: both confirmed, then the questions), and the empty result's way back on
phone (5) and desktop (6).

## Measured on the same 100 histories, said four ways

`uv run python -m evaluations.histories --label presentations --presentations --classifier …`: each synthetic person
(present, absent and unknown details; a detail outside the history answered not sure) says one, two or three of their
present details, or one and then one more when invited. Their answers to the questions follow the same history in every
presentation. Through the product's result path with the classifier; stand-in models; nothing sent.

| Measure | One detail | One, then one more when invited | Two details | Three details |
|---|---|---|---|---|
| Routine: the person's condition has the details it needs | 23 of 86 (26.7 %) | 56 of 82 (68.3 %) | 54 of 82 (65.9 %) | 75 of 77 (97.4 %) |
| Routine: the person's condition shown to the person | 9 of 86 (10.5 %) | **41 of 82 (50.0 %)** | 41 of 82 (50.0 %) (39 before E213) | 60 of 77 (77.9 %) |
| Routine: no condition shown | 63 of 86 (73.3 %) | **26 of 82 (31.7 %)** | 26 of 82 (31.7 %) | 0 of 77 (0 %) |
| Urgent or emergency handoffs | 14 | 18 | 18 | 23 |
| Urgent or emergency outcomes lost compared with one detail | — | **0** | 0 | 0 |
| Intimate questions (not about the person's condition) | 58 (34) | 44 (18) | 52 (26) | 36 (14) |

What this shows, and what it does not: a synthetic person who adds one more true detail when invited is about five times
as likely to be shown their condition, and no urgent outcome is lost. It does not show how many real people will add
something, nor how well the real model reads what they write (the stand-in reads only the vocabulary's names; "tiredness"
was kept as a note in the demonstration, "fatigue" was read). The 483 frozen consultations are unchanged by this milestone
(the server is unchanged): paired comparison passed, no case changed.

## Not done here

- Complaint-specific questions on timing, duration, severity, location and change over time exist for three details only;
  more need reviewed question content (a clinician's), not engineering.
- How often real people add something when invited, and how the real model reads it, are unmeasured.

## Since E213 (the owner's audit of `9fed09d`)

- Two details said together now give the same result as one and then one more (41 of 82 each): the offline reader had
  taken "no" inside "no monthly periods" (and "without" inside "leaking urine without meaning to") as denying the next
  detail; fixed. Three details: 60 of 77 shown, none empty.
- The second message is read in all 100 histories (read as present 100, absent 0, uncertain 0, missed 0).
- After an empty result (63 one-detail histories), one more detail and a new request show the person's condition in 11 and
  some condition in 14, without further questions.
- The invitation now offers starters (when it started, how bad it is, where, what makes it worse or better, what came with
  it); it is offered once, in the page where the first message was sent, and nothing is stored in the browser
  ([screenshot](../images/more_details/7-desktop-invitation-with-starters.png)).
- During an urgent handoff, another warning sign can be told; the guidance stays on screen and is checked again
  (`docs/images/urgent_more/`); the same 64 urgent outcomes whether two details are said together, apart or reversed
  (`message_order.md`).
