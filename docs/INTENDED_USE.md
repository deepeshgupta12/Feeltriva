# Intended use, target population, exclusions and limitations (M6.1)

> **Engineering version, approved by the owner on 2026-12-23 as the working scope for engineering and pilot
> preparation, subject to clinical and regulatory review** (decision E194). Not in force for real patients: the formal
> regulatory assessment (`REGULATORY_ASSESSMENT_INDIA.md`) and the clinical approval (`CLINICAL_RESPONSIBILITY.md`) come
> first. Nothing in it is a legal or regulatory conclusion.

## What the product says today

- **Terms and consent** (version 2, approved by the owner, E156): Feeltriva asks about symptoms and tells the person
  which condition best matches what they described, with the details that fit and the sources behind it, and suggests
  what they could do next; it is not a doctor's diagnosis; someone who may be seriously ill or in danger should not wait
  for the check. Who it is for: **adults aged 18 or over, in India, answering about themselves.**
- **Every result** says it is provisional, not a diagnosis, to be shown to a doctor, with 112 for emergencies.
- **Language:** English.

## Intended-use statement (approved for engineering)

> Feeltriva is an information tool for adults in India who want to organise their symptoms before speaking to a health
> professional. A person describes their own current symptoms in English, answers follow-up questions, and receives a
> summary of what they reported, any warning signs that need urgent care, and possible explanations to discuss with a
> doctor. It does not diagnose, does not recommend or adjust treatment or medicines, and does not replace a consultation
> or emergency care.

## Target population

Adults aged 18 or over, in India, using English, describing their own current symptoms.

## Exclusions and scope (decided 2026-12-23)

| Group or use | Decision | What the product does (milestone 2) |
|---|---|---|
| Under 18 | Excluded from routine assessment | A clear explanation; emergency guidance stays available |
| Answering for someone else | Excluded from the initial pilot | A clear explanation; emergency guidance stays available |
| Pregnancy | Excluded from routine assessment pending clinical review | A clear explanation; emergency guidance stays available |
| Emergency situations | Safety guidance and escalation remain accessible | Urgency screening runs for everyone, excluded or not |
| Mental health emergencies | Safety escalation retained, subject to clinical review | Rule 10 (112, Tele MANAS 14416) for everyone |
| Medicines and prescriptions | Out of scope | Not offered |
| Treatment recommendations | Out of scope | Not offered |
| Chronic disease management | Out of scope | Not offered |
| Laboratory report interpretation | Out of scope | Not offered |
| Languages other than English | Out of scope for the pilot | Not offered |
| Pilot access | Invitation-only, authorised accounts | Public registration disabled for the pilot |

## Limitations to state to users (from what was measured)

- Possible explanations come from a knowledge base of 750 conditions built from data sources whose groupings were not
  reviewed by a clinician; common complaints may find no match (walkthrough case H).
- A trained classifier orders only 23 of the 750; it was tested on synthetic patients, not on real ones.
- Urgency screening uses 20 rules approved by the owner and not yet reviewed by a doctor. Without the language
  model it recognises only the wording the vocabulary holds; other everyday wording needs the reviewed vocabulary (P7).
- Not clinically validated.

## Still open

1. The responsible clinician: to be confirmed by the owner (`CLINICAL_RESPONSIBILITY.md`).
2. The regulatory position in India: the owner's legal assessment (`REGULATORY_ASSESSMENT_INDIA.md`).
3. Data residency: India preferred; the data flow and what is processed outside India are in `DATA_RESIDENCY.md`.
4. Who the pilot's authorised users are, and who invites them.
