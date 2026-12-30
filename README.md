# Feeltriva

**Understand your symptoms. Know your next step.**

Feeltriva is a conversational symptom-assessment and care-navigation product. A person describes
how they feel, confirms what the system understood, answers relevant follow-up questions and
gets a provisional next step plus a consultation-ready summary.

> **Status: engineering prototype in fixture mode.** Clinical mode is disabled. Everything the
> service returns today is a synthetic, nonmedical fixture ("Illustrative possibility A").
> Feeltriva does not confirm a diagnosis, has not been clinically validated and is not
> production-ready. The datasets it was scoped from have unknown origin and licence.

## What is in this repository

| Path | Contents |
|---|---|
| `apps/web` | React + TypeScript web app (mock and HTTP service adapters) |
| `services/api` | FastAPI transport, auth, ownership and the assessment application service |
| `services/mcp` | Product MCP adapter calling the same application service |
| `packages/clinical` | Bounded rule AST, answer validation, release bundles, synthetic fixture |
| `packages/llm`, `packages/inference`, `packages/retrieval` | Provider boundaries (mock / bundle-backed implementations only) |
| `pipelines/ingestion` | Archive verification, positional audit, reference loaders |
| `migrations` | Alembic migrations including row-level security |
| `infra` | Local Docker Compose stack (PostgreSQL, object store, Cassandra, the identity provider) and the Cassandra migrations |
| `tests` | Unit, API, PostgreSQL, MCP, ingestion and Cassandra suites |
| `specs`, `data_audit`, `experiments`, `figures` | Handoff contracts, measured audit and baseline results (unchanged) |
| `docs` | Product spec, plan, engineering log, decisions |

## Quick start (backend, fixture mode)

Requirements: Docker, [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 if needed).

```bash
cp .env.example .env                                         # local, non-secret development values
docker compose -f infra/docker-compose.yml up -d postgres    # PostgreSQL 18 + pgvector on 127.0.0.1:5440: the data
docker compose -f infra/docker-compose.yml up -d cassandra   # Cassandra 5.0.9 on 127.0.0.1:9043, logins on: the conversations (about a minute)
uv sync                                                      # install locked dependencies
uv run alembic upgrade head                                  # PostgreSQL: schema, constraints, row-level security
uv run python -m feeltriva_api.conversation_schema --wait 180   # Cassandra: roles, keyspace, tables; a second run changes nothing
uv run python -m feeltriva_api.seed                          # register the synthetic fixture release
uv run uvicorn feeltriva_api.main:app_factory --factory --port 8000
```

The service needs both: PostgreSQL holds the data (diseases, items, rules, releases, review) and the record of
what was done; Cassandra holds every conversation and nothing else (step C). No table in PostgreSQL holds what a
person said or was told.

Then, in another terminal:

```bash
curl -s localhost:8000/readyz
# {"status":"ready","database":"up","conversations":"up","clinical_mode":false,"release":"fixture-rules-0","synthetic_release":true}

AUTH='Authorization: Bearer dev:local-user'      # mock auth exists only in development/test
curl -s localhost:8000/v1/consent -H "$AUTH"     # the terms a person agrees to, with their version
curl -s -X POST localhost:8000/v1/sessions -H "$AUTH" -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-1' -d '{"consent_version":"consent-in-en-1","demographics":{"age_years":34}}'
```

A session starts only with the current version of the terms; any other version is refused
(409 `consent_version_not_current`). The owner accepted the wording on 2026-11-30; it has had a lawyer's reading (the owner's statement of 2026-12-01).

The fixture vocabulary is deliberately nonmedical: try the text `I have alpha but no beta`
(`escalation marker` triggers the urgent-state preview, `scope marker` the out-of-scope one).
Interactive API docs are at `http://localhost:8000/docs` in development.

### Sign-in (identity provider)

Accounts and passwords are kept by [Zitadel](https://zitadel.com), self-hosted as one container of the stack
(M6.4a1). The service reads its tokens (M6.4a2), and a person signs in on a page of the web app itself, with an
email address and a password (M6.4a3, owner decision E129): the service takes what was entered to Zitadel as its own
sign-in account and keeps none of it. To start it and set it up:

```bash
docker compose -f infra/docker-compose.yml up -d zitadel     # Zitadel v4.16.0 on 127.0.0.1:8085; its data in a database of its own on the PostgreSQL above
uv run python -m feeltriva_api.identity_setup --wait 120     # email and password only; the API's project and roles, the web app's client, the MCP server's project, the service's sign-in account (its token in data/derived/identity/sign-in.pat); a second run changes nothing
```

The review workspace (`/review`) uses the same sign-in: it opens only for an account that has the role `reviewer`, which the administrator gives in Zitadel's console, and decisions are recorded under that account (M6.4a4). To use the app signed in, run the service in token mode with the six `AUTH_` settings the set-up command prints
(they are also in `data/derived/identity/identity.json`), and the web app with `pnpm dev:signin`, which reads the
provider's address and the app's client number from that file:

```bash
AUTH_MODE=jwt AUTH_ISSUER=… AUTH_JWKS_URL=… AUTH_AUDIENCE=… AUTH_ROLES_CLAIM=… AUTH_SCOPE_ROLES='*' \
  uv run uvicorn feeltriva_api.main:app_factory --factory --port 8000
cd apps/web && pnpm dev:signin                               # http://localhost:5173, sign-in on the app's own page
```

Its own console is at `http://localhost:8085/ui/console`. The first administrator signs in as
`admin@feeltriva.localhost` (the name with the organisation's domain; `admin` alone is not found), with the
development password of the compose file, and is asked for a new one. Since M6.4a7 a person creates their own account on the app's
sign-in page ("Create an account": email and password, the address not confirmed; owner decision E157). There is no
password reset: the administrator sets a forgotten password anew. Since M6.4a6 an account needs no role to use the app (`AUTH_SCOPE_ROLES='*'`); only the review workspace needs
the role `reviewer`.

Giving a role in the console (walked through in a real browser on 2026-12-04, Zitadel v4.16.0): **Role
Assignments** in the top menu lists each person's roles per project; click the person's row for "Feeltriva API",
tick **reviewer** (or **user**) in "Change role assignment", and press **Change**; the console answers "Role
assignment updated." A role in the project "Feeltriva MCP" is given the same way. A person with no role yet in a
project is given one with **New** on the same page.

Development only: plain http on 127.0.0.1, development passwords and master key in the compose file. The set-up
command says so while the administrator still has the development password, and anywhere else it refuses plain
http and that password (M6.4a1a). `uv run python -m feeltriva_api.identity_setup --retire-token` removes the
set-up account's token at Zitadel and on disk; after it, the set-up and the tests of the provider need a new
token from the administrator, so on a developer's machine it is normally left in place.

## Quick start (web app)

Requirements: Node 22.22 or newer and pnpm.

```bash
cd apps/web
pnpm install
pnpm dev        # http://localhost:5173  design demo: in-memory sample scenarios, no backend needed
pnpm dev:api    # http://localhost:5173  live mode: every action goes through the API on :8000
pnpm dev:review # http://localhost:5173  live mode with the review workspace at /review: notes and decisions are recorded by the API under the reviewer name "owner"
pnpm dev:signin # http://localhost:5173  live mode with sign-in by email and password on the app's own page; the API on :8000 in token mode (see "Sign-in" above)
```

The web app has one port, 5173, and the three commands above are run one at a time: each refuses to
start while another holds the port, so stop the one that is running first (owner's instruction,
2026-11-24: nothing is started on port 5174).

In the design demo, **Demo tools** (top right) switches between the ten scenarios and turns on
the reviewer preview. In live mode, type the fixture vocabulary (`I have alpha but no beta`,
`escalation marker`). Identity and session state are held in memory only, so reloading the page
starts fresh by design.

```bash
pnpm typecheck && pnpm lint && pnpm test && pnpm build
pnpm smoke      # real Chrome against :5173 — routes, ten scenarios, four viewports
pnpm a11y       # accessibility measurements in real Chrome against the design demo on :5173 (docs/ACCESSIBILITY_AUDIT.md)
pnpm a11y:review   # the same on the review workspace (needs the API and `pnpm dev:review`; reads only)
pnpm e2e:live   # real Chrome against :5173 in live mode (`pnpm dev:api`) + the API — intake to deletion through REST
pnpm e2e:rules  # real Chrome against :5173 in live review mode (`pnpm dev:review`) + the API: every urgency rule on the screen in the words of the review document; reads only
```

### Tests

```bash
uv run ruff check . && uv run mypy packages services pipelines evaluations
uv run python -m evaluations smoke                # the six evaluation harnesses on invented cases (CI); `full` on the real data
uv run pytest                                    # SQLite for the data, conversations in memory; no service needed
TEST_DATABASE_URL=postgresql+psycopg://feeltriva_app:feeltriva_app_dev@127.0.0.1:5440/feeltriva_test \
TEST_MIGRATION_DATABASE_URL=postgresql+psycopg://feeltriva:feeltriva_dev@127.0.0.1:5440/feeltriva_test \
TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 \
  uv run pytest                                  # as the service runs: the data on PostgreSQL, the conversations on Cassandra
```

Each of the two pairs of variables can be given alone. With the PostgreSQL pair the tests of row-level security
and of requests that arrive together run; with the Cassandra pair the conversations are kept on the node, in a
keyspace and with a role made for the run, and the tests of the node itself run.

With the six archives in `data/raw/` the second command also runs the tests that read the real
files (about one minute longer). Add `TEST_OBJECT_STORAGE_ENDPOINT=http://127.0.0.1:9010` to
include the test against the running object store.

### Source data (optional)

The six source archives are not in the repository. Place `archive(11).zip` … `archive(16).zip`
unchanged in `data/raw/`, then:

```bash
uv run python -m feeltriva_ingestion verify      # SHA-256 against the manifest + ZIP safety checks
uv run python -m feeltriva_ingestion audit       # positional audit; must reproduce data_audit/audit.json
uv run python -m feeltriva_ingestion load        # pending crosswalks and statements into PostgreSQL
uv run python -m feeltriva_ingestion load-cases     # 1.37 M case rows in 20,000-row batches (about 35 min, 1.7 GB)
uv run python -m feeltriva_ingestion load-features  # 14.8 M feature values (zeros are not stored; 15 – 60 min, 3.3 GB)
uv run python -m feeltriva_ingestion load-lists     # 1.2 M listed symptoms + declared-count checks (about 12 min)
uv run python -m feeltriva_ingestion load-chunks    # 85 narrative files -> 3,651 pending chunks (seconds)
uv run python -m feeltriva_ingestion search-text "night cough wheezing"   # review search over pending text
uv run python -m feeltriva_ingestion load-evidence  # pending disease–feature proposals (about 13 min)
docker compose -f infra/docker-compose.yml --profile storage up -d objectstore   # private S3-compatible store on 127.0.0.1:9010
uv run python -m feeltriva_ingestion store-archives # the six ZIPs, unchanged, verified, in a versioned bucket (seconds)
uv run python -m feeltriva_ingestion completeness   # read-only check of everything above against the handoff's mapping table (6 – 8 min)
uv run python -m feeltriva_ingestion load-release    # trace archive 15 to its source release; store the publisher's question dictionary (about 30 s)
uv run python -m feeltriva_ingestion derive-meanings # proposed kind and zero meaning per column, pending review (about 20 s)
uv run python -m feeltriva_ingestion load-answers    # the answers behind archive 15's questions that are not yes/no, from the source release (first run about 80 min)
uv run python -m feeltriva_ingestion load-conditions # what the source release lists per condition: symptoms, antecedents, severity, ICD-10; all pending (1 – 3 min)
uv run python -m feeltriva_ingestion link-answers   # E2E1f1: how often each answer of the 15 questions with several answers was given per condition, train set only; all pending (about 2 – 4 min; run load-answers first)
uv run python -m feeltriva_ingestion.choice_words  # E2E1f2a: the 15 questions with several answers in a doctor's words, their answers and the 165 places in everyday words; counts and sends nothing, and stores the question each one is asked after (E2E1f3a); `--online` (only on the owner's instruction) writes what is missing, 3 requests
uv run python -m feeltriva_ingestion link-vocabularies # candidate ICD-11 and LOINC codes, from the saved answers; sends nothing (seconds). With --online it asks WHO for what is not saved (a first run about 40 min)
uv run python -m feeltriva_ingestion link-ontologies   # candidate HPO and MONDO terms from two local files; nothing leaves this machine (about 15 s)
uv run python -m feeltriva_ingestion import-identifiers # SNOMED CT and ICD-11 identifiers that MONDO marks equivalent, from the saved answers; sends nothing. With --online it asks WHO for what is not saved (a first run about 4 min)
uv run python -m feeltriva_ingestion suggest-relations # possible synonyms and subtypes for review; nothing is merged (seconds)
uv run python -m feeltriva_ingestion extract-claims    # every statement split into single claims with exact spans, pending review (seconds); add --remake after a change of the rules
uv run python -m feeltriva_api.rule_drafts             # the draft urgency rules checked against the feature vocabulary and stored pending (nothing approved, nothing served)
uv run python -m feeltriva_api.response_text_sets      # the four response texts stored as the file has them, for a reviewer's decision (seconds)
uv run python -m feeltriva_api.serving_bundle          # the serving bundle assembled from the current releases, written to data/derived/ (seconds)
uv run python -m feeltriva_ingestion.condition_relationships  # E2E1g3a: typed relationships between conditions proposed for review (the owner's pairs and MONDO's hierarchy, offline; sends nothing; a second run adds nothing)
uv run python -m feeltriva_api.condition_relationships  # E2E1g3a: lists them (--q words, --status); --approve or --reject ID with --reviewer, --note (and --implication: an approval needs a clinical implication)
uv run python -m feeltriva_api.condition_aliases       # E2E1g3c2: other names of conditions, proposed with evidence (--propose), listed, approved (with a clinical implication) or rejected; used only to find evidence
uv run python -m feeltriva_ingestion.medlineplus_review sample  # E2E1g3c1: the frozen reference sample of relationships and its blinded review file, from the cached MedlinePlus file and the stored evidence (offline; data/derived/medlineplus/review/)
uv run python -m feeltriva_ingestion.medlineplus_evaluation build  # E2E1g3d2b: the unseen MONDO batch for the independent evaluation, offline and outside the database; `draw --report PATH` draws the sample and writes the blinded review files (data/derived/medlineplus/evaluation/); `package` (E2E1g3d2c1) one frozen folder per reviewer: the sheet, the instructions and the MedlinePlus text
uv run python -m feeltriva_ingestion.medlineplus_independent receive --role primary PATH  # E2E1g3d2c2: a returned review file kept as it came and accepted only when it is the frozen sheet filled in; `measure --report PATH` measures the accepted labels (offline); `--review hpo` for the HPO sheet (E190)
uv run python -m evaluations.urgency --report docs/review/urgency_evaluation.md  # milestone 1B: the urgency evaluation suite on the real serving bundle with stand-in models (nothing sent); `python -m feeltriva_clinical.urgency_vocabulary --report docs/review/urgency_vocabulary.md` the pending vocabulary draft checked and reported
uv run python -m feeltriva_ingestion.medlineplus_evaluation_hpo build  # E2E1g3d2d2: HPO as a third population, its hierarchy and shared terms apart, offline and outside the database; `draw --report PATH` draws the sample and writes the HPO packages
uv run python -m feeltriva_ingestion.medlineplus_measure_three  # E2E1g3d1: rules version 3 (or `--version 3.1`) against the frozen reference labels, development results (offline, reads only); --report PATH writes docs/review/relationship_evidence_rules_three.md (3.1: relationship_evidence_rules_three_one.md)
uv run python -m feeltriva_ingestion.medlineplus_measure  # E2E1g3c4: rules-1, rules-2 and rules-2 with approved other names measured against the frozen reference labels: precision, recall, F1, weighted estimates, confusion matrices, misses by cause (offline, reads only); --report PATH writes docs/review/relationship_evidence_measurement.md
uv run python -m feeltriva_ingestion.medlineplus_evidence  # E2E1g3b: MedlinePlus evidence for every proposed relationship from the cached health topic file (offline; --online, only on the owner's instruction, asks MedlinePlus for its newest file, every request counted in data/derived/medlineplus/requests.jsonl); --report PATH writes the audit
uv run python -m feeltriva_api.coverage_audit         # E2E1g2: how each condition is covered, one row per condition in data/derived/coverage_audit/ (outside Git); reads only, sends nothing (about 20 s; with ORDERING_MODEL_PATH and ORDERING_MODEL_SHA256 also the classifier's columns)
uv run python -m feeltriva_api.plain_words             # E2E1c1: how many symptoms have everyday words; sends nothing. With --online (owner's instruction only) Claude writes the missing ones, each checked by rule and read back, every request counted
```

Neither command contacts WHO unless it is run with `--online` (decision E98): by default both work from the answers saved in
`data/derived/icd_cache/`, send nothing, and count what has no saved answer as not asked. With `--online` a command reports
every request it sent. `link-vocabularies --online` needs a WHO ICD API key in `.env` (`ICD_API_CLIENT_ID`, `ICD_API_CLIENT_SECRET`; see `.env.example`) and
the LOINC release (`Loinc_2.83.zip`) in `data/raw/`. It sends only term text (a column heading or a disease label) to the
WHO API. `load-release` needs the DDXPlus release (`22687585.zip`, registered in `specs/supplementary_sources.json`) in `data/raw/`.
`link-ontologies` needs `hp.json` (HPO) and `mondo.owl` (MONDO) in `data/raw/`; each is read only when its checksum and release
are the registered ones. It writes every name's outcome to `data/derived/review/ontology_links.csv`, outside Git. Labels that
are abbreviations (`gerd`, `copd`) are linked only through `specs/confirmed_readings.json`, where a named person has confirmed
the full name each stands for. `import-identifiers` takes, for every label with a MONDO link, the SNOMED CT and ICD-11
identifiers MONDO marks equivalent; it sends only ICD-11 entity numbers to the WHO API, to fetch official titles and codes.
No code of any vocabulary is shown to a user: the links are for the internal database (`docs/DECISIONS.md` E63).
Reviewers can list the links at `GET /internal/v1/review/terminology-links` and approve or reject one through
`POST /internal/v1/review/decisions` with the target type `terminology_link`; a decision carries the reviewer's name and a note.

The three look-ups also store what they could not link, for a reviewer (`link_proposals`, migration 0019): for every
name without an ICD-11 link its close or weak search result, or that the search found nothing; every name without an HPO
or MONDO link with its reason and near terms; and the identifiers of a label for which MONDO gives several. None of these is a link. Reviewers list them at
`GET /internal/v1/review/link-proposals` (in the web app: "Suggested matches") and confirm or reject one with the target
type `link_proposal`; confirming makes the link, approved under the reviewer's name, and the rules for every link apply.

`completeness` prints, for each of the 27 rows of the source-to-target table in
`docs/04_DATA_MAPPING.md`, the loaded value next to the expected one and exits with status 1 on
any mismatch. It confirms that the data is loaded as the handoff requires. It is not a clinical
check: everything it looks at is pending review or carries a reviewer's recorded decision, and a
row whose status was changed by no reviewer is reported as a mismatch.

### MCP

```bash
FEELTRIVA_MCP_BEARER_TOKEN=dev:local-user uv run python -m feeltriva_mcp     # stdio transport
uv run python -m feeltriva_mcp.remote                                        # the same tools over HTTP: http://127.0.0.1:8100/mcp
```

The product MCP server exposes the same assessment service as the REST API. It is unrelated to
GitNexus, the developer code-intelligence index described in `CLAUDE.md`.

Over HTTP the server is an OAuth resource server: it issues no tokens, publishes where they come
from at `/.well-known/oauth-protected-resource/mcp`, and accepts a token only when it was issued
for the server (`MCP_RESOURCE_URL`, or with Zitadel the MCP project's number, `MCP_AUTH_AUDIENCE`). Each tool
needs its own scope. With Zitadel (M6.4a5) the server runs with the three `MCP_AUTH_` settings the set-up command
prints, beside the `AUTH_` ones; an MCP caller signs in with the client the set-up registers for it, on the web
app's sign-in page, and returns to a loopback address on its own machine; a token issued for the API is refused.
Zitadel cannot register a client by itself, so a caller is given that client's number. A person needs the role
`user` in the project "Feeltriva MCP" as well. With the development sign-in a `dev:<name>` token is accepted:

```bash
curl -s -X POST http://127.0.0.1:8100/mcp -H 'Authorization: Bearer dev:local-user' \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## Progress

| Step | State |
|---|---|
| M0 Bootable project and contracts | Backend, migrations, auth, generated web client, CI (backend and web jobs) done |
| M1 Reproducible ingestion | Verification, audit, reference load, 1,365,363 case rows, 16,013,976 feature rows, 3,651 narrative chunks, 22,059 pending evidence proposals, the six raw archives in a private, versioned object store, and a completeness check of all of it against the handoff's mapping table (235 checks, 0 mismatches) done. Everything loaded is still `pending` review |
| M2 Reviewable knowledge model | Review API and reviewed-only serving done. Feature meanings proposed from the data for all 1,962 column and list-term mappings, each with its basis, pending review ([`docs/review/feature_meanings.md`](docs/review/feature_meanings.md)); archive 15 is traced row for row to its source release, whose own question dictionary settles all 223 of its questions; for its 15 questions that are not yes/no the answers themselves are loaded from that release (7,026,873 answers), and what the release lists for each of its 49 conditions is stored as pending source-provided evidence (888 rows) and ICD-10 links (49). Candidate ICD-11 codes for 405 of 960 disease labels and 166 of 738 named symptom terms, and 10 LOINC codes, stored pending review. Candidate HPO and MONDO terms for 625 of 960 disease labels and 246 of 738 named terms (1,167 links, 25 of them through the owner's confirmed readings of abbreviated labels), stored pending review; counting ICD-11 as well, 680 disease labels and 300 named terms have at least one candidate. 467 synonym and subtype suggestions in the review queue (`GET /internal/v1/review/relation-suggestions`), none merged. Through those MONDO links, 527 SNOMED CT identifiers and 218 further ICD-11 links (official WHO titles) are stored pending review; 475 of 960 disease labels now have an ICD-11 candidate and 501 a SNOMED CT identifier. Vocabulary links can be decided through the review API; 11 of 2,493 have been (5 approved, 6 rejected by the owner). A decision has its consequences built in: rejecting a MONDO link retires the links taken through it, and the general term is the default where a term has a broader and a narrower ICD-11 candidate. The SNOMED CT release itself could not be obtained. The 2,952 narrative statements are split into 8,742 single claims with exact spans, pending review. A first urgency rule set is drafted from published warning signs and stored pending: 20 rules, unreviewed and not served (review document: [`docs/review/urgency_rules_draft.md`](docs/review/urgency_rules_draft.md); the finished text awaiting approval: [`docs/review/urgency_rules_final.md`](docs/review/urgency_rules_final.md)). The owner approved all 20 rules and the rule set on 2026-11-23, recorded through the review API under the owner's name; no doctor has reviewed them. An approved rule set can be published as an immutable, numbered release with rollback, and clinical mode starts only on the current release; release 1 of the urgency rules was published on the owner's instruction on 2026-11-23; nothing is served. A reviewer can merge two disease labels and split them again, with a history that cannot be changed; no label has been merged. A reviewer can approve features and diseases, and what is approved can be published as an immutable, numbered mapping release with rollback; the owner approved the 85 features the urgency rules name on 2026-11-24, recorded under the owner's name, and mapping release 1 with those 85 features was published on the owner's instruction the same day. Approved statements and evidence can be published as an immutable, numbered knowledge release pinned to a mapping release, with rollback; content is held back while its source's rights are undecided; the owner approved all 14 sources on 2026-11-24 (the owner's decision; no licence was verified by the assistant). No statement or evidence row is approved yet, so no knowledge release exists. The four response texts of a release ([`docs/review/response_texts_draft.md`](docs/review/response_texts_draft.md)) are approved by the owner and stored. The serving bundle is assembled from the current rule release, the current mapping release and the approved texts (`uv run python -m feeltriva_api.serving_bundle`): 20 rules, 85 features, 4 texts; it passes the clinical-mode checks and is not served, because clinical mode is off and has no real extraction provider yet. Serving views over the published releases exist (PostgreSQL): condition information is read from them only, so content is served when it is in the current release, still approved, with an approved source, and not expired; nothing is in them yet. A reviewer can list and decide the single claims and the parts of the text files through the review API; an approved list item that names a feature becomes evidence, and an approved part of a text becomes a statement. The web review workspace reads and writes through the review API in live mode (`pnpm dev:review`); the close vocabulary results and the urgency rules in words are not on a screen yet Names the look-ups could not link are stored for review and shown on the "Suggested matches" screen: 4,587 rows on the real data, 2,103 of them a term a reviewer can confirm (431 close and 239 weak ICD-11 results among them); confirming makes the link (M2.4b, M2.4f) The urgency rules are shown on the review screen in the words of the review document, compared by a test and by a read-only browser check on all 20 rules (M2.4c) The review workspace, live and in the design demo, is worded for a reader who is neither a programmer nor a clinician (M2.4d, M2.4g, decision E97). The look-ups that use the WHO ICD API send nothing unless run with `--online` (M2.4e, decision E98) Duplicates are counted by kind with `python -m feeltriva_api.duplicates`; condition names that are one condition are merged by rule, keeping every name (M2.18, decision E101) An approval a reviewer gives for whole lists is entered with `python -m feeltriva_api.list_approval`, only on rows that say one thing on their own; the others stay pending with the reason (M2.19, decision E102) Two names for one symptom or other item are merged like two condition names: one is kept, the other stays as another name, and published lists read it through the kept item (M2.20, decision E105) |
| M3 Fixture-mode vertical slice | Service, REST, contract tests, MCP over stdio and over HTTP (a token is accepted only when it was issued for the MCP server; no identity provider is connected yet, M3.11) and the web app done; web verified against the live API in a browser (62 checks). Every answer type of the handoff is supported, the date type since M3.14. Follow-up questions are chosen by safety, essentials, information value and burden (M3.8); a question about clinically relevant context is asked only when its rule applies and can always be declined (M3.9); requests are limited per caller (M3.13); a session starts only after an agreement to the current terms, whose wording is a draft, and the choice about improving the product is separate and off unless given (M3.16); a conversation is kept in the person's list only when they chose that, and the list is the service's (M3.10); the running service deletes conversations older than 30 days by itself, once a day (M3.16b) |
| C User conversations on Apache Cassandra (replaces the PostgreSQL session tables) | Conversations are on Cassandra and nowhere else (C2 to C10 done). The service works through one storage interface (C3); the Cassandra store behind it applies a change whole or not at all, names the caller in every statement and holds nothing readable without the service's key (C4 to C7); a conversation ends 30 days after its start by itself (C8); the six PostgreSQL tables are gone and the whole suite runs on PostgreSQL with Cassandra in CI (C9, C10). Running it is written down and drilled on one node (C11, `docs/CASSANDRA_OPERATIONS.md`): a copy always has an end of at most 30 days, and a restore drill brings 200 of 200 invented conversations back the same. A daily check reads every item, question, condition and release the conversations name and reports any that is not in PostgreSQL or was taken out of use (C12). Step C is complete; several nodes are a matter of hosting (M6.4) |
| M4 – M5 Modelling, retrieval and LLM adapters | M4 done; M5 started: M5.1, the Anthropic adapter for extraction and explanation, built and tested with a stand-in client, not switched on (the provider's data terms are not yet recorded as reviewed). M5.2: search over the current knowledge release (published for it on 2026-12-09: 6,477 statements, 3,528 passages): PostgreSQL full text and pgvector fused, reranked, filtered by review state, expiry, source and age, with one bounded hop to reviewed evidence; Voyage AI is configured, but its index is not built yet: Voyage refused the run with 429 (too many requests a minute). M5.3: with the Anthropic provider the model writes the explanation of each shown possibility from its reviewed evidence, and code checks every sentence; what fails keeps the reviewed text. M4.7: the reviewed label merges change the ceiling by nothing that matters (91.58 % and 89.44 %). M4.1: the supplied baseline reproduced and rejected. M4.2: a data card per source (`docs/DATA_CARDS.md`); archive 11 refused. M4.3: model views and a split that keeps identical profiles on one side. M4.4: four models per source. M4.5: each source's chosen model calibrated and tested once: archive 12 87.13 % first choice right (96.29 % among the first three), archive 16 84.90 %, archive 15 99.73 % (simulated), archive 14 at chance. The best possible with these features is 91.58 % (12) and 89.44 % (16). M4.6: model cards (`docs/model_cards/`); no model is a candidate (no independent data, no safety measure). Figures: below. Record: `docs/MODEL_RECORDS.md` |
| P Pilot readiness: source integrity and the consultation (E208 – E212) | Withdrawn descriptions leave every channel, stored results included; the follow-up questions are chosen over all 750 conditions apart from what is shown; intimate questions wait until the person's words make them fitting; after the first message the app invites the person to add anything else (with starters for when it began, how bad it is, where, and what makes it worse or better), and an empty result leads back to add it; during an urgent handoff another warning sign can be told while the guidance stays on screen; the MedlinePlus review sheet is checked whole and replaced in one step. Measured offline on 483 frozen consultations and 200 synthetic people with a complete history ([`docs/review/more_details.md`](docs/review/more_details.md), [`docs/review/emergency_discovery.md`](docs/review/emergency_discovery.md)); no clinician has reviewed the safety proposals; nothing is deployed and no real patient has used it |
| L Continuous learning: automated retraining, evaluation gates, promotion | Planned, not started |
| M6 – M7 Pilot, expansion | Not started |
| G GitNexus code intelligence | Indexed; dependency check documented |

Every handoff requirement is traced to its status and sub-step in
[`docs/TRACEABILITY.md`](docs/TRACEABILITY.md) (203 requirements; the current count is at the top of that file).

Work follows [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md): steps and sub-steps with
a verification command and status each. Test results, bugs and resolutions per sub-step are in
[`docs/ENGINEERING_LOG.md`](docs/ENGINEERING_LOG.md); decisions made and still open are in
[`docs/DECISIONS.md`](docs/DECISIONS.md).

## Model figures (M4)

Measures only, no case; not a clinical result. SVG and PNG in [`docs/images/m4/`](docs/images/m4/), written by
`python -m feeltriva_training.figures` and drawn to PNG by `pnpm figures:png ../../docs/images/m4` (in `apps/web`).
Archive 15's cases are simulated by their publisher.

The owner chose to serve one archive-15 model (run `2f49a2a9e1d75fad`, gradient boosted trees with unsaid details left
unknown) to order possible explanations only, from E2E1f3c2 on (E171): never shown, not a probability, measured on
validation only. With few details known it is right first 40 % of the time with 3, 55 % with 5 and 80 % with 10
(`python -m feeltriva_training.few_details --views data/derived/m4_3/<manifest> --run <run_id>`; its card is
[`docs/model_cards/archive-15--gradient_boosted_trees--unknown.md`](docs/model_cards/archive-15--gradient_boosted_trees--unknown.md)).
It knows 23 of the 750 possible explanations; the other 727 are found and ordered by their reviewed symptom links alone
(the coverage audit, [`docs/review/condition_coverage.md`](docs/review/condition_coverage.md), E2E1g2).

![Validation: first choice right, by source and model](docs/images/m4/validation-top1-by-model.png)

![Test: first choice right, chosen model against the most common label, with 95 % intervals](docs/images/m4/test-top1-with-intervals.png)

![Results of the chosen models](docs/images/m4/summary.png)

The charts of each chosen model (reliability, risk and coverage, most frequent confusions, learning curve) are in
the same folder, named `archive-<n>-<chart>.png`, and in its model card in `docs/model_cards/`.

## Data sources and attribution

Archive 15 is the **DDXPlus** dataset: Arsene Fansi Tchango, Rishab Goel, Zhi Wen, Julien Martel, Joumana Ghosn,
*DDXPlus Dataset (English)*, [doi:10.6084/m9.figshare.22687585.v2](https://doi.org/10.6084/m9.figshare.22687585.v2),
licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Its files here are a 0/1 rendering of that release
(every row is traced to it; see `docs/DECISIONS.md` E55). Its patients are **simulated**: the publisher states that they were
"synthesized using a proprietary medical knowledge base and a commercial rule-based AD system". Question headings and
question texts from that release appear in `docs/review/` and `data_audit/`.

The origin of the other five archives is not documented; see `docs/DECISIONS.md` E30.

Candidate codes come from four vocabularies. The link lists themselves are kept in the private database, not in
this repository (`docs/DECISIONS.md` E56). The SNOMED CT release could not be obtained (`docs/DECISIONS.md` E60); on the
owner's decision (E62) the SNOMED CT concept identifiers and ICD-11 entity numbers that MONDO lists as equivalent to its
terms are stored as internal candidates. No SNOMED CT name, description or hierarchy is held.

- **ICD-11:** International Classification of Diseases, Eleventh Revision (ICD-11), World Health Organization (WHO) 2019,
  <https://icd.who.int/browse11>. Licensed under the Creative Commons Attribution-NoDerivatives 3.0 IGO licence
  (CC BY-ND 3.0 IGO).
- **LOINC:** This material contains content from LOINC (http://loinc.org). LOINC is copyright © Regenstrief Institute, Inc.
  and the Logical Observation Identifiers Names and Codes (LOINC) Committee and is available at no cost under the license at
  http://loinc.org/license. LOINC® is a registered United States trademark of Regenstrief Institute, Inc.
- **HPO:** This product is using the Human Phenotype Ontology (release 2026-09-01). Find out more at
  http://www.human-phenotype-ontology.org. Sebastian Köhler, Sandra C Doelken, Christopher J. Mungall, Sebastian Bauer,
  Helen V. Firth, et al., *The Human Phenotype Ontology project: linking molecular biology and disease through phenotype
  data*, Nucl. Acids Res. (1 January 2014) 42 (D1): D966-D974, doi:10.1093/nar/gkt1026. Its terms are stored unchanged:
  identifier, label and address.
- **MONDO:** Mondo Disease Ontology, release 2026-11-03, licensed
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). *Mondo: integrating disease terminology across communities*,
  Genetics, <https://doi.org/10.1093/genetics/iyaf215>. Its terms are stored unchanged: identifier, label and address.

## Safety boundaries that the code enforces

- Clinical mode is off by default and refuses to start with synthetic or unapproved content.
- Unmentioned symptoms are unknown, never absent. An imported zero is not a denial.
- No numerical disease probability is exposed. The offline baseline scored below the majority
  comparator and is rejected for serving.
- A failed or incomplete assessment never renders as a completed or reassuring result.
- The person's words go to an outside language model only when `LLM_PROVIDER=anthropic` and all of its settings
  are given, including `ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING=true` and the record of the owner's review of the
  provider's data terms; otherwise the service does not start with it. Its answer is checked, not trusted: a quote
  not in the message, an item not in the vocabulary, a refusal, a timeout or malformed output gives "nothing was
  saved, please try again", never "no symptoms" (M5.1). The default extractor is the mock and calls nothing.
  The part of each request that is the same for everyone is cached by the provider (prompt caching): the
  vocabulary of the reading of a message for an hour, the evidence of a condition's explanation for five minutes.
  Measured on 2026-12-14: a message $0.33 when the cache is cold, $0.011 within the hour; an explanation $0.0096,
  then $0.0039 (E2E1p, E2E1p2).
- Raw datasets, secrets, model artifacts and session data stay out of Git and the code index.

## Documentation

Start with [`docs/HANDOFF_README.md`](docs/HANDOFF_README.md), then
[`docs/01_PRODUCT_AND_BUILD_SPEC.md`](docs/01_PRODUCT_AND_BUILD_SPEC.md),
[`docs/03_CONTRACTS_AND_REPOSITORY.md`](docs/03_CONTRACTS_AND_REPOSITORY.md) and
[`docs/04_DATA_MAPPING.md`](docs/04_DATA_MAPPING.md).
