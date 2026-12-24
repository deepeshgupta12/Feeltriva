# Demonstration of milestone 1C: a corrected emergency is reassessed in full (BUG-089)

> Recorded on 2026-12-23 from the running app (web 5173 in sign-in mode, API 8000 in clinical mode) at commit `4009bc7`.
> Invented case only. "Claude unavailable": the API started with Anthropic's address pointed at a closed local port, so
> nothing could leave this computer; then restarted normally. Screenshots in
> [`docs/images/milestone1c/`](../images/milestone1c/).

The case is the one that showed BUG-089 in the consolidated demonstration (item 8 of
[`milestone2_demonstration.md`](milestone2_demonstration.md)). A woman of 60 writes "I have chest pain, I'm short of
breath and I'm sweating." She then removes chest pain ("I don't have this").

| Step | Claude available | Claude unavailable | Screenshot |
|---|---|---|---|
| 1. First message | "This needs urgent attention" (heart attack), read by its words; Claude is not asked | The same, identical screen | [both](../images/milestone1c/1-emergency-read-by-words.png) |
| 2. Chest pain removed | The earlier message is read again by Claude before the reassessment: "short of breath" is found, chest pain stays as the person corrected it, and the urgent breathlessness message is shown | The earlier message cannot be read again: "We couldn't re-check an earlier message just now, so this reassessment may be missing details. If you're worried, don't wait: contact a doctor, or call 112 in an emergency." | [available](../images/milestone1c/2-correction-claude-available.png), [unavailable](../images/milestone1c/3-correction-claude-unavailable.png) |
| Before 1C (for comparison) | Chest pain removed: the result was "Clarifying details" and nothing said the reassessment was incomplete | — | [milestone 2, item 8](../images/milestone2/8-corrected-reassessed.png) |

What this shows of the owner's five requirements:

1. The original message is kept, and it is read again when the correction needs it.
2. The reading is caught up before the reassessment.
3. The person's own correction ("I don't have this" for chest pain) wins over what the model reads afterwards.
4. The first emergency response did not wait for Claude (step 1, the same both ways).
5. When the reading cannot be caught up, the screen says the reassessment may be incomplete, with the 112 advice.

Requests to Anthropic during the demonstration: two, one per Claude-available run (the earlier message read again at
the correction); none with Claude unavailable.
