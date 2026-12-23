# Clinical responsibility and review (milestone 2)

> Prepared on 2026-12-23 for the owner (decision E196). It describes the role of the responsible clinician and how
> clinical review works. **No clinician has been appointed by this document**, and no clinical approval is recorded in
> it. The appointment and every approval are the owner's and the clinician's.

## The arrangement today (D-C2), as a reference only

- The owner named a doctor on 2026-11-25. That doctor approved lists of the stored knowledge, and the assistant entered
  those approvals (E102, E103). The name is kept in the private database only.
- The urgency rules were drafted by the engineering assistant and approved by the owner (E39, E78), **not** by that
  doctor.
- It is **not** assumed that this doctor has accepted responsibility for the product or approved its clinical
  behaviour (owner's instruction, E194).

## The responsible clinician's role (proposed, for the owner to confirm)

| Area | Responsibility |
|---|---|
| Urgency screening | Approve, amend or reject each of the 20 rules, their levels and wording, and the decisions U1 to U15 in `review/clinical_review_package.md` |
| Urgency vocabulary | Approve, amend or reject each proposed everyday expression (`review/urgency_vocabulary.md`) |
| Clinical content | Approve condition descriptions and their sources before they are shown (E2E1g4); approve answer counts and suggested places (E2E1f3c3) |
| Scope | Advise on the exclusions (under 18, someone else, pregnancy) and the wording shown to excluded people |
| Evaluation | Label the external case set (M6.2) and adjudicate cases the urgency evaluation marks for a clinician |
| Incidents | Review any safety report from the pilot, and decide whether to pause it |
| Release | Sign the clinical part of the go-live decision (M6.7) |

## Qualifications and independence (proposed)

A registered medical practitioner in India, with experience in emergency or general practice; independent of the
engineering work on the rules; a written conflict-of-interest statement. The owner decides.

## How a clinical decision is recorded

1. The clinician completes the structured form (approve, amend or reject, with a rationale) in the review package, or
   decides in the review workspace, where each decision is saved under the reviewer's name with a note and the time.
2. An amended rule or vocabulary is a new file with a new fingerprint (SHA-256): it is stored pending, decided again and
   published as a new numbered release; the previous release can be restored.
3. The decision register records each clinical decision beside the item it changes. The engineering team never records
   an approval on the clinician's behalf, nor does the owner on behalf of the clinician.

## Before any patient-facing use

- The responsible clinician appointed by the owner, in writing.
- The 20 rules and decisions U1 to U15 decided by the clinician.
- The external case set labelled and the held-out evaluation done (M6.2, M6.3).
- The regulatory assessment completed (`REGULATORY_ASSESSMENT_INDIA.md`).
- The go-live decision recorded by the owner (M6.7).
