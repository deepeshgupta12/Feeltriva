# Rules version 3.1 against the frozen reference labels: development results

> Written by `python -m feeltriva_ingestion.medlineplus_measure_three --version 3.1` (E2E1g3d1.1, decision E183). **Development results, not an independent evaluation**: version 3.1 was written from version 3's misses on these very labels and from the owner's independent verification of version 3, and its author read every status it changed. An engineering review of what a source states, not a clinical validation. Nothing was sent; nothing was changed.

- The baselines were checked first: the pinned setting of E180 and all 399 rules-1 and rules-2 readings of the 133 reference rows reproduced (E181). Version 3.1 (`medlineplus-rules-3`, `medlineplus-rules-3.1`) is read from its stored rows, each reproduced by re-reading the pinned file, with its pinned other names (1); every one of the 376 relationships has its stored reading (E183).

## Direct relationship identification

| Configuration | Scored | TP | FP | FN | Precision (of said) | Recall (of true) | F1 | Weighted recall (95 % interval) | Weighted F1 |
|---|---|---|---|---|---|---|---|---|---|
| rules-2 with approved other names | 117 | 42 | 0 | 25 | 100.0 % (42) | 62.7 % (67) | 77.1 % | 43.4 % (32.5 % to 58.4 %) | 60.5 % |
| rules-3 with approved other names | 117 | 55 | 0 | 12 | 100.0 % (55) | 82.1 % (67) | 90.2 % | 58.1 % (43.5 % to 77.8 %) | 73.5 % |
| rules-3.1 with approved other names | 117 | 55 | 0 | 12 | 100.0 % (55) | 82.1 % (67) | 90.2 % | 58.1 % (43.5 % to 77.8 %) | 73.5 % |

## Evidence detection

| Configuration | Scored | TP | FP | FN | Precision (of said) | Recall (of true) | F1 | Weighted recall (95 % interval) | Weighted F1 |
|---|---|---|---|---|---|---|---|---|---|
| rules-2 with approved other names | 117 | 53 | 0 | 34 | 100.0 % (53) | 60.9 % (87) | 75.7 % | 33.4 % (25.9 % to 44.5 %) | 50.1 % |
| rules-3 with approved other names | 117 | 61 | 0 | 26 | 100.0 % (61) | 70.1 % (87) | 82.4 % | 39.5 % (31.3 % to 51.6 %) | 56.6 % |
| rules-3.1 with approved other names | 117 | 61 | 0 | 26 | 100.0 % (61) | 70.1 % (87) | 82.4 % | 39.5 % (31.3 % to 51.6 %) | 56.6 % |

## Every reference row whose status version 3.1 changes

| Row | Set | Relationship | Label | Version 2 | Version 3 | Version 3.1 |
|---|---|---|---|---|---|---|

## The five relationships kept for a person's decision

Their relationships stay pending; the readings below decide nothing.

| Row | Relationship | Label | Version 2 | Version 3 | Version 3.1 |
|---|---|---|---|---|---|
| R009 | bronchospasm / acute asthma exacerbation — exacerbation of — asthma | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R060 | juvenile rheumatoid arthritis — subtype of — arthritis | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R069 | obsessive-compulsive disorder — subtype of — anxiety disorder | Ambiguous | directly_supported | ambiguous | ambiguous |
| R118 | acute copd exacerbation / infection — exacerbation of — chronic obstructive pulmonary disease | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R129 | transient ischemic attack — subtype of — stroke | Ambiguous | directly_supported | ambiguous | ambiguous |

## The regression rows (not in the scores)

| Row | Relationship | Version 2 | Version 3 | Version 3.1 |
|---|---|---|---|---|
| R001 | colorectal cancer — subtype of — cancer | directly_supported | directly_supported | directly_supported |
| R098 | cervical cancer — subtype of — cancer | directly_supported | directly_supported | directly_supported |
| R104 | hiv (initial infection) — stage of — hiv/aids | directly_supported | directly_supported | directly_supported |
| R113 | thyroid cancer — subtype of — cancer | directly_supported | directly_supported | directly_supported |

## The share of each correction of version 3.1

Each evaluation row re-read in memory with one correction taken out (nothing stored); a negative number of false positives removed is false positives the correction prevents:

| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Rows read differently |
|---|---|---|---|---|
| negation | 0 | 0 | 0 | 0 |
| plural | 0 | 0 | 0 | 0 |
| pronoun | 0 | 0 | 0 | 0 |

## The share of each new pattern of version 3, read with the corrections

| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Rows read differently |
|---|---|---|---|---|
| a type of y called x | 0 | 0 | 0 | 0 |
| x, a type of y | 1 | 0 | 0 | 1 |
| types of y, including x | 2 | 0 | 2 | 2 |
| kinds of y: such as x | 2 | 0 | 2 | 2 |
| x or other y | 1 | 0 | 1 | 1 |
| other y, such as x | 1 | 0 | 1 | 1 |
| x is the name for y | 1 | 0 | 1 | 1 |
| y, including: x | 1 | 0 | 0 | 1 |
| x is like y | 0 | 0 | 0 | 0 |
| similar to y is x | 0 | 0 | 0 | 0 |
| x is not the same as y | 0 | 0 | 0 | 0 |

## What version 3.1 still misses, by cause

- **direct relationship identification**: 0 false positive(s), 12 false negative(s) — by cause: contextual interpretation 7; missing terminology 4; unsupported sentence structure 1; missing source coverage 0
  - FN R004 subarachnoid hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R034 intracerebral hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R106 septic arthritis — subtype of — arthritis: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R125 coronary atherosclerosis — subtype of — heart disease: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
- **evidence detection**: 0 false positive(s), 26 false negative(s) — by cause: contextual interpretation 20; missing terminology 4; unsupported sentence structure 2; missing source coverage 0
  - FN R007 postpartum depression — subtype of — depression: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R018 pericarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R026 dermatitis — subtype of — skin disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R037 otitis media — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R048 cardiac arrest — subtype of — arrhythmia: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R049 inflammatory_bowel_disease — subtype of — intestinal disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R054 anxiety — subtype of — anxiety disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R056 endocarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R062 scabies — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R068 meniere disease — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R073 chalazion — subtype of — stye: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R075 otosclerosis — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R078 aortic valve disease — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R084 viral pharyngitis — subtype of — pharyngitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R085 systemic lupus erythematosus — subtype of — connective tissue disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R091 cardiac arrest — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R105 contact dermatitis — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R124 aplastic anemia — subtype of — anemia: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together

## Other names proposed for version 3 and read with 3.1, pending the owner's decision

Each is for one condition only and is used once approved (E2E1g3c2); read here in memory:

- "allergic disease" for allergy (ali_9491b5c403aaa9fe706b): R109 no_evidence_found → directly_supported (label Directly supported)
- "cervix disorder" for cervical disorder (ali_b1ee77d6ccd5b8c8be05): R076 no_evidence_found → directly_supported (label Directly supported)
- "skin disease" for skin disorder (ali_efaf64bf79ec3988f2ba): R065 no_evidence_found → directly_supported (label Directly supported)
- "thyroid condition" for thyroid disease (ali_ae78a0aa5997813bc676): R079 no_evidence_found → directly_supported (label Directly supported)

## All 376 relationships, version 3 as stored

- no evidence found 303, directly supported 63, partially supported 8, ambiguous 2

## All 376 relationships, version 3.1 as stored

- no evidence found 303, directly supported 63, partially supported 8, ambiguous 2

## The population for the independent evaluation (E2E1g3d2), version 3.1 as stored

- Outside the 133 reference rows: 243 relationships; no evidence found 237, directly supported 4, partially supported 2.
- Every positive reading (6), to be labelled in full:
  - rel_0a4dd12d0a3197213d33 ulcerative colitis — subtype of — inflammatory_bowel_disease: directly_supported
  - rel_72737fd2e737bec7a1c0 cardiomyopathy — subtype of — heart disease: directly_supported
  - rel_ad9dfc358c99c8c1dac9 ovarian cancer — subtype of — cancer: partially_supported
  - rel_d77d7ac099622abd0776 endometrial cancer — subtype of — cancer: partially_supported
  - rel_df1e6dfcba1f53e7a63a thyroid cancer — subtype of — thyroid disease: directly_supported
  - rel_f2098e2ec49c27f8088d metabolic_syndrome — subtype of — metabolic disorder: directly_supported
- The readings without evidence, by what MedlinePlus has (the strata of a random draw): topic for neither 25, topic for one 122, topics for both 90.

## Passages: the reviewer's passages against each version's passages

Evaluation rows labelled directly or partially supported or contradicted (87). Each of the reviewer's quotations (separated by ` || `) is compared, word for word, with the version's passages that state something of the proposal (supporting, contradicting or comparing). A quotation is complete when all its words lie in order inside one passage, read alone or after the line that leads its list. A partial overlap is a passage lying inside a quotation when no quotation is complete. The pages agree when every page the reviewer gives is a page of those passages. The stance agrees when a passage that matches, completely or in part, has the stance of the label (supporting for directly or partially supported, contradicting for contradicted).

| Configuration | One quotation complete, passage alone | One quotation complete, with its list line | Every quotation complete, passage alone | Every quotation complete, with its list line | Partial overlap only | No overlap | Every page given among the version's | Stance agrees | Of |
|---|---|---|---|---|---|---|---|---|---|
| rules-2 with approved other names | 31 | 37 | 25 | 31 | 6 | 44 | 40 | 43 | 87 |
| rules-3 with approved other names | 40 | 50 | 32 | 42 | 7 | 30 | 53 | 57 | 87 |
| rules-3.1 with approved other names | 40 | 50 | 32 | 42 | 7 | 30 | 53 | 57 | 87 |

## Passages lost and gained from version 3 to version 3.1 (the frozen 376)

- Lost: 1 passage(s) in 1 relationship(s); gained: 1 in 1. A lost passage is a regression even where the status stays.

- lost: alzheimer disease — subtype of — dementia (supports): "There is no cure for most types of dementia, including Alzheimer's disease and Lewy body dementia." (https://medlineplus.gov/dementia.html)
- gained: hay fever — subtype of — allergy (supports): "Having asthma or other allergies, such as hay fever." (https://medlineplus.gov/foodallergy.html)
