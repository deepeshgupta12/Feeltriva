# Intended use, target population, exclusions and limitations (M6.1, draft)

> A draft for the owner's decision, 2026-12-23 (decision E193). It records what the product already says and does, and
> lists the decisions only the owner can take. Nothing in it is a legal or regulatory conclusion, and none of it is in
> force until the owner signs it. It bounds the rest of the pilot work: urgency gaps (P2), privacy (M6.4), the case set
> (M6.2) and the go-live decision (M6.7).

## What the product says today

- **Terms and consent** (version 2, approved by the owner, E156): Feeltriva asks about symptoms and tells the person
  which condition best matches what they described, with the details that fit and the sources behind it, and suggests
  what they could do next; it is not a doctor's diagnosis; someone who may be seriously ill or in danger should not wait
  for the check. Who it is for: **adults aged 18 or over, in India, answering about themselves.**
- **Every result** says it is provisional, not a diagnosis, to be shown to a doctor, with 112 for emergencies.
- **Language:** English.

## Proposed statement (for the owner to accept, change or reject)

> Feeltriva is an information tool for adults in India who want to organise their symptoms before speaking to a health
> professional. A person describes their symptoms in English, answers follow-up questions, and receives a summary of
> what they reported, any warning signs that need urgent care, and possible explanations to discuss with a doctor. It
> does not diagnose, does not recommend or adjust treatment or medicines, and does not replace a consultation or
> emergency care.

## Target population (proposed)

Adults aged 18 or over, living in India, reading and writing English, describing their own current symptoms.

## Exclusions (proposed; each a decision)

| Group or use | Today | Proposal |
|---|---|---|
| Under 18 | The context step lets a person say "Me, and I'm not an adult yet" | Not served: a clear message to see a doctor, with emergency advice |
| Answering for someone else (a child, a person cared for) | Offered in the context step | Not served in the pilot |
| Pregnancy | Two urgency rules mention bleeding in pregnancy; nothing else is adapted | Served with the urgency rules only, or not served in the pilot: a clinical decision |
| An emergency in progress | The urgency rules and the consent text point to 112 | Kept; never a reason to continue the check |
| Mental health crisis, thoughts of self-harm | Rule 10 shows an emergency message (with 14416) | Kept; the clinician to review the wording |
| Chronic disease management, medicines, test results | Not offered | Out of scope |
| Languages other than English | Not offered | Out of scope for the pilot |

## Limitations to state to users (from what was measured)

- Possible explanations come from a knowledge base of 750 conditions built from data sources whose groupings were not
  reviewed by a clinician; common complaints may find no match (walkthrough case H).
- A trained classifier orders only 23 of the 750; it was tested on synthetic patients, not on real ones.
- Urgency screening uses 20 rules approved by the owner and not yet reviewed by a doctor, and today it does not work
  when the language model is unavailable (being fixed in P2).
- Not clinically validated.

## Decisions required from the owner

1. **The statement** above: accept, change or reject.
2. **The exclusions** in the table, one by one (under 18, someone else, pregnancy).
3. **The named responsible person** for the product's clinical content (D-C2): the doctor already named, or another
   qualified clinician; the name stays in the private database.
4. **Regulatory position in India**: whether the product is regulated as software in the sense of India's medical
   device rules, and what that requires before a pilot. This is a legal assessment for the owner; the engineering
   facts (what the software does and does not do) are above.
5. **Data residency**: whether data must stay in India (bears on the deployment region, P6).
6. **Who the pilot's authorised users are**, and how they are invited.
