# Further sources of unseen relationships for the independent evaluation: an inventory (E2E1g3d2c3)

> Written in E2E1g3d2c3 (decision E188) for the owner's decision. Nothing was downloaded, nothing was added to the
> database or to an evaluation batch, and no candidate of these sources was read by any rules version. Counts were made
> read-only, offline, on 2026-12-22, from what is already held. An engineering proposal, not a clinical judgement.

## Why a further source

The independent sample has 9 positive readings in all: 6 in the existing population and 3 in the MONDO batch (E185).
Precision needs at least 10 positive readings in a population, and the target is 30. Populations are not combined, and
the threshold is not lowered. A further population of relationships no one has read is the only way to measure
precision.

## How the counts were made

- **Conditions:** those of the pinned mapping release `mapping-lexical-0.r2`. **Links:** the approved links of each
  vocabulary, read as the MONDO batch reads its links (E185).
- **Proposed relation:** a pair is proposed as *subtype of* when a code of one condition lies under a code of the
  other in the source's hierarchy, and as *the same condition* when both conditions are linked to one code.
- **Overlap:** a pair is counted as overlap when it is already among the frozen 376 (either direction) or in the MONDO
  batch of 880. "New" means outside both.
- **Expected yield:** the only estimate that reads nothing new is how rules-3.1, as stored, reads the pairs a source
  shares with the 376. Corrected in E190 (the owner's verification): only a pair the 376 propose with the same relation
  and direction is comparable ("y is broader than x" read as "x is a subtype of y"), and an ambiguous reading is not
  counted as positive. Those 376 are not a random sample (MONDO's exact-name proposals and the owner's pairs), so the
  estimate is high: the MONDO batch, built the same way, read 3 of its 880 as positive.

## The sources held offline

| Source (held as) | Conditions linked | Pairs | Among the 376 | In the MONDO batch | New | Of the overlap, read positive by rules-3.1 | Licence, as recorded |
|---|---|---|---|---|---|---|---|
| **HPO** hierarchy (`hp.json`, release 2026-09-01) | 495 | 718 (subtype 593, same term 125) | 84 | 30 | **604** (hierarchy 512, shared term 92) | 25 of 59 comparable (direct 23, partial 2; 1 ambiguous kept out); the other 25 of the 84 are different propositions (corrected in E190) | HPO licence: free to use with credit to the HPO Consortium, the version shown, the content and its relationships unchanged, and a statement that the product uses HPO |
| **MedlinePlus related topics** (the `related-topic` links of the pinned file) | 293 pages with a condition | 215 (no relation type) | 62 | 2 | **151** | 32 of 62 (direct 27, partial 4, ambiguous 1) | Health topic summaries not copyrighted under U.S. law; the file already in use |
| **ICD-11 MMS** code structure (approved links; the 730 cached WHO entities add no pair beyond the code structure) | 824 | 88 (subtype 40, same code 48) | 16 | 13 | **59** | 0 of 16 | CC BY-ND 3.0 IGO under WHO's terms of use (E56): relating ICD-11 to other classifications needs WHO's written agreement |
| **ICD-10** codes of the DDXPlus release (49 conditions) | 49 | 0 | 0 | 0 | 0 | — | CC BY 4.0 (the release) |
| **MONDO** beyond the batch | — | — | — | — | 0 | — | CC BY 4.0. Its hierarchy and shared terms over every approved link are already the batch |
| **SNOMED CT** (identifiers imported from MONDO, E62) | 501 | not countable | — | — | — | — | No SNOMED CT release is held, so there is no hierarchy |
| **LOINC 2.83**, the archives 11–16 | — | — | — | — | — | — | Laboratory tests and case data: no relation between conditions |

Overlap between the sources: HPO and ICD-11 share 17 pairs; HPO and the related topics share 33. Altogether 658 new
pairs from HPO and ICD-11, and 151 from the related topics.

## Suitability for an independent evaluation

1. **HPO: suitable, and the first choice.**
   - It is the largest held source of new pairs (604), and its hierarchy is independent of MedlinePlus and of the rules.
   - It proposes a relation type (subtype or same term), as the MONDO batch does.
   - Its overlap with the 376 reads well: 25 of the 59 comparable pairs positive (35 of 84 before the correction), against
     0 of 16 for ICD-11. Neither figure predicts the yield of the 604 new pairs.
   - Limits:
     - HPO describes phenotypes, so some links reach broad grouping terms, and a pair can be true in HPO without
       MedlinePlus stating it. Two conditions linked to one HPO term are not always the same condition, and the review
       will show which.
     - The licence asks that HPO's content and relationships be kept unchanged. An evaluation that reads them does
       not change them, but whether this use fits the licence is for the owner to confirm.
2. **MedlinePlus related topics: suitable as a supplementary population only.**
   - Its expected yield is high (32 of 62 in the overlap), because MedlinePlus links topics it writes about together.
   - It has no relation type, so each pair would need a type proposed from another source, or a type-free label (any
     relation stated). A positive reading here also tells little about other sources.
   - It is the publisher of the text being evaluated, so it must be reported apart and never pooled.
3. **ICD-11: not recommended on its own.**
   - It gives few new pairs (59), and its overlap reads no positive (0 of 16).
   - WHO's terms restrict tables relating ICD-11 to other classifications (E56). A batch of pairs between our
     conditions is not such a table, but it is close enough for the owner to decide first.
4. **ICD-10, SNOMED CT, LOINC and the archives: not suitable.** They give no pairs, or no hierarchy is held for them.

## Proposal, for the owner's approval

- Build an **HPO batch** the way the MONDO batch was built (E185):
  - offline, in a file of its own, never in the database or the catalogue;
  - pairs already among the 376 or in the MONDO batch, and pairs proposed more than once, left out and counted;
  - read in memory by the four frozen versions, with only counts looked at;
  - its SHA-256 pinned before a draw: every positive reading of any version, and a stratified random sample of the
    rest, with inclusion probabilities, as a third population reported apart;
  - its rows labelled by the same two reviewers in a further package.
- If the HPO batch still gives fewer than 10 positive readings, precision stays unavailable. The MedlinePlus related
  topics may then be added as a fourth population, reported apart, once the owner decides how its pairs get a type.
- Nothing is downloaded. Every source above is already held, and each needs the owner's approval before a batch is
  built from it. Rules-3.1, the four pending other names and the 376 pending relationships stay as they are.
