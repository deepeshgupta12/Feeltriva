# Regulatory assessment for India: what the product does, and the questions to settle (milestone 2)

> Prepared on 2026-12-23 for the owner's legal assessment (decision E196). It sets out the engineering facts and the
> questions; **it is not legal advice and reaches no regulatory conclusion**. Describing Feeltriva as "informational"
> does not by itself settle its classification (owner's instruction, E194). The instruments named below are listed for
> the owner to check against their current official texts; their summaries here are not authoritative.

## What the software actually does

| Function | Does it | Detail |
|---|---|---|
| Takes a person's description of symptoms | Yes | Free text in English, read by a language model and by a word matcher |
| Asks follow-up questions | Yes | Chosen by a deterministic engine from a reviewed knowledge base |
| Screens for warning signs and tells the person to seek urgent or emergency care | Yes | 20 deterministic rules; messages name 112 and Tele MANAS 14416 |
| Suggests possible explanations (conditions) | Yes | Up to three, from a knowledge base of 750 conditions, ordered partly by a trained classifier; "not a diagnosis" stated |
| Explains why a possibility was suggested, with sources | Yes | Explanations written by the language model from reviewed evidence |
| Produces a summary for a consultation | Yes | Reviewed by the person before printing or copying |
| Diagnoses, prescribes, recommends or adjusts treatment, interprets tests | No | Out of scope by the intended use |
| Connects to a doctor or a health record | No | |
| Stores health data | Yes | Conversations for 30 days; an anonymised copy for improving the product, with consent |

## Intended-use claims as written

The approved engineering statement (`INTENDED_USE.md`): an information tool for adults in India to organise their
symptoms before speaking to a health professional; no diagnosis, no treatment, no replacement for a consultation or
emergency care. Every result states it is not a diagnosis.

## Considerations for the owner's assessment

1. **Medical device status.** Whether software that screens for warning signs, advises urgent care and suggests possible
   conditions falls within the definition of a medical device (software included) under the Drugs and Cosmetics Act,
   1940 and the Medical Devices Rules, 2017, as extended by later notifications; and if so, its risk class and the
   licensing, registration and quality-management obligations (for example with the Central Drugs Standard Control
   Organisation). The suggestion of conditions and the urgency advice are the functions most likely to matter.
2. **Clinical claims and advertising.** What may be said about the product in the app and outside it, given that it is
   not clinically validated.
3. **Telemedicine.** Whether any guidelines for telemedicine practice apply, given that no practitioner is involved in a
   consultation.
4. **Personal data.** Obligations under the Digital Personal Data Protection Act, 2023 and the rules made under it
   (consent, notice, purpose, retention, rights of the person, breach reporting, processing outside India), and any
   remaining obligations under the Information Technology Act, 2000 for sensitive personal data such as health data.
5. **Consumer protection.** Any obligations for a free or paid digital service offered to the public in India.
6. **Liability and responsibility.** The role and responsibility of the responsible clinician and of the owner; terms of
   use and disclaimers.

## Outstanding questions for the owner

1. Is Feeltriva, as described above, a medical device in India? If yes, which class, and what must be in place before a
   pilot with real patients?
2. Does a controlled pilot with invited adults change the answer or the obligations?
3. Do the current terms (version 2) and privacy details meet the personal-data obligations, including consent to the
   anonymised learning copy and processing outside India (see `DATA_RESIDENCY.md`)?
4. What incident-reporting obligations would apply during the pilot?
5. What must the responsible clinician's written undertaking contain?

## What engineering will do with the answers

Record each decision in the decision register, change the product and its wording where required, and keep clinical
mode off for real patients until the assessment is complete (CLAUDE.md, E172).
