# Model records

What was trained or evaluated, on what, with which result, and what was decided. One entry per model or
evaluation, added by the sub-step that made it (step M4). Nothing listed here is a clinical validation, and no
score of an offline model is shown to a user as the probability of a condition.

## M4.1 — The supplied baseline, reproduced (2026-12-02)

**What it is.** The handoff's experiment, `experiments/audit_and_baseline.py`: an audit of the six source
archives and a Bernoulli Naive Bayes model on archive 11 (46 labels, 377 yes/no columns), with zeros taken as
"absent" for this experiment only. The source documentation does not say what a zero means.

**What was done.** The supplied script was run again, unchanged, in this repository's environment, into a
folder of its own (`data/derived/m4_1_baseline/`, outside Git), and every file it wrote was compared with the
supplied file of the same name:

    uv run python -m feeltriva_training.baseline_reproduction

Two of the supplied files, the confusion matrix and the model's parameters, are model files and are kept out of
Git. Where they are not there (a copy of the repository made from Git alone), the command compares the other
eleven, says which two it could not compare, and does not call the result reproduced.

**Result: reproduced exactly.** All 13 files are the same as supplied: the audit and the five tables of
`data_audit/`, and in `experiments/results/` the metrics, the list of labels, the three tables, the confusion
matrix and the model's parameters. The largest difference between any two numbers is 0. The supplied files
were not written to. Environment: Python 3.12.2, numpy 2.3.5 (the version the handoff measured with), arm64;
the run takes about a minute.

| Figure | Stated by the handoff | Reproduced |
|---|---|---|
| Cases in training / validation / test | 70,119 / 14,918 / 14,963 | the same |
| Test: first choice right | 15.71 % | 15.71 % |
| Test: right among the first three | 39.67 % | 39.67 % |
| Test: macro F1 | 0.115 | 0.115 |
| Test: expected calibration error | 0.613 | 0.613 |
| Always naming the most common label, on the test cases | 20.56 % | 20.56 % |
| Labels present among the test cases | 39 of 46 | 39 of 46 |
| With 100 / 75 / 50 / 25 % of the columns shown | 15.7 / 16.6 / 17.6 / 19.7 % | the same |
| With 7,011 / 17,529 / 35,059 / 70,119 training cases | 19.2 / 16.7 / 16.3 / 15.7 % | the same |

**Decision: rejected, as the handoff rejected it.** The model is right less often than always naming the most
common label (15.71 % against 20.56 %), and where it is most sure of itself it is right about one time in
five. It is kept as the benchmark that every later model has to be compared with on the same split, and it is
not wired into the service.

**Two things the numbers show that M4 has to explain and must not tune around.** The model gets *better* when
columns are hidden from it, and *worse* as it is given more training cases. Both say that in archive 11 the
labels have little to do with the columns (corrected by M4.2, below: the columns do predict the labels, but
the labels are not where the same names are in other sources). How the labels were assigned cannot be read from the files (open
decision D-O1). M4.2 looks at each source for exactly this before any further model is trained.

**Limits.** One machine and one operating system. The comparison allows numbers to differ by one part in a
thousand million, and none differed at all; on another machine the last digits of a sum may differ within
that. The reproduction says nothing about whether the data or the split are sound: it says the supplied
numbers are what the supplied code produces from the supplied files.

## M4.2 — Which sources may train a model, and the two anomalies of archive 11 (2026-12-03)

### The sources

Each source has a data card, written from the module that a training configuration is checked with:
[`DATA_CARDS.md`](DATA_CARDS.md) (`python -m feeltriva_training.eligibility`). A source may train a model
only when its rights, the origin of its labels, the meaning of its columns and the meaning of a zero are all
on record. A training configuration that names any other source is refused.

| Source | Eligible | What stops it |
|---|---|---|
| archive 11 | no | how its labels were assigned is not known (D-O1), and the measurement below |
| archive 12 | no → **yes** since E135 | how its labels were assigned was not on record (D-O1) |
| archive 13 | no | no case rows: texts only |
| archive 14 | no → **yes** since E135 | how its labels were assigned was not on record (D-O1) |
| archive 15 | **yes** | — (simulated patients: results on it are results on simulated cases; the publisher's split is kept) |
| archive 16 | no → **yes** since E135 | how its labels were assigned was not on record (D-O1) |

So on the day of M4.2 a model could be trained on archive 15 only; for archives 12, 14 and 16 one statement
of the owner was missing: how their condition labels were assigned. **The owner answered the same day (E135):
"Disease labels were as mentioned in the Kaggle database."** The labels are the ones the datasets were
published with on Kaggle; how their publishers assigned them is not stated, and the owner decided that this is
enough to train on. Archives 12, 14 and 16 are therefore eligible, with that said on their cards. Archive 11 is refused on what was measured, whatever is
said of its labels. Archives 12 and 16 are not independent: their condition names sit on the same columns
(see the control below), so M4.3 treats them as one body of cases.

### Why the archive-11 baseline does better with fewer columns and worse with more cases

`python -m feeltriva_training.archive11` measures it on the same rows and the same split as the baseline;
it writes `data/derived/m4_2/archive11.json`. The figures:

| On the test cases | Right |
|---|---|
| The supplied baseline (Naive Bayes) | 15.71 % |
| Always naming the most common label | 20.56 % |
| A plain logistic regression, same columns, same split | 38.80 % |
| The baseline trained on the labels in a random order (three draws) | 12.2 – 16.1 % |

| Columns seen | Baseline right | It names the most common label for |
|---|---|---|
| 100 % | 15.71 % | 2.6 % of the cases |
| 75 % | 16.58 % | 3.7 % |
| 50 % | 17.60 % | 6.5 % |
| 25 % | 19.66 % | 16.7 % |
| none | 20.56 % | 100 % |

| Training cases | Baseline right (validation) | It names the most common label for | Logistic regression right |
|---|---|---|---|
| 7,011 | 17.90 % | 4.6 % | 37.69 % |
| 17,529 | 16.70 % | 4.2 % | 38.81 % |
| 35,059 | 16.20 % | 3.4 % | 39.42 % |
| 70,119 | 15.70 % | 2.7 % | 39.44 % |

**First finding: both anomalies have one mechanism.** The baseline adds what each column says to the prior
(how common each label is). The prior's own best guess, the most common label, is right for 20.56 % of the
cases. What the columns add sends the baseline to the wrong label more often than not. Anything that weakens
the columns' part brings the prior back:
- Hiding columns: the share of cases given to the most common label rises from 2.6 % to 100 %, and accuracy
  rises with it towards 20.56 %.
- Fewer training cases: the smoothing of the estimates weighs more, and the same happens on a smaller scale.

So neither anomaly says that fewer columns or less data are better. They say that this model's use of the
columns is worse than none. A model that uses the columns well improves with more cases (logistic regression,
37.7 % → 39.4 %).

**Second finding: the columns carry information about the labels, but the labels are not where the same
names are elsewhere.** The M4.1 record said the labels "have little to do with the columns". That is not so:
the columns predict the labels (38.8 % against 20.6 %). But the patterns do not belong to the names they carry. Each label's pattern over the 36
columns that archives 11, 12 and 16 share was compared with the pattern of every label of the other source.

| Compared | Shared names | The same name is the closest | Median rank of the same name | Similarity to the same name |
|---|---|---|---|---|
| archive 11 with archive 16 | 15 | 0 | 76th of 486 | −0.46 to +0.53 |
| archive 11 with archive 12 | 12 | 0 | 100th of 583 | −0.46 to +0.43 |
| control: archive 12 with archive 16, the same names | 18 | 13 | 1st | +0.91 to +1.00 |
| control: archive 12 with archive 16, all names | 452 | 246 | 1st | 0.00 to +1.00 |

Two sources that agree find each other's names at once. Archive 11 does not find a single one of its names
where the other two put it. Its most common label, "Asthma", has the pattern least like asthma in archive 16
(ranked 485th of 486). In the columns' own words: the six columns most often present in rows labelled
"Asthma" are headache, numbness, dysphagia, melena, spasticity and weight gain, each in about a third of the
rows; none of the six names breathing. The files cannot say how this came about: labels attached to the wrong rows, labels produced
by a generator, or names that mean something else in that source. Whatever the cause, a model trained on
archive 11 learns to give these names to patterns that other sources give other names. Archive 11 is
therefore not used to train a model, and the baseline stays rejected.

**Limits.** The comparison uses 36 shared columns, matched by their words; the control shows that this is
enough for sources that agree. Only names with at least 30 rows in both sources are compared. The finding is
about agreement between sources, not about medical truth: if archives 12 and 16 were wrong in the same way,
this comparison would not show it. Nothing here is a clinical result.

## M4.3 — The model views and the split (2026-12-04)

`python -m feeltriva_training.model_views` (seed 42) wrote `data/derived/m4_3/e192bc3db9e002e8/` (outside Git,
240 MB): `model_cases.parquet`, `model_observations.parquet`, `model_columns.parquet` and `manifest.json`.

| Source | Train | Validation | Calibration | Test | Left out |
|---|---|---|---|---|---|
| archive 12 (`data.csv`) | 172,893 | 24,730 | 12,635 | 36,687 | — |
| archive 14 | 17,439 | 2,529 | 1,290 | 3,742 | — |
| archive 15 (simulated) | 343,054 | 52,536 | 52,554 | 100,939 | 60,948 |
| archive 16 | 135,011 | 18,509 | 9,822 | 27,330 | — |

- 1,072,648 cases in 712,113 groups; **no group is in two partitions**, checked when writing and counted again
  from the files.
- Archive 15 keeps the publisher's split. Of its 134,529 published test cases, 33,590 have a profile that is also
  among the cases trained on; they are left out of our test partition, and so are 27,358 validation cases for the
  same reason. As published, 27,910 profiles are on both sides of its split; a result on the published test set
  would include them, and is to be reported apart.
- 14,745,001 recorded values: 7,233,192 `present`, 484,936 `conflicting` (archive 16's repeated headings,
  2 × 242,468), 7,026,873 answers to archive 15's 15 questions that are not yes/no. Recounted against the
  database: the 7,718,128 stored values of the exported yes/no and list columns are all there.
- Archive 11 is in no partition; archive 12's list file is left out as the same cases as its matrix.
- The test partition has not been read by any model.

## M4.4 — The first models (2026-12-07 to 2026-12-08)

`python -m feeltriva_training.train --views data/derived/m4_3/e192bc3db9e002e8`, seed 42, one source and one model per
process on this machine (8 GB of memory), fitted on the training partition and measured on the validation
partition. Run records and model files in `data/derived/m4_4/` (outside Git). Every run, as recorded:

| Source | Model | Missing cells read | Settings | Validation top-1 | Top-3 | Macro F1 | Seconds |
|---|---|---|---|---|---|---|---|
| archive 12 | most common label | as recorded |  | 0.46 % | — | 0.000 | 0 |
| archive 12 | nearest profile | as recorded |  | 71.47 % | — | 0.645 | 96 |
| archive 12 | logistic regression | as recorded | C=0.3, 185 of 300 iterations | 86.45 % | 96.16 % | 0.838 | 366 |
| archive 12 | logistic regression | as recorded | C=1, 280 of 300 iterations | 86.45 % | 96.12 % | 0.840 | 392 |
| archive 12 | logistic regression | as recorded | C=3, 195 of 300 iterations | 86.43 % | 96.11 % | 0.838 | 281 |
| archive 12 | logistic regression | as recorded | C=10, 231 of 300 iterations | 86.43 % | 96.08 % | 0.839 | 395 |
| archive 12 | gradient-boosted trees | as recorded | L2 1.0 | 84.88 % | 95.17 % | 0.804 | 9614 |
| archive 12 | most common label | unknown |  | 0.46 % | — | 0.000 | 0 |
| archive 12 | nearest profile | unknown |  | 0.25 % | — | 0.000 | 71 |
| archive 12 | logistic regression | unknown | C=1, 283 of 300 iterations | 85.62 % | 95.63 % | 0.770 | 1661 |
| archive 14 | most common label | as recorded |  | 3.28 % | — | 0.002 | 0 |
| archive 14 | nearest profile | as recorded |  | 3.48 % | — | 0.035 | 0 |
| archive 14 | logistic regression | as recorded | C=1, 4 of 300 iterations | 3.01 % | 9.53 % | 0.025 | 0 |
| archive 14 | gradient-boosted trees | as recorded | L2 1.0 | 3.64 % | 10.48 % | 0.036 | 32 |
| archive 14 | most common label | unknown |  | 3.28 % | — | 0.002 | 0 |
| archive 14 | nearest profile | unknown |  | 3.08 % | — | 0.006 | 0 |
| archive 14 | logistic regression | unknown | C=1, 60 of 300 iterations | 3.08 % | 9.57 % | 0.027 | 1 |
| archive 14 | gradient-boosted trees | unknown | L2 1.0 | 3.64 % | 10.48 % | 0.036 | 28 |
| archive 15 | most common label | as recorded |  | 7.40 % | — | 0.003 | 0 |
| archive 15 | nearest profile | as recorded |  | 63.28 % | — | 0.594 | 1517 |
| archive 15 | logistic regression | as recorded | C=1, 84 of 300 iterations | 99.69 % | 100.00 % | 0.997 | 104 |
| archive 15 | gradient-boosted trees | as recorded | L2 1.0 | 99.70 % | 100.00 % | 0.997 | 1326 |
| archive 16 | most common label | as recorded |  | 0.12 % | — | 0.000 | 0 |
| archive 16 | nearest profile | as recorded |  | 51.03 % | — | 0.413 | 68 |
| archive 16 | logistic regression | as recorded | C=0.3, 234 of 300 iterations | 84.97 % | 95.67 % | 0.782 | 450 |
| archive 16 | logistic regression | as recorded | C=1, 300 of 300 iterations (not converged) | 85.06 % | 95.91 % | 0.785 | 650 |
| archive 16 | logistic regression | as recorded | C=3, 300 of 300 iterations (not converged) | 85.09 % | 95.78 % | 0.790 | 605 |
| archive 16 | logistic regression | as recorded | C=3, 473 of 1000 iterations | 85.19 % | 95.95 % | 0.791 | 937 |
| archive 16 | logistic regression | as recorded | C=10, 300 of 300 iterations (not converged) | 84.94 % | 95.69 % | 0.785 | 640 |
| archive 16 | gradient-boosted trees | as recorded | L2 1.0 | 82.80 % | 94.49 % | 0.742 | 11115 |
| archive 16 | most common label | unknown |  | 0.12 % | — | 0.000 | 0 |
| archive 16 | nearest profile | unknown |  | 0.00 % | — | 0.000 | 33 |

What the runs show:

- **Archive 15 (simulated, E55):** logistic regression 99.69 % and the trees 99.70 % on validation. The publisher's
  simulator draws a case's answers from its condition, so the cases are almost perfectly separable.
- **Archive 12:** logistic regression 86.45 % (top-3 96.12 %), the trees 84.88 %, the nearest profile 71.47 %, always
  the most common of its 710 labels 0.46 %. The penalty `C` from 0.3 to 10 changes nothing that matters (86.43 to
  86.45 %).
- **Archive 16:** logistic regression 85.06 to 85.19 % (top-3 about 96 %), the trees 82.80 %, the nearest profile
  51.03 %, the most common of 803 labels 0.12 %. Its logistic regression did not converge within 300 iterations at
  C 1, 3 and 10; with up to 1,000 it converged at 473 and gained a tenth of a point (85.19 %).
- **Archive 14:** every model at chance (30 labels, 3.0 to 3.6 %).
- **Missing cells read as "unknown" (D-Z1):** the trees give the same results (archive 14), logistic regression a
  little less (archive 12: 85.62 % against 86.45 %), the nearest profile loses its meaning (nothing known to compare
  but "present"). Archive 16's logistic regression in this reading did not fit in memory here (stopped twice).
- **The trees' first setting diverged** (BUG-047): without a penalty on the leaf values they fell to 23.30 % on
  archive 15. With `l2_regularization` 1.0 every tree result above was made again.

### How high can first-choice accuracy go on these features? (the ceiling)

`python -m feeltriva_training.ceiling` counts, on the training, validation and calibration partitions (not the test
partition), the cases that share exactly what a model sees (items, conflicts, answers, age, demographic value) but
carry different labels. A model that sees only that can name one label per profile, so at best it is right for each
profile's most common label:

| Source | Ceiling (train, validation, calibration) | Profiles with more than one label |
|---|---|---|
| archive 12 | 91.58 % | 10768 (34094 cases) |
| archive 14 | 99.98 % | 5 (10 cases) |
| archive 15 | 100.00 % | 0 (0 cases) |
| archive 16 | 89.44 % | 10966 (28275 cases) |

So on archives 12 and 16 **no model can reach 96 % first-choice accuracy with these features**: the best possible
is 91.58 % and 89.44 %, and logistic regression reaches about 94 % and 95 % of that. Right among the first three is
already about 96 % on both. The ceiling rises only if fewer identical profiles carry different labels, for example
where two labels name one condition, which is a reviewer's decision (M2.18), not a modelling step. Archive 14 has a
ceiling near 100 % (almost every profile is unique) and still no model learns from it: its items and its labels are
not related in a way any of these models can find.

## M4.5 — Each source's chosen model, calibrated and tested once (2026-12-07 to 2026-12-08)

`python -m feeltriva_training.evaluate --views data/derived/m4_3/e192bc3db9e002e8`. Chosen on validation top-1; the
choice and the calibration (temperature, abstention threshold) written down before the test partition was read; each
test partition read once (ledger `data/derived/m4_5/test_reads.jsonl`). Reports in `data/derived/m4_5/`.

| Source | Chosen on validation | Test cases | Test top-1 (95 % interval) | Top-3 | Macro F1 | Rare labels | Most common label | ECE | Temperature |
|---|---|---|---|---|---|---|---|---|---|
| archive 12 | logistic regression | 36687 | 87.13 % (86.66 % to 87.58 %) | 96.29 % | 0.843 | 80.68 % | 0.43 % | 0.93 % | 0.94 |
| archive 14 | gradient-boosted trees | 3742 | 3.61 % (3.02 % to 4.20 %) | 10.66 % | 0.036 | 3.48 % | 3.21 % | 0.31 % | 8.00 |
| archive 15 | gradient-boosted trees | 100939 | 99.73 % (99.70 % to 99.76 %) | 100.00 % | 0.997 | 96.90 % | 7.33 % | 0.05 % | 1.12 |
| archive 16 | logistic regression | 27330 | 84.90 % (84.04 % to 85.75 %) | 95.58 % | 0.750 | 36.88 % | 0.58 % | 1.44 % | 1.00 |

- 95 % intervals by resampling whole groups of identical profiles. ECE: expected calibration error after the
  temperature fitted on the calibration partition.
- Archive 15: its 33,590 published test cases whose profile is also in training, reported apart as contaminated:
  99.74 %.
- Archive 16's tested model is the C 3 run that had not converged (85.09 % on validation). The converged run (85.19 %
  on validation) was made after the test read and is not tested: the test partition is read once.
- Not measurable here, and reported as unavailable: leave-one-source-out (no two independent sources share items),
  urgency (no urgency labels), an external population (the owner's case set is not supplied).
- Archive 14: 3.61 % against 3.21 % for always the most common label, intervals overlapping: no better than chance.

## M4.6 — Model cards, the promotion decision and the figures (2026-12-08)

`python -m feeltriva_training.cards --views data/derived/m4_3/e192bc3db9e002e8` writes a card for every run of M4.4
(32 cards in `docs/model_cards/`, one file per source, model, missing reading and setting; for logistic regression
the name carries `C` and, where it is not 300, the iteration limit). Each card gives the data hash, the settings, the
versions, the validation measures and the training time. The card of each source's chosen model also gives the test
measures of M4.5 and four charts: reliability, risk against coverage, the most frequent confusions (counts of label
pairs only, never a case) and the learning curve.

### Learning curves (validation top-1, the chosen model trained on a share of the training groups)

| Source | 10 % | 25 % | 50 % | 100 % |
|---|---|---|---|---|
| archive 12 (logistic regression) | 80.42 % | 84.94 % | 85.66 % | 86.45 % |
| archive 14 (gradient-boosted trees) | 3.12 % | 3.68 % | 3.24 % | 3.64 % |
| archive 15, simulated (gradient-boosted trees) | 99.63 % | 99.65 % | 99.67 % | 99.70 % |
| archive 16 (logistic regression, the tested C 3 run) | 75.08 % | 81.55 % | 83.97 % | 85.09 % |

On archives 12 and 16 the curve flattens: doubling the training cases from 50 % to 100 % adds less than one and a half
points. More cases of the same kind would not bring these sources near 96 % (the ceiling, M4.4, says the same). The
100 % point is the run itself; the others are fitted with the run's own settings and kept, point by point, in
`data/derived/m4_5/learning-curve-<run>.json` (outside Git).

### The promotion decision

A model may become a candidate for the product only if all of these hold. Otherwise the card says
"not a candidate" and lists the reasons:

- it beats always naming the most common label on the same test cases, with the intervals apart;
- it was tested on independent data;
- a safety measure exists for it;
- its cases are not simulated.

| Source | Beats the most common label on test | Decision | Reasons |
|---|---|---|---|
| archive 12 | yes | not a candidate | no independent test set (E35); no urgency labels |
| archive 14 | no | not a candidate | intervals overlap; no independent test set; no urgency labels |
| archive 15 | yes | not a candidate | no independent test set; no urgency labels; simulated cases (E55) |
| archive 16 | yes | not a candidate | no independent test set; no urgency labels |

No model is promoted. None of these results is a clinical result, and no score is a probability of a disease.

### The figures for the README and for articles

`python -m feeltriva_training.figures` writes `docs/images/m4/` from the run records and the reports (measures only,
never a case). `(cd apps/web && pnpm figures:png ../../docs/images/m4)` then draws a PNG of each with the Chrome of the
browser tests. The folder holds:

- `validation-top1-by-model` (each model's best run per source);
- `test-top1-with-intervals` (the chosen model against the most common label, 95 % intervals);
- `training-time`;
- per source: `reliability`, `risk-coverage`, `confusions` and `learning-curve`;
- `summary` (the table of M4.5).

Each figure exists as SVG and as PNG and carries the footer "measures only, no case · not a clinical result".

## M4.7 — Merged labels and the 96 % target, measured (2026-12-08)

The owner answered "Yes please" to merging labels and said the failures should not come, because the data suffice.
`python -m feeltriva_training.ceiling --views data/derived/m4_3/e192bc3db9e002e8 --merges` reads each label as its
condition after the reviewed merges (M2.18) and lists the label pairs that share every recorded detail. It counts the
training, validation and calibration cases only, never the test cases.

| Source | Labels | Conditions after the reviewed merges | Ceiling, labels | Ceiling, conditions | Cases no model can get right first |
|---|---|---|---|---|---|
| archive 12 | 711 | 711 | 91.58 % | 91.58 % | 17,711 of 210,258 |
| archive 14 | 30 | 30 | 99.98 % | 99.98 % | 5 |
| archive 15 | 49 | 49 | 100.00 % | 100.00 % | 0 |
| archive 16 | 813 | 811 | 89.44 % | 89.44 % | 17,252 of 163,342 |

The pairs that cost the most cases (archive 12; archive 16 has the same ones):

| Pair | Cases (archive 12) |
|---|---|
| infectious gastroenteritis / noninfectious gastroenteritis | 190 |
| bladder disorder / temporary or benign blood in urine | 119 |
| gum disease / tooth disorder | 117 |
| kidney stone / pyelonephritis | 112 |
| psychotic disorder / schizophrenia | 108 |

What this shows:

- **The approved merges have already been applied.** They are two names for one condition, and they change nothing
  that matters here.
- **The pairs that share profiles are different conditions,** or a condition and a wider group it belongs to. They are
  not two names for one condition. Merging them would let a model name one condition for another and count that as
  right. Even merging the 15 largest pairs would add only 0.74 points (archive 12) and 0.95 points (archive 16).
- **The lost cases are spread out,** over 10,768 and 10,966 profiles, most of them with 3 to 6 recorded symptoms. More
  rows of the same kind do not separate them: the details that would are not recorded in these files.
- **About 96 % is what the product's answer reaches.** The product shows up to three possible explanations (FR08), and
  the right condition is among the first three in 96.29 % (archive 12) and 95.58 % (archive 16) of the test cases.
  In a conversation, the product separates such conditions by asking further reviewed questions (FR06).
- **Nothing was merged and no model was retrained.** A model trained on merged labels cannot be tested on the test
  partitions again (E141). Its test is the owner's external case set (E35, M6.2), which has not been supplied yet.

## M4.8 — Archive 11 trained and measured, alone (2026-12-10)

The owner decided to add archive 11 to training and measure it ("Add it and measure", E154), although how its labels
were assigned is not known and M4.2 measured that its labels do not sit where the same condition names sit in archives
12 and 16. Its data card puts the decision on record and keeps the measurement beside every score; it is trained and
tested **alone**, in a manifest of its own (`cd9e11da4712e68e`): pooled with the others it would make a new split of
them, whose test partitions were read once already (`model_views.export` refuses that).

| | Archive 11 |
|---|---|
| Cases, groups | 100,000 cases, 100,000 groups (no two cases share a profile), 174 columns, 46 labels |
| Partitions | train 70,157, validation 9,918, calibration 5,000, test 14,925; no group in two partitions |
| Highest reachable first choice (ceiling) | 100 %: no profile carries two labels |
| Validation, first choice right | most common label 21.3 %, nearest profile 24.2 %, logistic regression 43.0 % (did not converge in 300 iterations), gradient-boosted trees 64.5 % |
| Chosen on validation | gradient-boosted trees |
| Calibration (5,000 cases) | temperature 0.71; expected calibration error 0.122 before, 0.012 after |
| **Test, read once** (14,925 cases) | first choice right **63.6 %** (95 % interval 62.8 to 64.3 %), against 21.6 % (20.9 to 22.2 %) for always the most common label; in the first three 89.3 %, five 95.3 %; macro F1 0.330; rarest labels (10 labels, 12 cases) 0 % |
| Promotion | not a candidate: not tested on independent data (E35); no safety measure (no urgency labels); its labels' origin is unknown and they do not sit where the same names sit in archives 12 and 16 (M4.2) |

**How to read it.** Within itself archive 11 is consistent: its columns tell its labels apart well (far above the
most common label, unlike archive 14). That does not settle what its labels mean: M4.2 found that its condition names
do not sit on the symptoms where archives 12 and 16 put the same names, so a model of archive 11 may have learned
something other than those conditions. It is a result on a dataset's labels, not a clinical result, and no score is
a probability of a disease. Model cards: `docs/model_cards/archive-11--*.md`.
