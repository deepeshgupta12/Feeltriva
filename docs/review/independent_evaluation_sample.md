# The independent evaluation, prepared: sample, counts and checksums (E2E1g3d2b)

> Written by `python -m feeltriva_ingestion.medlineplus_evaluation draw` (decision E185). Counts only: no row's reading is shown, so the reviewers stay blind. Nothing was sent; nothing was changed; no label exists yet.

## Frozen before the draw

- The MedlinePlus file `mplus_topics_compressed_2026-12-19.zip`, SHA-256 `4b69ce9fea96fb8e070e2585ac9c65fabaf95cfb8028f5806a743a80557af867`.
- The mapping release `mapping-lexical-0.r2`, SHA-256 `0a45da267c8e4ab8ebabc2b459edd01717b355809c45b75b850ba597c1abb8f5`.
- The frozen catalogue of 376 relationships, SHA-256 `6207013f5dd1b907979b49d2b48bc4d1cdbcadce83491d31193aa0995cfb9936` (E184).
- The MONDO batch with the four versions' readings, SHA-256 `83f614ac88b11d21b5900c200d752878c2f56ddb5b9fc70b81df6c49e549b57c` (MONDO 2026-11-03).
- The four configurations: rules-1 and rules-2 as stored (E180), rules-3 and rules-3.1 as stored (E182, E183), each with the one approved other name; the four pending other names unused.
- The seed 20261222, recorded before the draw.

## The MONDO batch, built offline

- Candidates: 880 (MONDO hierarchy 710, one MONDO term 170).
- Left out: already among the 376 relationships: 368.

## Population: existing

- Relationships: 243; drawn: 106.
- Read as positive by at least one version: 6 (all drawn).

| Version | Direct (population) | Evidence (population) | Direct (drawn) | Evidence (drawn) |
|---|---|---|---|---|
| rules-1 | 0 | 0 | 0 | 0 |
| rules-2 | 3 | 5 | 3 | 5 |
| rules-3 | 4 | 6 | 4 | 6 |
| rules-3.1 | 4 | 6 | 4 | 6 |

| Stratum | Drawn | Inclusion probability |
|---|---|---|
| a positive reading | 6 | 1.0 |
| topic_for_neither | 11 | 0.44 |
| topic_for_one | 51 | 0.418 |
| topics_for_both | 38 | 0.4222 |

- Target of 30 predicted positives (direct and evidence) per version: not met by rules-1, rules-2, rules-3, rules-3.1; a precision with fewer than 10 cases behind it will be reported as unavailable.

## Population: MONDO batch

- Relationships: 880; drawn: 103.
- Read as positive by at least one version: 3 (all drawn).

| Version | Direct (population) | Evidence (population) | Direct (drawn) | Evidence (drawn) |
|---|---|---|---|---|
| rules-1 | 2 | 2 | 2 | 2 |
| rules-2 | 3 | 3 | 3 | 3 |
| rules-3 | 3 | 3 | 3 | 3 |
| rules-3.1 | 3 | 3 | 3 | 3 |

| Stratum | Drawn | Inclusion probability |
|---|---|---|
| a positive reading | 3 | 1.0 |
| topic_for_neither | 51 | 0.1141 |
| topic_for_one | 41 | 0.1133 |
| topics_for_both | 8 | 0.1176 |

- Target of 30 predicted positives (direct and evidence) per version: not met by rules-1, rules-2, rules-3, rules-3.1; a precision with fewer than 10 cases behind it will be reported as unavailable.

## The review files (in `data/derived/medlineplus/evaluation/`, outside Git)

- `blinded_primary_review_2026-12-19.csv`: SHA-256 `e2a5963942bb5b3b985745ff62f155f4a2f2ef076dfd97e1e8adc0e83c0154f3`
- `blinded_secondary_review_2026-12-19.csv`: SHA-256 `e2a5963942bb5b3b985745ff62f155f4a2f2ef076dfd97e1e8adc0e83c0154f3`
- `evaluation_key_2026-12-19.json`: SHA-256 `63ecf8a34eb5c702abba3ce95ec5ce7537b887f8571bdbe792a0a755dfb7d2d6` (the key; not for the reviewers)
- `INSTRUCTIONS_primary.md` and `INSTRUCTIONS_secondary.md`: one for each reviewer.
