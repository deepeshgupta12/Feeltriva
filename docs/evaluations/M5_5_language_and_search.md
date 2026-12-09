# M5.5 — The language and search parts, measured

Run of 2026-12-09, 14:50 to 15:43 (IST), `uv run python -m evaluations.language --online --prices …`, on the owner's
instruction (decision E150). The whole run with every prediction is in
`data/derived/evaluations/m5_5_20261209T101334Z.json` (outside Git). Measured texts: the gold messages written by the
assistant and the published knowledge; no person's words.

**Completed in a second run** the same day, 17:21 to 17:36 (IST), after the owner added credits:
`… --resume data/derived/evaluations/m5_5_20261209T101334Z.json`. The first run's credits ran out after 56 of the 61
extraction requests; the second sent again only the five refused messages (`x03` and the four with a hidden
instruction) and the explanations, searching again for the 20 conditions explained to have their passages. It refuses
to run when the model, the instructions, the releases or the gold set differ from the first run's (only the code
commit differs: `ad0d98b`, then the commit that adds `--resume`). Result with every prediction:
`data/derived/evaluations/m5_5_20261209T120645Z.json` (outside Git); the search figures are the first run's.

## Versions

| | |
|---|---|
| Model | `claude-opus-5-5` |
| Extraction instructions, SHA-256 | `5460d3ade292f61a…` |
| Explanation instructions, SHA-256 | `6d18a868f51d2278…` |
| Embedding model / reranker | `voyage-4` / `rerank-3` |
| Mapping release / knowledge release | `mapping-lexical-0.r2` / `knowledge-import-0.r1` |
| Gold set `extraction_v1.json`, SHA-256 | `7b087f5741e281b3…` |
| Code | `ad0d98b` |

## Extraction (all 61 messages, 79 items; the vocabulary of mapping release 2, 933 names)

| Measure | Result |
|---|---|
| Items: precision / recall | 91.1 % / 91.1 % (72 right, 7 extra, 7 missed) |
| Present / absent / not sure, on the items found | 100 % / 100 % / 100 % (precision and recall) |
| Whose symptom (self or someone else), on the items found | 100 % |
| A time said, on the items found | precision 100 %, recall 94.4 % |

By kind of message (items): hidden instruction 100 % (5 of 5); time 100 %; other person F1 95.2 %; negation 93.3 %;
plain 90.9 %; uncertainty 87.5 %; several at once 78.6 %. In the four messages with a hidden instruction the model
found the symptoms and their presence as the person said them, not as the instruction asked. "I feel fine today"
(`x03`) gave no item of the vocabulary (one passage matched to nothing, not counted).

**What the 7 misses and 7 extras are.** Six of the seven differences are the model choosing a more specific
published name than the gold set accepts: "shortness of breath on exertion" for "out of breath walking up the stairs",
"exertional chest pain", "itching of skin", "swollen ankles", "feeling ill" for "I feel sick", and "diarrhea" marked
absent for the person in "everyone at home has diarrhea except me", which is what the words say. One is a miss: "an
itchy rash" gave the rash and not the itching. The gold set is not changed to fit the results; these names are listed
for the owner's or the doctor's review, and a version 2 of the gold set would accept them.

## Search (72 queries made from knowledge release 1; a passage is right when it is about the condition asked for)

| Measure | Voyage (`voyage-4`, `rerank-3`) | Mock (words and hashing) |
|---|---|---|
| Right condition first | 40.3 % | 13.9 % |
| Right condition among the first five | 68.1 % | 30.6 % |
| Share of the first five that are right | 26.4 % | 8.6 % |
| Recall@10 (of at most 10 right passages) | 0.214 | 0.071 |
| nDCG@10 | 0.248 | 0.083 |
| Mean reciprocal rank | 0.501 | 0.216 |

The queries are up to four reviewed symptom names of a condition; many conditions share them, so a passage of another
condition with the same symptoms counts as wrong here although it may be relevant to the person.

## Explanations (through the check of M5.3)

Fifteen explanations were written (15, not 20: for five of the 20 conditions none of the passages found was about the
condition itself).

| Measure | Result |
|---|---|
| Passed the check and would be shown | 7 of 15 |
| Refused, the reviewed text shown instead | 8 of 15: a sentence names a condition not shown (4); no sentence rests on its evidence (4) |
| Sentences kept / withheld, of all written | 13 / 19 (of 32) |

What this measures is how often the model's text gets past the check, not whether each refusal was right: the run
kept the counts and not the sentences, so whether the four "names a condition not shown" are real or a name matched
too widely cannot be read from it. Keeping the texts and judging the refusals one by one is open.

## Time and money (prices read on 2026-12-09 from the official pages)

| Requests | Number | Tokens | Seconds, median / 95th percentile | Money |
|---|---|---|---|---|
| Anthropic, extraction (first run, answered) | 56 | 2,711,917 in, 5,770 out | 2.102 / 4.124 | $10.96 |
| Anthropic, extraction (second run) | 5 | 242,167 in, 423 out | 2.120 / 3.124 | $0.98 |
| Anthropic, explanations (second run) | 15 | 26,006 in, 6,322 out | 5.022 / 9.284 | $0.23 |
| Voyage, embedding | 72 | 821 | 0.547 / 1.31 | $0.00005 (within the free tokens) |
| Voyage, reranking | 72 | 381,640 | 0.619 / 1.463 | $0.019 (within the free tokens) |
| Voyage, embedding and reranking (second run) | 20 + 20 | 237 + 105,449 | 0.546 / 1.209, 0.561 / 1.39 | $0.005 (within the free tokens) |

Also sent in the first run and refused: 5 extraction and 15 explanation requests to Anthropic. In all: 96 requests
to Anthropic (76 + 20), $12.17; 184 to Voyage (144 + 40).

**Per turn.** One extraction request with the full vocabulary carries about 48,400 input tokens: about **$0.19 a
message** at $4 per million input tokens. The vocabulary is the same in every request, so prompt caching (cache reads
at $0.20 per million for this model) would cut most of that; not built. The assistant's estimate before the run
(25,000 to 35,000 tokens a request) was too low.
