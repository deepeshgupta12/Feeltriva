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
labels have little to do with the columns. How the labels were assigned cannot be read from the files (open
decision D-O1). M4.2 looks at each source for exactly this before any further model is trained.

**Limits.** One machine and one operating system. The comparison allows numbers to differ by one part in a
thousand million, and none differed at all; on another machine the last digits of a sum may differ within
that. The reproduction says nothing about whether the data or the split are sound: it says the supplied
numbers are what the supplied code produces from the supplied files.
