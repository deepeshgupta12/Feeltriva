# Milestone 1: the emergency with Claude available and with Claude unavailable

> Recorded on 2026-12-23 from the running app (web 5173, API 8000 in clinical mode) after BUG-077 was fixed (decision
> E194). Invented cases only. "Claude unavailable" means the API was started with Anthropic's address pointed at a closed
> port on this computer, so nothing could leave it; the API was then restarted normally. Requests to Anthropic during the
> demonstration: 1 (case B with Claude available).

| Case | Claude available | Claude unavailable |
|---|---|---|
| **F**: "I have chest pain, I'm short of breath and I'm sweating." (failed in the walkthrough) | Heart-attack emergency in 0.5 – 1.3 s, read by its words, Claude not waited for ([screenshot](../images/milestone1/demo-up-F.png)) | **Heart-attack emergency**, with the notice that the message was read by its words only ([screenshot](../images/milestone1/demo-down-F.png)) |
| **B**: "About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. I'm sweating and short of breath." | Heart-attack emergency in 8.5 s, after Claude read it ([screenshot](../images/milestone1/demo-up-B.png)) | **Refused**: "We couldn't read that just now … Nothing from it was saved", with the safety sentence; no urgent message ([screenshot](../images/milestone1/demo-down-B.png)) |
| A plain message: "I've had a runny nose and sneezing for two days." | (normal conversation) | Refused truthfully, nothing saved, with the safety sentence ([screenshot](../images/milestone1/demo-down-plain.png)) |

The safety sentence is the terms' own: "If you think you may be seriously ill or in danger, do not wait for this check:
contact a doctor or your local emergency service now."

## What case B shows

Without Claude, warning signs are recognised only in the words the vocabulary holds. Case B says "short of breath" (the
vocabulary has "shortness of breath") and "a heavy, crushing pain in the middle of my chest" (no such wording), so only
"sweating" is recognised and no rule fires. The person is told nothing was saved and how to get help, which is truthful
and not reassuring, but it is not the urgent message. The remedy is a reviewed list of everyday wordings for the 20
rules' signs (P2), a clinical-content decision listed in the clinical review package, not a guess in code.
