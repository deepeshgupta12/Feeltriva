# M5.5 — The language and search parts, measured

Run of 2026-12-09, 14:50 to 15:43 (IST), `uv run python -m evaluations.language --online --prices …`, on the owner's
instruction (decision E150). The whole run with every prediction is in
`data/derived/evaluations/m5_5_20261209T101334Z.json` (outside Git). Measured texts: the gold messages written by the
assistant and the published knowledge; no person's words.

**The run is incomplete.** The owner's Anthropic credits ran out during it: 56 of the 61 extraction requests were
answered; the last five (`x03` and the four with a hidden instruction) and all 15 explanation requests were refused.
They are run again when credits are added. The measures below are of what was answered.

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

## Extraction (56 answered messages, 74 items; the vocabulary of mapping release 2, 933 names)

| Measure | Result |
|---|---|
| Items: precision / recall | 90.5 % / 90.5 % (67 right, 7 extra, 7 missed) |
| Present / absent / not sure, on the items found | 100 % / 100 % / 100 % (precision and recall) |
| Whose symptom (self or someone else), on the items found | 100 % |
| A time said, on the items found | precision 100 %, recall 94.4 % |

By kind of message (items): time 100 %; other person F1 95.2 %; negation 93.3 %; plain 90.9 %; uncertainty 87.5 %;
several at once 78.6 %.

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

## Explanations

Not measured: all 15 requests were refused for lack of credits (15, not 20: for five conditions none of the passages
found was about the condition itself).

## Time and money (prices read on 2026-12-09 from the official pages)

| Requests | Number | Tokens | Seconds, median / 95th percentile | Money |
|---|---|---|---|---|
| Anthropic, extraction (answered) | 56 | 2,711,917 in, 5,770 out | 2.102 / 4.124 | $10.96 |
| Voyage, embedding | 72 | 821 | 0.547 / 1.31 | $0.00005 (within the free tokens) |
| Voyage, reranking | 72 | 381,640 | 0.619 / 1.463 | $0.019 (within the free tokens) |

Also sent and refused: 5 extraction and 15 explanation requests to Anthropic. In all: 76 requests to Anthropic,
144 to Voyage.

**Per turn.** One extraction request with the full vocabulary carries about 48,400 input tokens: about **$0.19 a
message** at $4 per million input tokens. The vocabulary is the same in every request, so prompt caching (cache reads
at $0.20 per million for this model) would cut most of that; not built. The assistant's estimate before the run
(25,000 to 35,000 tokens a request) was too low.
