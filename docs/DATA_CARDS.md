# Data cards: which sources may train a model (M4.2)

Written by `python -m feeltriva_training.eligibility --write docs/DATA_CARDS.md` from
`pipelines/training/feeltriva_training/eligibility.py`; a test fails when this file and the module differ.
A training configuration that names a source marked *not eligible* is refused.

| Source | Eligible for training | Why not |
|---|---|---|
| archive 11 | no | label origin not documented: how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known; measured: its labels do not sit on the columns where the same condition names sit in archives 12 and 16: of the 15 names it shares with archive 16 and the 12 it shares with archive 12, none has its own name as the closest match there (median rank 76 and 100 of several hundred), while archives 12 and 16 match each other on the same columns and names (archive11.py, docs/MODEL_RECORDS.md) |
| archive 12 | no | label origin not documented: how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known |
| archive 13 | no | it holds no case rows: texts only, no label with what was observed |
| archive 14 | no | label origin not documented: how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known |
| archive 15 | yes | — |
| archive 16 | no | label origin not documented: how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known |

## archive 11

- **What it holds:** 100,000 case rows: one condition label (46 different) and 174 yes/no columns
- **Nature:** real data, by the owner's statement
- **Rights** (documented): the owner approved its use for all sources on 2026-11-24; no licence was verified. Basis: E87 (the owner's recorded decision on the rights)
- **Label origin** (**not documented**): how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known. Basis: open decision D-O1; the files cannot tell
- **Column meanings** (documented): every column is mapped to an item with a kind (symptom, sign, history, risk factor, measurement, other). Basis: M2.19, E102: approved by the doctor named by the owner, for the whole list at once
- **Meaning of a zero** (documented): a zero is 'asked, and the answer was no', by the owner's statement; the files can neither confirm nor refute it. Basis: E53 (the owner's statement; its scope over all archives is still to be confirmed by the owner, D-Z1)
- **Measured against it:** its labels do not sit on the columns where the same condition names sit in archives 12 and 16: of the 15 names it shares with archive 16 and the 12 it shares with archive 12, none has its own name as the closest match there (median rank 76 and 100 of several hundred), while archives 12 and 16 match each other on the same columns and names (archive11.py, docs/MODEL_RECORDS.md)
- **Note:** The supplied baseline was trained on it and is rejected (M4.1). Its two anomalies are explained by the same measurement (docs/MODEL_RECORDS.md, M4.2).
- **Verdict:** not eligible

## archive 12

- **What it holds:** a matrix of 246,945 rows (713 condition names, 377 yes/no columns) and a file of 192,715 rows that gives cases as lists of terms; M2.7 found that the two files hold the same cases
- **Nature:** real data, by the owner's statement
- **Rights** (documented): the owner approved its use for all sources on 2026-11-24; no licence was verified. Basis: E87 (the owner's recorded decision on the rights)
- **Label origin** (**not documented**): how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known. Basis: open decision D-O1; the files cannot tell
- **Column meanings** (documented): every column is mapped to an item with a kind (symptom, sign, history, risk factor, measurement, other). Basis: M2.19, E102: approved by the doctor named by the owner, for the whole list at once
- **Meaning of a zero** (documented): a zero is a term that is not listed for the case, which the owner states means 'asked, and no'. Basis: M2.7 (what the files show) and E53
- **Note:** Its condition names sit on the same columns as the same names in archive 16 (similarity close to 1 for 451 of 452 names): the two are not independent sources. M4.3 treats them so.
- **Verdict:** not eligible

## archive 13

- **What it holds:** texts about conditions: summaries, causes, symptoms, treatments and text files
- **Nature:** texts, collected by the owner
- **Rights** (documented): the owner approved its use for all sources on 2026-11-24; no licence was verified. Basis: E87 (the owner's recorded decision on the rights)
- **Label origin** (documented): not applicable: no case rows. Basis: M1.4
- **Column meanings** (documented): not applicable: no columns of observations. Basis: M1.4
- **Meaning of a zero** (documented): not applicable. Basis: M1.4
- **Note:** Used as knowledge for review (statements, claims), not as training cases.
- **Verdict:** not eligible

## archive 14

- **What it holds:** 25,000 case rows with an identifier, age, gender, a list of symptoms in words, a count and a condition (30 different)
- **Nature:** real data, by the owner's statement
- **Rights** (documented): the owner approved its use for all sources on 2026-11-24; no licence was verified. Basis: E87 (the owner's recorded decision on the rights)
- **Label origin** (**not documented**): how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known. Basis: open decision D-O1; the files cannot tell
- **Column meanings** (documented): every column is mapped to an item with a kind (symptom, sign, history, risk factor, measurement, other). Basis: M2.19, E102: approved by the doctor named by the owner, for the whole list at once
- **Meaning of a zero** (documented): a symptom not in a case's list is not recorded, which the owner states means 'asked, and no'. Basis: M2.7 and E53
- **Verdict:** not eligible

## archive 15

- **What it holds:** the publisher's DDXPlus release: 610,031 simulated cases with age, sex, a condition (49 different) and answers to 223 questions (208 yes/no, 15 with other answers)
- **Nature:** simulated patients, by the publisher's own statement (not real data)
- **Rights** (documented): CC BY 4.0, crediting the publisher. Basis: E55 (the publisher's record, DOI 10.6084/m9.figshare.22687585.v2)
- **Label origin** (documented): the condition the simulator generated the case from. Basis: E55 (the publisher's documentation)
- **Column meanings** (documented): every column is a question of the publisher's dictionary, with its kind. Basis: M2.12, M2.13a, E102
- **Meaning of a zero** (documented): an unlisted yes/no question was not experienced, per the publisher's documentation; the 15 questions that are not yes/no have no 'no'. Basis: M2.12, D-Z1 (closed for archive 15)
- **If used:** results on it are results on simulated cases and are described so
- **If used:** the publisher's split is kept: its file `train.csv` holds the publisher's validation set (E55, M4.3)
- **If used:** the 15 questions that are not yes/no are not used as yes/no inputs (M4.3)
- **If used:** the publisher is credited (CC BY 4.0)
- **Verdict:** eligible

## archive 16

- **What it holds:** a matrix of 190,672 rows (820 condition names, 654 columns, some headings repeated), and a description of each condition
- **Nature:** real data, by the owner's statement
- **Rights** (documented): the owner approved its use for all sources on 2026-11-24; no licence was verified. Basis: E87 (the owner's recorded decision on the rights)
- **Label origin** (**not documented**): how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known. Basis: open decision D-O1; the files cannot tell
- **Column meanings** (documented): every column is mapped to an item with a kind (symptom, sign, history, risk factor, measurement, other). Basis: M2.19, E102: approved by the doctor named by the owner, for the whole list at once
- **Meaning of a zero** (documented): a zero is 'asked, and the answer was no', by the owner's statement; the files can neither confirm nor refute it. Basis: E53 (the owner's statement; its scope over all archives is still to be confirmed by the owner, D-Z1)
- **Note:** See archive 12: the two agree name by name and are not independent sources.
- **Note:** A file name with 'verified' in it is not an independent clinical validation (the handoff's mapping).
- **Verdict:** not eligible
