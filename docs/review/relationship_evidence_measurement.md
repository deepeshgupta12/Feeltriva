# The MedlinePlus extraction measured against the frozen reference labels

> Written by `python -m feeltriva_ingestion.medlineplus_measure` (E2E1g3c4, decision E179) from the stored readings of the MedlinePlus file of 2026-12-19. An engineering review of what a source states, **not a clinical validation**. Nothing was sent; nothing was changed.

## Disclosures: what was seen before measuring

- Pinned (E180): the MedlinePlus file `mplus_topics_compressed_2026-12-19.zip` (SHA-256 `4b69ce9fea96…`), the mapping release `mapping-lexical-0.r2` (SHA-256 `0a45da267c8e…`), the methods medlineplus-rules-1 and medlineplus-rules-2, and 1 other name(s) for configuration 3; a later download, release or decision does not change this measurement.
- The labels (133 rows, SHA-256 `60ac2efd5ce5…`, frozen on arrival) are by "ChatGPT (AI engineering review, prior exposure to some v1 results)": an AI-assisted engineering review; the reviewer had seen some rules-1 results before labelling (the owner's statement). They are measured as they are, never changed.
- Rules version 2 was written after its author (the assistant) had seen the labels, and its readings of all 376 relationships, the sample included, were read to find mechanical faults (E177). Its scores here may be optimistic; a second, independent evaluation is proposed below.
- The one approved other name ("acute HIV infection", E178) concerns a regression row only: on the evaluation set the two rules-2 configurations are expected to score the same.
- The strata come from rules-1: all of its directly and partially supported relationships were drawn, so unweighted measures over-represent them; the weighted estimates correct for it.

## Direct relationship identification

Evaluation set: 120 rows, of which 3 have a label out of the scores. Unweighted (a measure on fewer than 10 cases behind it is unavailable):

| Configuration | Scored | TP | FP | FN | TN | Precision (of said) | Recall (of true) | F1 |
|---|---|---|---|---|---|---|---|---|
| rules-1 | 117 | 27 | 0 | 40 | 50 | 100.0 % (27) | 40.3 % (67) | 57.4 % |
| rules-2 without other names | 117 | 42 | 0 | 25 | 50 | 100.0 % (42) | 62.7 % (67) | 77.1 % |
| rules-2 with approved other names | 117 | 42 | 0 | 25 | 50 | 100.0 % (42) | 62.7 % (67) | 77.1 % |

Weighted, an estimate over the 372 relationships outside the regression cases (weights directly supported 1, partially supported 1, no evidence, pages name both 1.32, no evidence, other 6.43; 95 % intervals, stratified bootstrap, 2000 draws):

| Configuration | Weighted TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| rules-1 | 27.0 | 0.0 | 81.0 | 100.0 % (100.0 % to 100.0 %) | 25.0 % (19.2 % to 33.3 %) | 40.0 % (32.3 % to 50.0 %) |
| rules-2 without other names | 46.9 | 0.0 | 61.2 | 100.0 % (100.0 % to 100.0 %) | 43.4 % (32.5 % to 58.4 %) | 60.5 % (49.0 % to 73.7 %) |
| rules-2 with approved other names | 46.9 | 0.0 | 61.2 | 100.0 % (100.0 % to 100.0 %) | 43.4 % (32.5 % to 58.4 %) | 60.5 % (49.0 % to 73.7 %) |

## Evidence detection

Evaluation set: 120 rows, of which 3 have a label out of the scores. Unweighted (a measure on fewer than 10 cases behind it is unavailable):

| Configuration | Scored | TP | FP | FN | TN | Precision (of said) | Recall (of true) | F1 |
|---|---|---|---|---|---|---|---|---|
| rules-1 | 117 | 36 | 0 | 51 | 30 | 100.0 % (36) | 41.4 % (87) | 58.5 % |
| rules-2 without other names | 117 | 53 | 0 | 34 | 30 | 100.0 % (53) | 60.9 % (87) | 75.7 % |
| rules-2 with approved other names | 117 | 53 | 0 | 34 | 30 | 100.0 % (53) | 60.9 % (87) | 75.7 % |

Weighted, an estimate over the 372 relationships outside the regression cases (weights directly supported 1, partially supported 1, no evidence, pages name both 1.32, no evidence, other 6.43; 95 % intervals, stratified bootstrap, 2000 draws):

| Configuration | Weighted TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| rules-1 | 36.0 | 0.0 | 139.1 | 100.0 % (100.0 % to 100.0 %) | 20.6 % (16.7 % to 26.4 %) | 34.1 % (28.7 % to 41.7 %) |
| rules-2 without other names | 58.5 | 0.0 | 116.5 | 100.0 % (100.0 % to 100.0 %) | 33.4 % (25.9 % to 44.5 %) | 50.1 % (41.1 % to 61.6 %) |
| rules-2 with approved other names | 58.5 | 0.0 | 116.5 | 100.0 % (100.0 % to 100.0 %) | 33.4 % (25.9 % to 44.5 %) | 50.1 % (41.1 % to 61.6 %) |

## The share of each rules-2 pattern

Each evaluation row re-read in memory from the cached file with one rules-2 pattern taken out (nothing stored), against rules-2 with approved other names. Taking none out must give the stored rules-2 reading again, and taking all of them out the stored rules-1 reading (the code still reads as those two methods did):

- Re-read with all rules-2 patterns: 120 of 120 rows equal the stored rules-2 reading.
- Re-read without all rules-2 patterns: 120 of 120 rows equal the stored rules-1 reading.

| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Evidence: FP removed |
|---|---|---|---|---|
| a definition | 3 | 0 | 3 | 0 |
| x and other y | 1 | 0 | 1 | 0 |
| y include x | 4 | 0 | 4 | 0 |
| y such as, like, including x | 5 | 0 | 7 | 0 |
| this stage is called x | 0 | 0 | 0 | 0 |

## Labelled ambiguous or unable to determine

Out of the scores. Read as directly supported where the reviewer was unsure: the extractor states more certainty than the reviewer.

| Row | Set | Relationship | Label | rules-1 | rules-2 without other names | rules-2 with approved other names |
|---|---|---|---|---|---|---|
| R009 | owner supplement | bronchospasm / acute asthma exacerbation — exacerbation of — asthma | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R060 | evaluation | juvenile rheumatoid arthritis — subtype of — arthritis | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R069 | evaluation | obsessive-compulsive disorder — subtype of — anxiety disorder | Ambiguous **(more certain than the reviewer)** | no_evidence_found | directly_supported | directly_supported |
| R118 | owner supplement | acute copd exacerbation / infection — exacerbation of — chronic obstructive pulmonary disease | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R129 | evaluation | transient ischemic attack — subtype of — stroke | Ambiguous **(more certain than the reviewer)** | no_evidence_found | directly_supported | directly_supported |

## Confusion matrix: rules-1

Evaluation set; labels down, statuses across.

| Label | directly supported | partially supported | contradicted | ambiguous | no evidence found |
|---|---|---|---|---|---|
| Directly supported | 27 | 8 | 0 | 0 | 32 |
| Partially supported | 0 | 1 | 0 | 0 | 19 |
| Contradicted | 0 | 0 | 0 | 0 | 0 |
| Ambiguous | 0 | 0 | 0 | 0 | 2 |
| No evidence found | 0 | 0 | 0 | 0 | 30 |
| Unable to determine | 0 | 0 | 0 | 0 | 1 |

## Confusion matrix: rules-2 without other names

Evaluation set; labels down, statuses across.

| Label | directly supported | partially supported | contradicted | ambiguous | no evidence found |
|---|---|---|---|---|---|
| Directly supported | 42 | 9 | 0 | 0 | 16 |
| Partially supported | 0 | 2 | 0 | 0 | 18 |
| Contradicted | 0 | 0 | 0 | 0 | 0 |
| Ambiguous | 2 | 0 | 0 | 0 | 0 |
| No evidence found | 0 | 0 | 0 | 0 | 30 |
| Unable to determine | 0 | 0 | 0 | 0 | 1 |

## Confusion matrix: rules-2 with approved other names

Evaluation set; labels down, statuses across.

| Label | directly supported | partially supported | contradicted | ambiguous | no evidence found |
|---|---|---|---|---|---|
| Directly supported | 42 | 9 | 0 | 0 | 16 |
| Partially supported | 0 | 2 | 0 | 0 | 18 |
| Contradicted | 0 | 0 | 0 | 0 | 0 |
| Ambiguous | 2 | 0 | 0 | 0 | 0 |
| No evidence found | 0 | 0 | 0 | 0 | 30 |
| Unable to determine | 0 | 0 | 0 | 0 | 1 |

## False positives and false negatives: rules-1

- **direct relationship identification**: 0 false positive(s), 40 false negative(s) — by cause: contextual interpretation 12; missing terminology 4; unsupported sentence structure 24; missing source coverage 0
  - FN R003 uterine cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R004 subarachnoid hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R008 goiter — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R010 atrial fibrillation — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R022 peptic ulcer disease — subtype of — ulcer: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R023 crohn disease — subtype of — inflammatory_bowel_disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R029 lung cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R034 intracerebral hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R036 hypothyroidism — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R038 endometrial cancer — subtype of — uterine cancer: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R051 heart failure — subtype of — heart disease: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R059 hyperthyroidism — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R081 cirrhosis — subtype of — liver disease: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R088 preeclampsia — subtype of — high blood pressure: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R093 vulvar cancer — subtype of — vulvar disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R094 scleroderma — subtype of — connective tissue disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R097 soft tissue sarcoma — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R099 multiple myeloma — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R106 septic arthritis — subtype of — arthritis: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R120 testicular cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R122 anorexia nervosa — subtype of — eating disorder: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R125 coronary atherosclerosis — subtype of — heart disease: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R127 marfan syndrome — subtype of — connective tissue disorder: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R130 pulmonary fibrosis — subtype of — interstitial lung disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
- **evidence detection**: 0 false positive(s), 51 false negative(s) — by cause: contextual interpretation 24; missing terminology 4; unsupported sentence structure 23; missing source coverage 0
  - FN R003 uterine cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R007 postpartum depression — subtype of — depression: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R008 goiter — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R010 atrial fibrillation — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R018 pericarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R023 crohn disease — subtype of — inflammatory_bowel_disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R026 dermatitis — subtype of — skin disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R029 lung cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R036 hypothyroidism — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R037 otitis media — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R048 cardiac arrest — subtype of — arrhythmia: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R049 inflammatory_bowel_disease — subtype of — intestinal disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R051 heart failure — subtype of — heart disease: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R053 psoriasis — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R054 anxiety — subtype of — anxiety disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R056 endocarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R059 hyperthyroidism — subtype of — thyroid disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R062 scabies — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R068 meniere disease — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R073 chalazion — subtype of — stye: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R075 otosclerosis — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R078 aortic valve disease — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R081 cirrhosis — subtype of — liver disease: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R084 viral pharyngitis — subtype of — pharyngitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R085 systemic lupus erythematosus — subtype of — connective tissue disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R091 cardiac arrest — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R093 vulvar cancer — subtype of — vulvar disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R094 scleroderma — subtype of — connective tissue disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R097 soft tissue sarcoma — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R099 multiple myeloma — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R105 contact dermatitis — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R120 testicular cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R124 aplastic anemia — subtype of — anemia: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R127 marfan syndrome — subtype of — connective tissue disorder: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R130 pulmonary fibrosis — subtype of — interstitial lung disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement

## False positives and false negatives: rules-2 without other names

- **direct relationship identification**: 0 false positive(s), 25 false negative(s) — by cause: contextual interpretation 10; missing terminology 4; unsupported sentence structure 11; missing source coverage 0
  - FN R004 subarachnoid hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R022 peptic ulcer disease — subtype of — ulcer: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R034 intracerebral hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R038 endometrial cancer — subtype of — uterine cancer: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R051 heart failure — subtype of — heart disease: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R088 preeclampsia — subtype of — high blood pressure: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R106 septic arthritis — subtype of — arthritis: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R122 anorexia nervosa — subtype of — eating disorder: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R125 coronary atherosclerosis — subtype of — heart disease: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
- **evidence detection**: 0 false positive(s), 34 false negative(s) — by cause: contextual interpretation 20; missing terminology 4; unsupported sentence structure 10; missing source coverage 0
  - FN R007 postpartum depression — subtype of — depression: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R018 pericarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R026 dermatitis — subtype of — skin disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R037 otitis media — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R048 cardiac arrest — subtype of — arrhythmia: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R049 inflammatory_bowel_disease — subtype of — intestinal disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R054 anxiety — subtype of — anxiety disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R056 endocarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R062 scabies — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R068 meniere disease — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R073 chalazion — subtype of — stye: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R075 otosclerosis — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R078 aortic valve disease — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R084 viral pharyngitis — subtype of — pharyngitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R085 systemic lupus erythematosus — subtype of — connective tissue disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R091 cardiac arrest — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R105 contact dermatitis — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R124 aplastic anemia — subtype of — anemia: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement

## False positives and false negatives: rules-2 with approved other names

- **direct relationship identification**: 0 false positive(s), 25 false negative(s) — by cause: contextual interpretation 10; missing terminology 4; unsupported sentence structure 11; missing source coverage 0
  - FN R004 subarachnoid hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R022 peptic ulcer disease — subtype of — ulcer: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R034 intracerebral hemorrhage — subtype of — stroke: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R038 endometrial cancer — subtype of — uterine cancer: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R051 heart failure — subtype of — heart disease: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R088 preeclampsia — subtype of — high blood pressure: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R106 septic arthritis — subtype of — arthritis: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R122 anorexia nervosa — subtype of — eating disorder: label Directly supported, read partially_supported; contextual interpretation: the label rests on more than one passage put together
  - FN R125 coronary atherosclerosis — subtype of — heart disease: label Directly supported, read partially_supported; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
- **evidence detection**: 0 false positive(s), 34 false negative(s) — by cause: contextual interpretation 20; missing terminology 4; unsupported sentence structure 10; missing source coverage 0
  - FN R007 postpartum depression — subtype of — depression: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R012 hay fever — subtype of — allergy: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R018 pericarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R019 fanconi_anemia — subtype of — aplastic anemia: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R021 liver cancer — subtype of — cancer: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R026 dermatitis — subtype of — skin disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R037 otitis media — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R041 hepatitis a — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R048 cardiac arrest — subtype of — arrhythmia: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R049 inflammatory_bowel_disease — subtype of — intestinal disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R054 anxiety — subtype of — anxiety disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R056 endocarditis — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R062 scabies — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R065 hidradenitis suppurativa — subtype of — skin disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R068 meniere disease — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R071 generalized_anxiety_disorder — subtype of — anxiety disorder: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R073 chalazion — subtype of — stye: label Partially supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R075 otosclerosis — subtype of — ear disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R076 cervicitis — subtype of — cervical disorder: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R078 aortic valve disease — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R079 graves disease — subtype of — thyroid disease: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R084 viral pharyngitis — subtype of — pharyngitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R085 systemic lupus erythematosus — subtype of — connective tissue disorder: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R086 hepatitis d — subtype of — viral hepatitis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R091 cardiac arrest — subtype of — heart disease: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R095 hepatitis b — subtype of — liver disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R102 coronary atherosclerosis — subtype of — atherosclerosis: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R105 contact dermatitis — subtype of — dermatitis: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R109 food allergy — subtype of — allergy: label Directly supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R112 brain cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R114 head and neck cancer — subtype of — cancer: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement
  - FN R121 urti — broader than — common cold: label Directly supported, read no_evidence_found; missing terminology: the passage names a condition in words the extractor does not have
  - FN R124 aplastic anemia — subtype of — anemia: label Partially supported, read no_evidence_found; contextual interpretation: the label rests on more than one passage put together
  - FN R132 congenital heart defect — subtype of — heart disease: label Directly supported, read no_evidence_found; unsupported sentence structure: the passage names both, and no rule reads its statement

## Where nobody found evidence

- 30 evaluation rows are labelled no evidence found: neither the reviewer nor the rules found a statement in MedlinePlus. Another source, not better reading, is what these need (E2E1g3d).
- Coverage over all 376, rules-2 with approved other names: topic for one 159, topics for both 123, evidence found 64, topic for neither 30

## The owner supplement rows (not in the scores)

| Row | Relationship | Label | rules-1 | rules-2 without other names | rules-2 with approved other names |
|---|---|---|---|---|---|
| R009 | bronchospasm / acute asthma exacerbation — exacerbation of — asthma | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R030 | allergic sinusitis — subtype of — sinusitis | Partially supported | no_evidence_found | no_evidence_found | no_evidence_found |
| R042 | spontaneous pneumothorax — subtype of — pneumothorax | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |
| R043 | pancreatic neoplasm — broader than — pancreatic cancer | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |
| R047 | acute laryngitis — subtype of — laryngitis | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |
| R050 | bronchiolitis — exact synonym — acute bronchiolitis | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |
| R117 | possible nstemi / stemi — subtype of — myocardial infarction | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |
| R118 | acute copd exacerbation / infection — exacerbation of — chronic obstructive pulmonary disease | Unable to determine | no_evidence_found | no_evidence_found | no_evidence_found |
| R131 | pulmonary neoplasm — broader than — lung cancer | No evidence found | no_evidence_found | no_evidence_found | no_evidence_found |

## The regression rows (not in the scores)

| Row | Relationship | Label | rules-1 | rules-2 without other names | rules-2 with approved other names |
|---|---|---|---|---|---|
| R001 | colorectal cancer — subtype of — cancer | Directly supported | no_evidence_found | directly_supported | directly_supported |
| R098 | cervical cancer — subtype of — cancer | Directly supported | no_evidence_found | directly_supported | directly_supported |
| R104 | hiv (initial infection) — stage of — hiv/aids | Directly supported | no_evidence_found | no_evidence_found | directly_supported |
| R113 | thyroid cancer — subtype of — cancer | Directly supported | no_evidence_found | directly_supported | directly_supported |

## All 376 relationships, by configuration

| Configuration | directly supported | partially supported | contradicted | ambiguous | no evidence found | Evidence coverage |
|---|---|---|---|---|---|---|
| rules-1 | 27 | 9 | 0 | 0 | 340 | 9.6 % of 376 |
| rules-2 without other names | 50 | 13 | 0 | 0 | 313 | 16.8 % of 376 |
| rules-2 with approved other names | 51 | 13 | 0 | 0 | 312 | 17.0 % of 376 |

Outside the frozen 133 (rules-2 with approved other names): directly supported 3, no evidence found 238, partially supported 2

## A second, independent evaluation: the method proposed (not implemented)

Proposed for the owner's decision before anything is built (E179):

1. **Freeze first.** The extraction is frozen at the commit that writes this report: the method `medlineplus-rules-2`,
   the MedlinePlus file of 2026-12-19 by its SHA-256, and the approved other names by their fingerprint. No rule
   changes until the second labels are back and measured.
2. **What can be independent.** The author has read the readings of all 376 relationships, so none of them is unseen
   by the author. Independence can come from the labeller and from new material:
   - a labeller with no exposure to any reading or label: a person (the owner, or the clinician for the clinical
     questions), working from a blinded file like the first;
   - relationships no one has read: newly proposed pairs (for example MONDO pairs through the loose links left out in
     E174, or pairs from another vocabulary), or the same 376 read in a new authoritative source (E2E1g3d).
3. **What to draw.** All 5 rules-2 positive readings outside the frozen 133, as a supplementary set (they carry most of
   what can be learnt about precision outside the sample, but the author has seen them, which the report will state);
   a random draw from the 238 remaining relationships without evidence, sized for false negatives (about 100 to bound a
   rare miss rate usefully); and, if new pairs are proposed, a random draw of them before any is read.
4. **Freezing and measuring** as here: the seed and the file recorded before labelling, the labels frozen on arrival,
   both frozen readings measured on the same labels, the stratum weights from the draw.
5. **Separately and mandatory before any patient-facing use:** a clinical validation by a qualified clinician.
