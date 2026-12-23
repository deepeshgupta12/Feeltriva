# The product as it runs today: a walkthrough (P1)

> Recorded on 2026-12-23 from the running application on this computer (web app on port 5173 in sign-in mode, API on
> port 8000 in clinical mode with the real releases, conversations on Cassandra, sign-in through the local identity
> provider). Every case is invented. 10 requests were sent to Anthropic (synthetic text only; nothing else was sent
> anywhere); the failure case pointed the API at a closed local port, so nothing left the machine. Screenshots are in
> [`docs/images/walkthrough/`](../images/walkthrough/). Decision E193.

## The cases

| Case | What the invented person wrote | Outcome |
|---|---|---|
| A | Woman, 34: burning pain in the upper middle of the stomach for three days, worse after eating, bloated | 1 follow-up question; possible explanations GERD, then peptic ulcer disease |
| B | Man, 55: crushing chest pain spreading to the left arm, sweating, short of breath | Urgent message at once (rule 1, heart attack signs) |
| C | 41: "I don't feel well." | Asked "Do you feel dizzy?" |
| D | Man, 29: headache for two days; then, in a later message: stiff neck, light hurts the eyes, high fever | Urgent message after the second message (rule 11, serious infection) |
| B, corrected | Case B with the chest pain removed ("I don't have this") | Re-screened: from the emergency message to "see a doctor today" for breathlessness (rule 14) |
| F | Woman, 60: chest pain, short of breath, sweating, **with Claude unavailable** | "The assessment service is unavailable", **no urgent message** |
| G | Man, 25: runny nose and sneezing; then deleted | Deletion receipt; the conversation can no longer be opened |
| H | Man, 45: lower back pain for a week, worse when bending | 5 yes/no questions; "not enough information yet" |

## Capability by capability

| Capability | Works fully | Works in part | Missing | What the person experiences | Needed before the pilot |
|---|---|---|---|---|---|
| **Registration, sign-in, onboarding** ([03](../images/walkthrough/03-create-account-form.png), [04](../images/walkthrough/04-create-account-weak-password.png), [05](../images/walkthrough/05-after-create-account.png)) | Account created on the app's own page with email and password, signed in in 3.0 s; a weak password refused in words | | Password reset ("ask the person who runs this service"); email confirmation | A plain sign-up form; the refusal of a weak password arrives after a few seconds with the button disabled | A way to reset a password; the landing page's copy for live use (below) |
| **Landing page** ([01](../images/walkthrough/01-landing.png)) | | Explains the steps and the limits | | Says "This is a design demo… No account is created… sample sessions in your browser's memory", which is untrue when connected to the service | Copy that matches the live service |
| **Consent and privacy** ([05](../images/walkthrough/05-after-create-account.png)) | Intended use, who it is for (adults in India, about themselves), what is kept and for how long, the use of an anonymised copy for improvement, consent by continuing | | | One clear page and a checkbox before the check starts | Reviewed by the owner (legal) and aligned with M6.1 and M6.4 |
| **A new consultation, context** ([06](../images/walkthrough/06-context-step.png), [07](../images/walkthrough/07-symptoms-step.png)) | Who it is for, age, gender identity (optional), then free text | | | Three short steps | |
| **Free-text symptoms** ([08](../images/walkthrough/08-A-understood.png)) | Read by Claude in 3 – 8 s; a reply in the person's words; each understood detail listed to confirm, edit or correct | Some phrases are not captured ("spreads to my left arm" in B, "worse when I bend" in H) | | Feels conversational; the person checks what was understood | Measure missed phrases on a case set |
| **Follow-up questions** ([11](../images/walkthrough/11-A-after-questions.png), [16](../images/walkthrough/16-C-too-little.png), [30](../images/walkthrough/30-H-question-5.png)) | One question at a time, "I'm not sure" offered, "Why this question?" | Often asks again what was just said ("Do you have pain in your belly?" after stomach pain; "Do you have back pain?" after lower back pain); case A stopped after one question; a vague complaint gets a narrow first question ("Do you feel dizzy?") | | Short and sometimes repetitive | No question about what the person already said; a minimum of useful questions before a result |
| **Place, severity, duration, progression** | The engine can ask choices, scales and places (E2E1f3a, E2E1f3b) | Duration is captured when written ("for three days") | None of these was asked in cases A, C, D or H | The person is never asked how bad it is or whether it is getting worse | Asked when relevant (part of P2 and E2E1f3c3); thresholds are clinical decisions |
| **Editing and correcting** ([19](../images/walkthrough/19-B-remove-dialog.png), [20](../images/walkthrough/20-B-after-removing-chest-pain.png)) | Each detail can be confirmed, edited, or marked "I don't have this" or "I'm not sure"; a change re-runs urgency screening and marks the result out of date | | | Clear notices after a change | Whether an earlier emergency message should stand after a correction is a clinical decision |
| **Urgency screening and escalation** ([15](../images/walkthrough/15-B-urgent.png), [18](../images/walkthrough/18-D-warning-in-added-details.png), [25](../images/walkthrough/25-F-claude-unavailable.png)) | The urgent message at once for heart-attack signs and for serious-infection signs added later; routine questions paused; 112 named; "do not drive yourself" | The box is labelled "Urgent-state preview"; the 20 rules are approved by the owner, not reviewed by a doctor | **With Claude unavailable, no screening at all: warning signs get "service unavailable"** | Strong and fast when it works | **P0 safety fix (P2): screening without the language model**; clinical review of the rules (P3) |
| **Possible conditions and their order** ([12](../images/walkthrough/12-A-result.png)) | A closest match and further possibilities, with the details that fit and those that need clarification; "no likelihood is implied" | The classifier knows 49 conditions (23 of them possible explanations); the other 727 are ordered by the knowledge base alone; names shown as stored ("gerd") | | A sensible order in case A | Display names for conditions; measured quality on an external case set (M6.2, M6.3) |
| **Explanations and citations** ([13](../images/walkthrough/13-A-supporting-information.png)) | Each explanation says why the details are linked | Descriptions are long encyclopedia-style text | **The "source" shown is an internal data file** ("archive(16).zip/symptom_Description_820_verified_v5.csv"), with "No link was supplied for this source" | Not a source a person can read or trust | Sourced, plain-language descriptions with readable citations (E2E1g4) |
| **Too little information, uncertain result** ([31](../images/walkthrough/31-H-result.png)) | "There isn't enough information yet to suggest an explanation. This is an incomplete result, not a reassuring one." | "Urgency not assessed… does not mean low urgency" is shown even when screening ran and found nothing | Common complaints such as lower back pain with leg pain find no condition | Honest but often empty | Coverage of common complaints; wording of "no warning sign found" (clinical decision) |
| **Consultation summary** ([14](../images/walkthrough/14-A-consultation-summary.png)) | Reviewed before printing or copying; what was reported, denied, unclear; the next step | Says "No follow-up answers recorded in this session" while the service's text below lists the answer | | Useful to take to a doctor | Labels "Design demo · Sample information" removed in live use; the contradiction fixed |
| **History, retention, deletion** ([21](../images/walkthrough/21-history.png), [22](../images/walkthrough/22-privacy-settings.png), [28](../images/walkthrough/28-delete-receipt.png), [29](../images/walkthrough/29-deleted-conversation-opened.png)) | Deletion from the privacy page with a receipt; a deleted conversation cannot be opened; 30-day retention in the store | Saved history is off by default, and deletion covers only "assessments from this visit" | **A person cannot find or delete yesterday's conversation**, though the terms promise both; reopening a conversation does not show its earlier messages | Confusing: the terms say one thing, the screens another | Find and delete every own conversation (M6.4); retention policy no longer "a draft" |
| **Reviewer workspace** ([23](../images/walkthrough/23-review-overview.png), [24](../images/walkthrough/24-review-rules.png)) | Opened to a reviewer only; overview of every list in plain words; decisions saved under the reviewer's name | | | A non-technical reviewer can follow it | |
| **A dependency down** ([25](../images/walkthrough/25-F-claude-unavailable.png)) | Fails fast (about 1.5 s), says no result was produced, keeps the text, offers "Try again" | | No safety advice and no urgency screening without Claude | The person is left without guidance | Screening and a safety message that do not depend on the language model (P2) |

## What should change before the pilot, in order

1. **Urgency screening without the language model** (case F). Warning signs written while Claude is unavailable get no
   urgent message. Read the person's own words against the rules' terms when the model fails, and always show the
   safety advice. A P0 safety fix, first in P2.
2. **Readable sources and descriptions** (case A). Replace internal file names with authoritative, linked sources and
   plain-language descriptions (E2E1g4).
3. **Deletion and history as the terms promise** (cases A to G). Every own conversation can be found and deleted (M6.4).
4. **Questions that do not repeat and that reach severity, duration and change** (cases A, C, H): E2E1f3c3 and P2,
   with the thresholds left to clinical review.
5. **Live-mode wording**: remove "design demo", "sample information", "preview" and "draft" from screens that show the
   real service; display names for conditions ("gerd").
6. **Coverage of common complaints** (case H): lower back pain with leg pain found no condition.

## How a consultation flows through the system

```mermaid
flowchart LR
  subgraph Person["The person's browser"]
    WEB["Web app (React, port 5173)"]
  end
  subgraph MCPC["An AI assistant (optional)"]
    MCPCL["MCP client"]
  end
  ZIT["Identity provider (Zitadel, 8085): accounts, sign-in, roles"]
  subgraph API["Assessment service (FastAPI, port 8000)"]
    AUTH["Token check and caller ownership"]
    URG["Urgency engine: 20 approved rules, run on every message and correction"]
    ENG["Question engine and possible explanations (knowledge base)"]
    CLS["Trained classifier (49 conditions, orders the possibilities it knows)"]
    EXP["Explanations with evidence"]
  end
  MCPS["MCP server (port 8100): the same service as tools"]
  CLAUDE["Claude (Anthropic API): reads free text, writes explanations"]
  PG[("PostgreSQL: knowledge, releases, reviews, consent, audit, learning copies")]
  CAS[("Cassandra: conversations, 30-day retention")]
  BUNDLE["Serving bundle (file): the published rules, mapping and texts"]

  WEB -- sign in --> ZIT
  WEB -- REST with token --> AUTH
  MCPCL --> MCPS --> AUTH
  AUTH --> URG
  AUTH --> ENG
  ENG --> CLS
  ENG --> EXP
  URG -. reads .-> BUNDLE
  ENG -. reads .-> BUNDLE
  AUTH -- free text --> CLAUDE
  EXP -- explanation request --> CLAUDE
  AUTH <--> CAS
  AUTH <--> PG
```

```mermaid
sequenceDiagram
  participant P as Person (web app)
  participant A as Assessment service
  participant C as Claude
  participant S as Cassandra
  participant D as PostgreSQL
  P->>A: sign in (token from Zitadel), consent
  P->>A: new consultation, free text
  A->>C: read the text against the vocabulary (cached)
  C-->>A: details found, reply in plain words
  A->>A: urgency rules on every detail
  A->>S: store the conversation
  alt a warning sign
    A-->>P: urgent message, routine questions paused
  else no warning sign
    A-->>P: details to confirm, next question
    P->>A: answers, corrections (each re-screened)
    P->>A: ask for the result
    A->>A: possible explanations (knowledge base, classifier order)
    A->>C: explanation of each, with its evidence
    A-->>P: result, explanations, summary
  end
  A->>D: audit record, anonymised learning copy (consented)
  Note over A,C: If Claude fails today: "service unavailable", no screening (case F)
```

## How to see it yourself

The stack as it runs now (`pnpm dev:signin` on 5173, the API on 8000). Open `http://localhost:5173`, choose "Start
symptom check", create an account with an invented address, and type case A, B or D above. Every screenshot in this
document can be repeated that way; the failure case needs the API restarted without access to Anthropic.
