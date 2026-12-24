# Terms, privacy details, learning copy and deletion: a consistency review (milestone 1C)

> Prepared on 2026-12-23 for the owner (decision E197). It sets the approved texts (terms `consent-in-en-2`, privacy
> details `privacy-in-en-1`) beside what the product now does. **No approved wording has been changed and no record
> deleted**; every amendment below is a proposal for the owner's approval.

## What the product does now (as built and tested)

| Topic | Behaviour |
|---|---|
| Learning copy | Made for every conversation under terms version 2 ("by continuing"), whatever `training_consent` the API receives; kept after the conversation is deleted |
| Excluded people (under 18, someone else, pregnancy) | Since E197: their words are never sent to the model, their message text is not kept (only the details screening needs, for 30 days), and they add nothing to the learning copy; emergency guidance and urgency screening stay |
| Messages read by words only | Kept encrypted like every message; read by the model at the next change, unless the person is excluded |
| Deletion by the person | Possible for every conversation of the person, kept in the list or not, from any visit (milestone 3a, E198) |
| Pregnancy | Asked as an optional question since milestone 2 |

## Inconsistencies found

| No. | Approved text says | The product does | Proposed amendment (for approval) |
|---|---|---|---|
| P1 | Terms: "You can delete it yourself at any time before that." | A person could delete only the conversations of the current visit | Fixed in the product (milestone 3a, E198); the text is unchanged |
| P2 | Terms: "your conversation is used to improve Feeltriva" | Not for excluded people (E197) | Terms, new sentence under "How your conversation improves Feeltriva": "If the check is not for you, what you write is used only to check for warning signs, and not to improve Feeltriva." |
| P3 | Privacy details: "What you write is sent to Anthropic …" | Not for excluded people; not when the words alone meet an emergency rule or the model is unavailable (read later when it is back) | Privacy details, "Who else handles it": add "If the check is not for you, nothing you write is sent to Anthropic. When Anthropic cannot be reached, your message is checked for warning signs on our own systems and sent when it can be reached again." |
| P4 | The API and the MCP tool offer `training_consent` as "the user's separate choice … leave it false unless they said so" | Version 2 makes the learning copy by continuing; `training_consent: false` does not stop it | Either remove the parameter's description as a choice, or honour it; the owner's decision (it changes what "consent" means under the terms) |
| P5 | Privacy details: the learning copy "is kept and used … also after the conversation is deleted" | Kept with no end date | Decide a retention period for the learning copy (for example, until the release it trained is retired, or a fixed number of years), and state it |
| P6 | Terms: deleting is "how you take back your agreement", and the copy is kept | As written | A legal question for the owner: whether keeping a de-identified copy after withdrawal is compatible with the personal-data law that applies |
| P7 | Privacy details: "Copies of conversations in our backups are deleted when they are 30 days old." | The privacy settings page says backups follow a retention policy "which is still a draft" | Align the page with the approved privacy details (BUG-078) |
| P8 | Privacy details, "What we collect": what you write, answers, age, other details | Pregnancy status is now asked (optional) | Add "whether you are or could be pregnant, if you choose to say" |
| P9 | Privacy details: "It handles them on our behalf, outside India." | The owner prefers India-resident processing; no approval for real patient data yet (E197) | Unchanged until the processing decision; see `DATA_RESIDENCY.md` |

## When an excluded person's information would reach an outside model

Never, since E197: the service does not send their messages or answers to any model, and does not read them later.
Their screening uses the word matcher on our own systems only. Before E197 their messages were sent like anyone else's;
no real excluded person used the product.

## Decisions for the owner

1. Approve, amend or reject P2, P3 and P8 (new sentences), and P7 (page wording).
2. Decide P4 (what `training_consent` means) and P5 (retention of the learning copy).
3. Assess P6 (keeping the copy after withdrawal) legally.
