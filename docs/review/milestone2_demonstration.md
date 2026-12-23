# Consolidated demonstration after milestones 1A, 1B and 2

> Recorded on 2026-12-23 from the running app (web 5173, API 8000 in clinical mode) at commit `b521655`. Invented cases
> only. "Claude unavailable": the API started with Anthropic's address pointed at a closed local port, so nothing could
> leave this computer; then restarted normally. Screenshots in [`docs/images/milestone2/`](../images/milestone2/).

| No. | What the owner asked to see | Result | Screenshot |
|---|---|---|---|
| 1 | The original emergency case, Claude available and unavailable | "This needs urgent attention" (heart attack) both ways, in 0.7 s and 1.3 s, read by its words | [up](../images/milestone2/1-emergency-claude-up.png), [down](../images/milestone2/1-emergency-claude-down.png) |
| 2 | Emergency signs through an unrelated answer box | During "Do you feel dizzy?", "I also have chest pain and sweating now" in "Add more details" gives the emergency | [after](../images/milestone2/2-warning-in-answer-box.png) |
| 3 | Both kinds of apostrophe | "I don't have chest pain and sweating." and "I don’t have chest pain and sweating." (Claude unavailable): both read as a denial; refused truthfully with the safety sentence | [straight](../images/milestone2/3-straight-apostrophe.png), [curly](../images/milestone2/3-curly-apostrophe.png) |
| 4 | Negation across clauses | "I have no fever but I have chest pain and sweating." (Claude unavailable): emergency | [screenshot](../images/milestone2/4-negation-across-but.png) |
| 5 | An ordinary consultation during an outage | Refused truthfully: nothing saved, the safety sentence | [screenshot](../images/milestone2/5-ordinary-during-outage.png) |
| 6 | An excluded user attempting a routine assessment | "Someone else": the explanation, the emergency guidance (112, 14416) and "Describe a warning sign"; a runny nose gets the explanation and no routine assessment | [panel](../images/milestone2/6-excluded-routine-panel.png), [after](../images/milestone2/6-excluded-routine-after.png) |
| 7 | An excluded user accessing emergency guidance | "Someone else" describing chest pain and sweating: the emergency message | [screenshot](../images/milestone2/7-excluded-emergency-after.png) |
| 8 | A corrected symptom and the reassessment | Chest pain removed: screened again at once. **Found:** the result is "clarifying" with no urgent message, because the emergency had been shown from the words alone and "short of breath" (outside the vocabulary) was never captured; with Claude reading the message, the walkthrough's same correction left the urgent breathlessness message. BUG-089 | [screenshot](../images/milestone2/8-corrected-reassessed.png) |
| 9 | The readiness dashboard before and after | [`PRODUCT_READINESS.md`](../PRODUCT_READINESS.md), section "Before and after" | — |

Requests to Anthropic during the demonstration: those of cases 2, 6 and 7 with Claude available (the first messages and
the added details read by Claude); none with Claude unavailable.
