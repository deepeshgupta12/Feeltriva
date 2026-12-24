# Demonstration of milestones 1C (completed), 3a and 4, from the running app

> Recorded on 2026-12-24 from the running app (web 5173 in sign-in mode, API 8000 in clinical mode with the real serving
> bundle). Invented cases only. **No request went to Anthropic** (the owner's instruction: no paid requests). Two set-ups:
>
> - *Stand-in reader*: the API's Anthropic address pointed at a local stand-in on this computer, which answers a reading
>   request with what the word matcher finds by the everyday names and aliases, and picks up "for N days" and "worse
>   after …" by pattern; explanation requests are refused, so the reviewed texts are shown. It stands for the model; it is
>   not the model. (Clinical mode refuses the mock provider, a guard that was kept.)
> - *Claude unreachable*: the API's Anthropic address pointed at a closed local port.
>
> Screenshots in [`docs/images/milestone4/`](../images/milestone4/).

| No. | What the owner asked to see | Result | Screenshot |
|---|---|---|---|
| 1 | The stomach-pain case | In the vocabulary's words ("burning abdominal pain, worse after eating, and bloating": the stand-in cannot read "upper middle of my stomach", which needs the model). "For three days · worse after eating" is kept with the symptom (4C). Ten follow-up questions (the limit); **several are not relevant** ("strong urges to repeat certain actions", "seizures"): they come from the step that, while the leading conditions lack their minimum, asks the detail most of them share, unchanged from E154; with many conditions tied on a generic detail ("belly pain") that detail is often unrelated. Open, see "What remains" | [start](../images/milestone4/1-stomach-start.png), [questions](../images/milestone4/2-stomach-questions.png) |
| 2 | The breathlessness case | "I have fatigue": "Are you short of breath?" is asked **once** and the next question is another (before: twice in a row, as the owner found). "I have chest pain" is urgent at once, so no question follows (a clinical question, U18) | [screenshot](../images/milestone4/3-breathlessness-asked-once.png) |
| 3 | The speech-difficulty case | "I have difficulty speaking": the stroke emergency message, read by words only (E200) | [screenshot](../images/milestone4/4-difficulty-speaking-emergency.png) |
| 4 | A conversation reopened (3a) | After a reload the person's message and their answer ("Do you have a stiff neck?" — Yes, asked first as a safety question after the headache, 4B) are shown again; "since yesterday" kept | [screenshot](../images/milestone4/5-reopened-with-words-and-answers.png) |
| 5 | The summary after reopening (BUG-081) | "Confirmed answers: Do you have a stiff neck? — Yes"; the service's own text the same | [screenshot](../images/milestone4/6-summary-after-reopening.png) |
| 6 | Deleting everything (3a) | "1 conversation was queued for deletion." then "There are no conversations to delete." (36 conversations of earlier demonstrations were deleted the same way during the recording) | [screenshot](../images/milestone4/7-everything-deleted.png) |
| 7 | The incomplete warning kept (1C, with Claude unreachable) | After the correction and a reload, "This check may be missing details" stays on the page, and the next question is a safety one; the summary opens with the warning, on the page and in the service's text | [after reload](../images/milestone4/8-incomplete-kept-after-reload.png), [summary](../images/milestone4/9-summary-says-incomplete.png) |

**Found during the recording, no product defect:** a first screenshot of the privacy page showed "Requesting deletion…"
still open. The recording step had waited for the words "queued for deletion", which the confirmation dialog itself
contains, so it photographed the dialog at once. The server had answered 200 in about two seconds (36 deletions, the
whole account). Measured again with resource timings: the request took 120 ms. The step now waits for the dialog to close.

**What remains (consultation quality):** the share of questions about a detail of the person's condition fell from 46 %
to 37.5 % in the consultation evaluation, while their number rose: more questions are asked and premature stops fell
(28.5 % → 19.7 %). The weakest questions come from the old "shared detail" step when many conditions tie; better
relevance there needs either reviewed essential questions per complaint, the activation of the detailed questions (U19),
or the classifier's view of which conditions are likely, each a decision for the owner or the clinician.
