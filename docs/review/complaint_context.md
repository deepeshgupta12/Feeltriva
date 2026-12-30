# Complaint-specific context: what the app collects now, and what needs a clinician (E213)

The owner's audit of `9fed09d` asked to improve how the consultation collects context: duration, onset, severity, location,
progression, associated symptoms, and what makes it better or worse.

## What exists

- **Questions the source asks after a detail** (E169): only three details open them, from archive 15's question dictionary
  — skin problems (7 questions, e.g. "What colour are the affected areas of skin?"), pain (6, e.g. "How would you describe
  your pain?") and swelling (1, "Can you tell me in your own words where the swelling is?"). None of the 300 first details
  of the frozen consultations (everyday names, other words, one detail) is one of them.
- **What a person writes**: the reader keeps when and how a detail was said (`said_when`, `said_how`) when the message says
  it; the offline stand-in reads names only, so this is measured only with the real model (not run).

## What changed in the app (E213, no clinical content)

After the first message, the invitation to add anything else now offers starters the person can tap and finish in their own
words: "When it started" (It started …), "How bad it is" (It feels …), "Where it is" (It is in my …), "What makes it worse"
(It gets worse when …), "What makes it better" (It gets better when …), "Anything that came with it" (I have also noticed …).
Each only puts words in the message box; what is sent is read, confirmed by the person and screened for urgency like any
message. Nothing is inferred and no answer is required.

## For a clinician (all pending; nothing active)

Structured context questions beyond the three above would be clinical content: which complaints they apply to, how they
are worded, and whether any answer changes urgency. Proposed for review, following the shape of the source's pain questions:

| Context | A possible question (to be reviewed) | Decision needed |
|---|---|---|
| Onset | "Did it start suddenly or gradually?" | For which complaints; whether "suddenly" bears on any urgency rule |
| Duration | "How long have you had it?" (a duration answer) | Whether duration changes what is shown or urgency, and from what length (no threshold is proposed here) |
| Severity | "How much does it affect your day?" (none / a little / a lot) | Wording; whether it bears on urgency |
| Location | "Where is it?" (the body places already used for pain) | For which complaints beyond pain and swelling |
| Progression | "Is it getting better, worse, or staying the same?" | Whether "worse" bears on urgency |
| Aggravating or relieving | "Does anything make it better or worse?" (free words) | Whether to ask or leave to the person's own words |
| Associated symptoms | (the follow-up questions already ask these) | — |

No threshold, interval or urgency effect is proposed; each needs a clinician's decision before any question is activated.
