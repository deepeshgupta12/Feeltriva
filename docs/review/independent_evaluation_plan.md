# The independent evaluation of the MedlinePlus evidence: revised plan (E2E1g3d2)

> Written in E2E1g3d1.1 (decision E183), after rules version 3.1 was frozen. A plan for the owner's decision; nothing
> in it has been built or drawn. An engineering evaluation of what a source states, **not a clinical validation**.

## 1. What is evaluated, frozen before anything is drawn

- **Rules version 3.1** (`medlineplus-rules-3.1`), as stored at the commit that adds this plan: its readings of all 376
  relationships from the MedlinePlus file of 2026-12-19 (SHA-256 `4b69ce9fea96…`), the mapping release
  `mapping-lexical-0.r2` (SHA-256 `0a45da267c8e…`) and one approved other name ("acute HIV infection"). The four other
  names still pending are not used.
- Rules versions 1, 2 and 3 are measured beside it on the same new labels, each as stored.
- No rule changes until the new labels are back and measured.

## 2. The population, recalculated after the freeze

The 133 relationships of the first reference sample are left out: they were used to write rules 2, 3 and 3.1.

| Outside the 133, as rules 3.1 reads them | Relationships |
|---|---|
| Directly supported | 4 |
| Partially supported | 2 |
| No evidence found | 237 |
| **Total** | **243** |

The 237 without evidence, by what MedlinePlus has: a topic for neither condition 25, for one 122, for both 90.

**Six positive readings cannot measure precision.** The rule of E179 reports a precision only with at least 10 cases
behind it, and that rule is kept. Even with all six labelled, precision is "unavailable". New relationships are
needed (section 4).

## 3. What is drawn from the 243

1. **All six positive readings**, labelled in full: a supplementary precision check. Their readings have been seen by
   the extractor's author, which the report will state.
2. **A random draw of 100 of the 237 without evidence**, stratified by what MedlinePlus has and proportional to it:
   11 with a topic for neither condition, 51 for one, 38 for both. Each stratum's weight in the estimates is its
   population over its draw. The seed is recorded before the draw, and the draw is frozen before labelling.

## 4. Relationships nobody has seen, for precision

To reach a precision that can be reported, the evaluation needs relationships the author has not read. The aim is at
least 30 positive readings in all; 10 is the minimum, and 30 narrows the interval to a useful width. Candidates, in
order of preference:

1. **MONDO's pairs through every approved link**, left out in E174: 714 pairs beyond the 362 proposed. Many are
   absurd (measles a subtype of yeast infection), which is a fair test of precision. Most of them will read as no
   evidence.
2. **Pairs of conditions linked to one MONDO term** (172), also left out in E174.
3. If these give too few positive readings, a third source of relationships chosen with the owner (for example the
   parent and child entries of another vocabulary already held offline). Its licence and use are checked first.

The procedure keeps them unseen:
- the candidates are added as pending relationships of a separate evaluation batch, named as such and never approved
  by this work;
- the four rules versions read them offline and store their readings, and only counts are looked at;
- every positive reading of the batch is drawn, and a stratified random sample of its negatives, with the seed
  recorded first;
- nobody involved in writing the rules opens a passage before the labels are back.

If the batch still gives fewer than 10 positive readings, precision is reported as unavailable. The rule is not loosened.

## 5. Who labels

- **Primary labeller: an independent clinician or qualified medical reviewer**, working from a blinded file like the
  first. The file has the two conditions, the proposed relation and the text of their MedlinePlus pages; it has no
  reading of any rules version. The six labels are the same as before.
- **Secondary: an AI reviewer**, as a separate engineering assessment in a file of its own. It is never merged into
  the primary labels.
- **The extractor's author is excluded** from labelling.
- Each file is frozen on arrival by its SHA-256 and never changed. Agreement between the two labellers is reported
  (Cohen's kappa). A disagreement is settled by a person and recorded beside the original labels, which stay as they
  are.

## 6. What is reported

- For each rules version, on the same labels:
  - direct identification and broader evidence detection;
  - unweighted, and weighted by the draw's strata;
  - 95 % intervals by a stratified bootstrap;
  - precision, recall and F1 each with its denominator, a measure with fewer than 10 cases behind it shown as
    unavailable.
- The confusion matrix, every false positive and false negative with its cause, and every status that differs between
  versions.
- The six supplementary positives, the regression cases and the labels out of the scores (ambiguous, undetermined),
  each shown apart.
- Disclosures:
  - the 243 were read by the extractor's author as readings, not labels;
  - the evaluation batch was not read;
  - who labelled, and their exposure.

## 7. What it does not do

It approves no relationship and no other name, downloads nothing, sends nothing outside, and changes nothing a patient
sees. A clinical validation by a qualified clinician remains separate and is required before any patient-facing use.
