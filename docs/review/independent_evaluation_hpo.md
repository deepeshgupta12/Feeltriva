# The independent evaluation: HPO as a third population, prepared (E2E1g3d2d2)

> Written by `python -m feeltriva_ingestion.medlineplus_evaluation_hpo draw` (decision E190). Counts only: no row's reading is shown, so the reviewers stay blind. Nothing was sent; nothing was changed; no label exists yet.

## The source, read and not changed

- `hp.json`, release 2026-09-01 (http://purl.obolibrary.org/obo/hp/releases/2026-09-01/hp.json), SHA-256 `a7b3a012e7b4007a35a7cf8da35f2373b54cc16907f80d13d62470d31f833501`.
- Licence as recorded: HPO licence (https://human-phenotype-ontology.github.io/license.html): free to use with credit to the HPO Consortium, the version shown, the content and its relationships unchanged, and a statement that the product uses HPO.
- Notice: This product is using the Human Phenotype Ontology (release 2026-09-01). Find out more at http://www.human-phenotype-ontology.org.
- Citation: Sebastian Köhler, Sandra C Doelken, Christopher J. Mungall, Sebastian Bauer, Helen V. Firth, et al., The Human Phenotype Ontology project: linking molecular biology and disease through phenotype data, Nucl. Acids Res. (1 January 2014) 42 (D1): D966-D974, doi:10.1093/nar/gkt1026
- Feeltriva-generated hypotheses read from HPO, not statements of HPO: a subtype where one condition's HPO term lies under the other's; the same condition where both are linked to one HPO term (unverified: a shared phenotype does not make two conditions one). HPO itself is read and not changed.

## The batch, built offline

- SHA-256 `b36942f051d954a3f5eefaff59bb36084f34357f838d17d4bd8245c9a6776981`, frozen before the draw; the four configurations as frozen (E185).
- Left out: already among the 376 relationships: 84; already in the MONDO batch: 30.

## Population: HPO hierarchy

- Candidates: 512; drawn: 107, of which every positive reading of any version (7).

| Version | Direct (population) | Evidence (population) |
|---|---|---|
| rules-1 | 2 | 3 |
| rules-2 | 4 | 5 |
| rules-3 | 5 | 7 |
| rules-3.1 | 5 | 7 |

| Stratum | Drawn | Inclusion probability |
|---|---|---|
| a positive reading | 7 | 1.0 |
| topic_for_neither | 11 | 0.2037 |
| topic_for_one | 45 | 0.1965 |
| topics_for_both | 44 | 0.1982 |

- Precision needs at least 10 positive readings in this population, recall 10 positive labels; not met for positive readings (7). Populations are not pooled.

## Population: HPO shared term

- Candidates: 92; drawn: 92, of which every positive reading of any version (1).

| Version | Direct (population) | Evidence (population) |
|---|---|---|
| rules-1 | 1 | 1 |
| rules-2 | 1 | 1 |
| rules-3 | 1 | 1 |
| rules-3.1 | 1 | 1 |

| Stratum | Drawn | Inclusion probability |
|---|---|---|
| a positive reading | 1 | 1.0 |
| topic_for_neither | 17 | 1.0 |
| topic_for_one | 46 | 1.0 |
| topics_for_both | 28 | 1.0 |

- Precision needs at least 10 positive readings in this population, recall 10 positive labels; not met for positive readings (1). Populations are not pooled.

## The packages (in `data/derived/medlineplus/evaluation/packages_hpo/`, outside Git)

- `primary/INSTRUCTIONS.md`: SHA-256 `24450b3de6ad543c60e3bfda50e353bf7030d12cf4e1226c22ba49603ed6dbd9`
- `primary/blinded_primary_review_hpo_2026-12-19.csv`: SHA-256 `137fa46fbca072a6ee803fc90b02a67225aac26fafdadd9794982856d8681e8b`
- `primary/mplus_topics_2026-12-19.txt`: SHA-256 `86d98fd3e2e1253bead76dfd276b9ced8e2ae16b84a560067e41eb3ca080c2f4`
- `secondary/INSTRUCTIONS.md`: SHA-256 `61dbe06eb043b20edf02d053ebe102b66c89a0b40494d667709943843169876d`
- `secondary/blinded_secondary_review_hpo_2026-12-19.csv`: SHA-256 `137fa46fbca072a6ee803fc90b02a67225aac26fafdadd9794982856d8681e8b`
- `secondary/mplus_topics_2026-12-19.txt`: SHA-256 `86d98fd3e2e1253bead76dfd276b9ced8e2ae16b84a560067e41eb3ca080c2f4`
- `evaluation_key_hpo_2026-12-19.json`: SHA-256 `c31fd85031a9b0c000b4c80e2ebc33c8658025f7863ae3eb279eee7240cdb3f0` (the key; not for the reviewers)
