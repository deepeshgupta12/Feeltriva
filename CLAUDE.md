# Feeltriva implementation instructions

Read README_START_HERE.md, docs/01_PRODUCT_AND_BUILD_SPEC.md,
docs/02_MEASURED_RESULTS.md, docs/03_CONTRACTS_AND_REPOSITORY.md,
specs/schema.sql and specs/openapi.json before coding.

Build in the staged order in the specification. Treat supplied crosswalks as lexical
candidates, not approved medical ontologies. Preserve original source rows and names.
Never label the offline baseline as clinically validated or expose its softmax as a
patient disease probability. Do not merge source case IDs across archives or splits.
Do not infer absence from unmentioned symptoms or import zeros without their meaning.

Clinical mode defaults OFF. Build the engine, schema and review workflow even when
real clinical rules are unavailable. Use clearly synthetic fixtures for code tests;
do not invent medical thresholds to make the demo appear complete. Use approved
source-linked clinical content for any eventual live guidance. Keep urgency screening
inside the assessment service, including on corrections and every new message.

Keep raw health data, private datasets, secrets, model artifacts and traces out of Git
and the GitNexus code index. Use redacted logs. Enforce caller ownership server-side.
Do not call external model providers until credentials and data handling are configured.
Never transmit user health data to development analytics or LLM tracing by default.

Codes and identifiers of outside vocabularies (ICD-11, LOINC, HPO, MONDO, SNOMED CT and any other source) are for the
internal database only. They are never shown to a user: not in the web app, not in an API or MCP response, not in
generated text. (Owner's instruction, 2026-11-18; decision E63.) The API's database role can read
`terminology_links` and set a decision on a row only inside a reviewer transaction (row-level security, migration 0008);
since M2.4b it can also add a row there, again only inside a reviewer transaction: the link a reviewer makes by confirming
a proposed term of `link_proposals` (migration 0019, decision E95). A user-facing request sees no row of either table.
Keep it so, and do not add a code field to a user-facing contract or route.

For each milestone: implement, run meaningful tests, document changes/limits and
update the handoff checklist. Verify API/SDK syntax against official installed-version
docs and pin dependencies. Do not report a deployment, model score, data mapping or
GitNexus graph as completed without actually producing and checking it.

Use GitNexus query/context/impact before relevant shared changes and detect_changes
before commit. Re-index the correct repo after substantive changes. It complements
rather than replaces tests. Preserve these instructions if indexing generates files.

## Working agreement for this repository

- **Milestones, one consolidated report each** (owner's instruction, 2026-12-23, replacing the rule of 2026-11-16 of
  one sub-step at a time with a stop after each). Related sub-steps are grouped into a milestone and carried out without
  waiting for confirmation between authorised activities. Each sub-step is still its own commit, with the impact
  analysis, the full tests, `detect_changes`, the re-index and the records below. Routine engineering defects are
  resolved without asking. **Stop and ask** for any decision involving clinical judgement, a material architecture
  change, a new external source, privacy, expenditure, licensing or production exposure. Do not grow a milestone into
  further research unless safety, correctness or pilot readiness requires it. At the end of each milestone, one
  consolidated report: (1) what was delivered, (2) what changed for the user, (3) before-and-after screenshots or a
  working demonstration, (4) measurable improvement, (5) tests run and results, (6) bugs found and resolved,
  (7) outstanding risks and dependencies, (8) what the owner can test personally (commands, and click-by-click steps
  with the expected result), (9) the next milestone and its expected product outcome. Every product-facing milestone has
  an output the owner can interact with or observe. Never provision paid infrastructure, expose the application
  publicly or begin real patient consultations without the owner's explicit approval.
- **Plan from the whole handoff, not a summary of it.** Before adding or starting a sub-step,
  check it against every relevant handoff document (`docs/01` – `docs/06`, `specs/`,
  `data_audit/`, `figures/`) and against `docs/FIGURES_CROSSCHECK.md`. A requirement that has
  no sub-step is a defect in the plan and is reported to the owner.
- Work follows `docs/IMPLEMENTATION_PLAN.md`. Surface the plan, log and current status to the
  owner at each sub-step; do not run long stretches of work without reporting what was done,
  what can be tested and what is still missing. One sub-step = one commit, pushed, with its
  status updated in the plan and an entry in `docs/ENGINEERING_LOG.md` (implementation, tests
  actually run with real results, each bug with cause and resolution). New decisions go in
  `docs/DECISIONS.md`. Keep `README.md` current with what really runs.
- After **every** sub-step, backend or frontend, give the owner (1) an update: what was done,
  what the impact analysis and tests showed, bugs found and their status; and (2) **the tests
  the owner should carry out themselves**: exact commands and, for anything visible, the
  click-by-click steps with what they should see. (Owner's instruction, 2026-11-16.)
- Keep the backend and one frontend running for the owner while working: API on
  `http://localhost:8000` and the web app on `http://localhost:5173`. **Port 5173 is the only web
  port. Nothing is ever started on port 5174** (owner's instruction, 2026-11-24). `pnpm dev`
  (design demo with sample data), `pnpm dev:api`, `pnpm dev:review` and `pnpm dev:signin` (live mode through
  the API; the second with the review workspace, the third with sign-in on the app's own page and the API in
  token mode) all use 5173, one at a time; run the one the owner's
  tests of the current sub-step need and say in every report which one is running. The browser
  test of the review workspace (`pnpm e2e:review`) uses no web port. Restart servers after
  changes that need it and say so.
- **The review workspace is written in plain words** (owner's instruction, 2026-11-24; decision E97): a
  person who is neither a programmer nor a clinician must understand every title, explanation, column
  heading, button and message. Use the word list of E97 for any new screen or message, put system codes
  into words through `apps/web/src/routes/review/live/words.ts`, and never change the stored data to do so.
- **No command contacts an outside service on its own** (owner's instruction, 2026-11-25; decision E98). The
  look-ups that use the WHO ICD API work from the answers saved in `data/derived/icd_cache/` and send nothing;
  run one with `--online` only when the owner has asked for that run, and report every request it sent. A new
  command that needs an outside service is built the same way: offline by default, an explicit switch, a count.
- Never commit `data/`, `.env`, archives or model artifacts. Stage paths explicitly.
- **Commit messages name no assistant and carry no co-author line** (owner's instruction, 2026-11-27). The same
  holds for pull-request text and for any list of contributors or authors. Commits made before that day are left as
  they are; history is not rewritten without the owner's word.
- **Four coding principles** (owner's instruction, 2026-12-09; from the guidelines of `multica-ai/andrej-karpathy-skills`).
  They hold for every sub-step from now on, beside the process above:
  1. *Think before coding.* State assumptions. When a requirement can be read two ways, name both and ask; do not
     pick silently. Say when a simpler approach exists. When something is unclear, stop and ask.
  2. *Simplicity first.* The least code that does what the plan row asks. No feature, option, abstraction or
     error handling that nothing needs. If it could be much shorter, make it shorter.
  3. *Surgical changes.* Touch only what the sub-step needs; match the existing style; do not improve, reformat or
     refactor neighbouring code. Remove only what your own change made unused; mention other dead code.
  4. *Goal-driven.* Turn the sub-step into checks first (a test that fails before and passes after), state the
     plan as steps each with its check, and loop until every check passes.
  A review of the code written before this date against these principles is to be done once the product works
  (owner, 2026-12-09); until then old code is not changed for this reason alone.

### GitNexus impact analysis before ANY code change (mandatory)

Owner's standing instruction (2026-11-16): **always run GitNexus impact analysis before making
any change to the code, and follow this process diligently.** It applies to every code edit:
application code, tests, migrations, scripts, CI and the web app. Documentation-only edits are
the single exception. No step may be skipped because a change "looks small".

For every change, in this order:

1. **Before editing — impact.** For each existing symbol you will modify, run GitNexus
   `impact` with `direction: "upstream"` (and `context` when the callers need reading).
   For new code, run `impact`/`context` on the existing symbols it will call, extend or be
   called from (the integration points). State the result — direct callers, affected flows,
   risk level — to the owner before editing.
2. **Stop and warn on HIGH or CRITICAL risk.** Report it to the owner and explain the plan for
   every listed caller before proceeding. Never ignore a HIGH/CRITICAL result.
3. **Make the change**, covering every caller the analysis listed.
4. **Run the real tests** (commands below): lint, type check, SQLite suite and PostgreSQL
   suite; the web checks when `apps/web` is touched. The graph never replaces tests.
5. **Before committing — `detect_changes`.** Compare the changed symbols and affected flows
   with the intended scope. Anything unexpected is investigated, not committed.
6. **Commit and push** the sub-step, then **re-index** (`gitnexus analyze --skip-agents-md`)
   so the index matches the new commit (`gitnexus status` must say up-to-date).
7. **Record it** in `docs/ENGINEERING_LOG.md`: the impact result, tests run with real numbers,
   bugs and resolutions, and the indexed commit.

Changes to shared modules and contracts deserve the most care: `specs/openapi.json` (the supplied contract, never
edited), `packages/contracts/openapi.json` (the product's contract: additions only, decision E110),
`services/api/feeltriva_api/{service*,conversations*,schemas,models,auth,db}.py`, anything in `packages/`,
`migrations/`, and `apps/web/src/api`.

Known limits of the graph in this repository (measured, see the engineering log, entry G):

- GitNexus cannot parse a source file larger than 32 KB; the file then silently has no call
  edges. Keep modules below that size (this is why the assessment service is split in three
  and the claim rules in two, `claims.py` and `claim_sentences.py`).
- REST route → service edges are resolved. MCP tool → `AssessmentService` edges are **not**
  (inherited methods called across package roots), and tests reach the service over HTTP, so
  they never appear as callers. Any change to a public `AssessmentService` method therefore
  also requires reading `services/mcp/feeltriva_mcp/server.py` and running `tests/mcp`.
- `detect_changes` maps diff hunks to the line ranges of the last index, so code inserted in the
  middle of a file makes every function below it look "touched" (measured in M1.13: `_h`,
  `source_id` and `read_csv_positional` were listed although their bodies were identical). Add new
  module-level code at the end of a file, and confirm any unexpected "touched" symbol against
  `git diff` before accepting or dismissing it.
- The index is local (`.gitnexus/` is ignored). Never run `gitnexus wiki` or publish the index.

### Commands

```bash
docker compose -f infra/docker-compose.yml up -d postgres      # local PostgreSQL on 127.0.0.1:5440
docker compose -f infra/docker-compose.yml --profile storage up -d objectstore   # object store on 127.0.0.1:9010
docker compose -f infra/docker-compose.yml up -d cassandra    # the conversation store on 127.0.0.1:9043, with logins on; the service needs it (step C; first start about a minute)
docker compose -f infra/docker-compose.yml up -d zitadel      # the identity provider (sign-in) on 127.0.0.1:8085, one container, its data in a database of its own on the PostgreSQL above (M6.4a1; ready in about 10 seconds)
uv sync                                                        # Python 3.12 environment from uv.lock
uv run alembic upgrade head                                    # PostgreSQL migrations (MIGRATION_DATABASE_URL)
uv run python -m feeltriva_api.conversation_schema --wait 180  # Cassandra: roles, keyspace and tables of the conversation store; a second run changes nothing
uv run python -m feeltriva_api.seed                            # register the fixture release rows
uv run uvicorn feeltriva_api.main:app_factory --factory --port 8000
uv run ruff check . && uv run pytest                           # lint + tests on SQLite, conversations kept in memory
TEST_DATABASE_URL=postgresql+psycopg://feeltriva_app:feeltriva_app_dev@127.0.0.1:5440/feeltriva_test \
TEST_MIGRATION_DATABASE_URL=postgresql+psycopg://feeltriva:feeltriva_dev@127.0.0.1:5440/feeltriva_test \
TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 \
  uv run pytest                                                # as the service runs: the data on PostgreSQL (RLS, concurrency), the conversations on Cassandra, in a keyspace made for the run
TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 uv run pytest tests/api tests/mcp tests/cassandra   # without PostgreSQL: the service's tests and the node's own tests with conversations on Cassandra (skipped or in memory without these two)
TEST_IDENTITY_URL=http://localhost:8085 uv run pytest tests/identity   # the identity provider as it is set up: sign-in policy, published keys, a signed token and whom it is for (skipped without the variable)
uv run python -m feeltriva_ingestion completeness              # read-only: loaded data vs the handoff mapping table
uv run python -m feeltriva_ingestion load-release              # trace archive 15 to its source release; question dictionary
uv run python -m feeltriva_ingestion derive-meanings           # proposed feature kinds and zero meanings (pending)
uv run python -m feeltriva_ingestion load-answers              # archive-15 answers that are not yes/no, from the release (run load-release first; first run about 80 min)
uv run python -m feeltriva_ingestion load-conditions           # what the release lists per condition, as pending source-provided evidence and links
uv run python -m feeltriva_ingestion link-answers              # E2E1f1: each answer of the questions with several answers counted per condition on the publisher's train set, stored as pending facts (run load-answers first)
uv run python -m feeltriva_ingestion.choice_words             # E2E1f2a: the questions with several answers in a doctor's words and their answers in everyday words; sends nothing; `--online` (only on the owner's instruction) writes what is missing, every request counted
uv run python -m feeltriva_ingestion link-vocabularies         # candidate ICD-11 and LOINC codes; other results stored for review. Works from saved answers and sends nothing; `--online` asks WHO for what is missing (needs the ICD key in .env; only on the owner's instruction)
uv run python -m feeltriva_ingestion link-ontologies           # candidate HPO and MONDO terms from hp.json and mondo.owl in data/raw (offline); names without a link stored for review
uv run python -m feeltriva_ingestion import-identifiers        # SNOMED CT and ICD-11 identifiers MONDO marks equivalent; several for one label stored for review. Works from saved answers; `--online` as above
uv run python -m feeltriva_ingestion suggest-relations         # possible synonyms and subtypes for review (nothing merged)
uv run python -m feeltriva_ingestion extract-claims            # statements split into single claims with spans (pending); --remake after a change of the rules
uv run python -m feeltriva_api.rule_drafts                     # the draft urgency rules, checked against the feature vocabulary and stored pending
uv run python -m feeltriva_api.response_text_sets              # the four response texts stored as the file has them, for a reviewer's decision
uv run python -m feeltriva_api.serving_bundle                  # the serving bundle assembled from the current releases (data/derived/, outside Git)
uv run python -m feeltriva_ingestion.condition_relationships  # E2E1g3a: typed relationships between conditions proposed pending (the owner's pairs, MONDO's hierarchy from data/raw/mondo.owl); offline; a second run adds nothing
uv run python -m feeltriva_api.condition_relationships        # E2E1g3a: lists the relationships; --approve/--reject ID --reviewer NAME --note "..." [--implication "..."] (an approval needs a clinical implication); nothing reads them to pass anything between conditions
uv run python -m feeltriva_api.condition_aliases              # E2E1g3c2: other names of conditions: --propose DISEASE_ID --alias --relation --source --url --passage --by; --approve/--reject ID --reviewer --note [--implication]; used only to find evidence, never shown, never merges conditions
uv run python -m feeltriva_ingestion.medlineplus_review sample  # E2E1g3c1: the reference sample (seed 20261221) and its blinded review file for the owner, a key file beside it that the reviewer does not open; offline
uv run python -m feeltriva_ingestion.medlineplus_evaluation build   # E2E1g3d2b: the unseen MONDO batch, built offline into data/derived/medlineplus/evaluation/ (never into the database), read by the four rules versions in memory; refuses to build it twice; then `draw --report docs/review/independent_evaluation_sample.md` (with BATCH_SHA256 pinned): the sample, the two blinded review files and the key; refuses to draw twice; then `package` (E2E1g3d2c1): one read-only folder per reviewer in evaluation/packages/ (sheet, instructions, MedlinePlus text), refuses to write over them; sends nothing
uv run python -m feeltriva_ingestion.medlineplus_independent receive --role primary PATH   # E2E1g3d2c2: a reviewer's returned file kept byte for byte (read-only, in evaluation/submissions/) and accepted only with every row once, the other columns unchanged and every label complete; the first accepted file per reviewer frozen; `measure --report PATH` the accepted labels against the frozen key, the populations apart; reads only, sends nothing; `--review hpo` for the HPO sheet
uv run python -m evaluations.urgency --report docs/review/urgency_evaluation.md   # milestone 1B (E195): the urgency evaluation suite, by dimension and model mode, on the real serving bundle with stand-in models; sends nothing (about 90 s). `python -m feeltriva_clinical.urgency_vocabulary --report docs/review/urgency_vocabulary.md`: the urgency vocabulary draft checked against the bundle; every expression pending, none active
uv run python -m feeltriva_ingestion.medlineplus_evaluation_hpo build   # E2E1g3d2d2: HPO's hierarchy and shared terms as two further populations (Feeltriva's hypotheses; hp.json read, never changed), built offline into evaluation/ and read by the four frozen versions in memory; refuses to build twice; then `draw --report docs/review/independent_evaluation_hpo.md` (with BATCH_SHA256 pinned): the sample, the HPO packages and key; refuses to draw twice; sends nothing
uv run python -m feeltriva_ingestion.medlineplus_measure_three  # E2E1g3d1: rules version 3's stored readings measured against the frozen labels as development results, after the baselines are checked; refuses missing or unreproduced readings and any of the 376 without one; `--version 3.1` for rules-3.1 (each version's other names pinned, E183); reads only, sends nothing; --report PATH (about 9 minutes; 3.1 about 15)
uv run python -m feeltriva_ingestion.medlineplus_measure      # E2E1g3c4: the stored readings of the three configurations measured against the frozen reference labels, on the pinned source file, mapping release, methods and other names (refuses if any of them or the labels changed; E180); reads only, sends nothing; --report PATH writes the measurement
uv run python -m feeltriva_ingestion.medlineplus_evidence     # E2E1g3b: what MedlinePlus says of each proposed relationship, from the cached health topic file in data/derived/medlineplus/ (offline); --online (only on the owner's instruction) asks MedlinePlus for its newest file, every request counted; --report PATH writes the audit; a stored row is never changed
uv run python -m feeltriva_api.coverage_audit                 # E2E1g2 (since E208 also which descriptions are withheld, by the source review or the checks of `description_checks.py`, and what the checks find in a shown one): how each condition is covered (identity, sources, links, description, classifier, urgency, place; since milestone 5 also the name and source as a person reads them, the citation, what is missing and what review remains), one row per condition in data/derived/coverage_audit/; reads only, sends nothing; the classifier's columns with ORDERING_MODEL_PATH and ORDERING_MODEL_SHA256
uv run python -m feeltriva_ingestion.medlineplus_descriptions  # E2E1g4: descriptions proposed from the MedlinePlus file already held, for the conditions whose names match a topic, each pending (the match and the text for a person to confirm), with the file, its date and checksum; reads the coverage audit's rows, writes data/derived/medlineplus/descriptions/ (outside Git); approves, stores, serves and sends nothing; `--review PATH` (E208) merges the owner's source review into the sheet: a pointed passage only when the file has the same words, an opening ending in a colon with its list, held rows without text, every row pending; a sheet already there is written over only with `--new-version LABEL` (E209), the old one kept read-only in `descriptions/history/`, and one holding the merged review only with `--review` again; a review is checked whole before any file changes (E210: no MedlinePlus rows, a condition twice or not on the sheet, a malformed code, an unknown action, another topic, a row without a decision or a decision of the sheet in place that would be lost are refused), and the sheet is replaced in one step from a checked temporary file, the old one kept with its SHA-256
uv run python -m feeltriva_api.concept_audit --report docs/review/concept_consistency.md   # 4A (E200): concepts shown alike (same name, question or alias), pairs that may mean the same, the twins of urgency signs screened alike, the bloating replay; reads the serving bundle only, sends nothing, merges nothing
uv run python -m evaluations.consultation --label adaptive [--strategy current] [--integration --classifier data/derived/m4_4/models/<run>.joblib] --report docs/review/consultation_evaluation.md   # 4D (E201, E203): 483 frozen synthetic consultations (100 conditions, natural complaints) through the service with stand-in models; routine, urgent and refused apart, each question's step, stops by reason, questions 1-5 and 6-10, strategies on the same cases; --integration reads the result through the product's path with the classifier (local mapping release); sends nothing; about 6 minutes a run; `--paired BEFORE AFTER [--allow SETTING]` (E205): case by case on the same frozen cases, refused on another population or an undeclared difference of classifier, mapping, code or setting, exit 1 on any urgent or emergency outcome lost or downgraded; `--cases-from LABEL` (E208) runs the frozen cases saved in a kept run again, so that a bundle with other conditions is compared on the same cases
uv run python -m evaluations.candidate_sensitivity --report docs/review/candidate_sensitivity.md --proposals docs/review/safety_question_proposals.md   # E209: the frozen consultations of a kept run (`--label`, default withheld) that reached an urgent or emergency handoff after a question, run again with each condition linking a detail of the case taken out alone; every outcome lost or lowered, and a proposal per warning-sign question for a clinician (all pending, nothing active); sends nothing (about 40 minutes)
uv run python -m evaluations.selection_experiments --variant NAME   # E211: a way of choosing the follow-up questions (signs-first, specificity, no-weighs-less, alternatives-once, minimum-two) tried on the 483 frozen consultations in a process of its own, the product's engine unchanged; `--report PATH` compares them (urgent lost or gained, the 25 question-dependent handoffs, 222 and 410, premature stops, conditions shown); `--alternatives PATH` the pairs of alternatives in the urgency rules asked one after the other, for a clinician; sends nothing (about 15 minutes a variant). Since E212 a variant passes only with no urgent outcome lost on either population (the 483 frozen consultations and the complete histories, run with `evaluations.histories --variant`), and the report refuses runs whose cases, bundle, classifier, mapping, code or settings differ from their baseline's
uv run python -m evaluations.histories --label LABEL --classifier data/derived/m4_4/models/<run>.joblib [--variant NAME]   # E211: 200 synthetic people with a complete history (present, absent, unknown; an unlisted detail answered not sure) through the product's result path, measured by layer (reading, question selection, evidence sufficiency, ranking, what is shown); `--report PATH`; sends nothing; `--presentations` (E212): each of the 100 histories said four ways (one, two or three of its details, and one then one more when invited), the same answers in each, measured apart in the report; each run keeps its fingerprints and the report measures each with the bundle it ran on; since E213 reading is counted per message and per presence, and after an empty result one more detail is added and the result asked again (recovery)
uv run python -m evaluations.extraction_online   # E211, E213: reading alone on 42 messages (the natural complaints, misread first messages, second messages, negation, corrections, a reference, further warning signs): prints the plan (model, requests, no retry, estimate, worst case per request and in all with --prices, what is sent) and the stand-in's reading; `--online --prices FILE --max-usd N` only on the owner's instruction, extraction only: the prices must be the highest of the model and its fallbacks, prompt caching included; each request's worst case (two runs, every byte sent as a token plus a framing allowance, the output limit) reserved before it is sent; stops at the cap or when usage cannot be read; unsent requests reported apart
uv run python -m evaluations.message_order --order together|separately|reverse   # E213: the same two details said together, one after the other and in reverse order (302 cases: frozen everyday names and other words, the two-detail histories, two urgent examples), the second message sent whatever state the first left; `--report PATH` lists every urgency downgrade with what each message was read as; sends nothing (about 20 minutes an order)
uv run python -m feeltriva_api.plain_words                     # E2E1c1: how many symptoms have everyday words, sends nothing; `--online` (only on the owner's instruction) has Claude write the missing ones, kept only when the rules and the read-back pass, every request counted; then write the serving bundle again
uv run python -m feeltriva_api.contract                        # the review workspace's routes written down from the running service (packages/contracts/openapi.internal.json); run after adding or changing an internal route
uv run python -m feeltriva_api.retrieval index              # M5.2: embeds the passages of the current knowledge release not yet embedded by the configured model, and writes data/derived/retrieval_corpus/<release>.jsonl; `search "words" [--age N]` searches it. With EMBEDDING_PROVIDER=voyage both send text to Voyage AI and run only with --online (only on the owner's instruction); the requests sent are counted
uv run python -m evaluations smoke                             # M5.6: the six evaluation harnesses on invented cases with stand-ins (reads no data, sends nothing; in CI); `full` on the real data and releases with the mock models, each harness written as it ends to data/derived/evaluations/ (outside Git); `full --online --prices FILE` also the real models (only on the owner's instruction; stops sending after three refusals in a row)
uv run python -m evaluations.language                         # M5.5: the language and search parts measured; without --online only search with the mock (nothing sent); --online also the real models (Anthropic, Voyage; only on the owner's instruction; every request counted), --prices FILE for money. Writes data/derived/evaluations/ (outside Git)
uv run python -m feeltriva_api.duplicates                      # duplicates counted by kind; changes nothing (with --merge --reviewer --note: merges the condition names that are one condition by rule; with --items the names of symptoms and other items, with --items --headings the repeated column headings)
uv run python -m feeltriva_api.list_approval                   # an approval given for whole lists: counts the rows it can be entered on and those set aside, and changes nothing (with --approve --reviewer --note: enters it row by row; publishes nothing; --suggested-matches only when the approval names that list)
uv run python -m feeltriva_api.retention                       # audit records older than 30 days that still name a conversation, and conversation backups older than 30 days, counted; changes nothing (with --delete: takes the link away and deletes the files; the running API does the same by itself once a day; the conversations themselves are removed by Cassandra)
uv run python -m feeltriva_api.conversation_schema             # the conversation store's roles, keyspace and tables on Cassandra: sets up what is missing, a second run changes nothing (--check: says what it would do; --wait SECONDS: for a node that is starting)
bash infra/cassandra/restore-drill.sh                          # the restore drill of the conversation store: invented conversations written, copied, lost, brought back and compared, in a keyspace of its own (about a minute; `infra/cassandra/backup.sh` and `restore.sh` are the two scripts it uses, see docs/CASSANDRA_OPERATIONS.md)
uv run python -m feeltriva_api.conversation_references          # what the conversations name of the data (items, questions, conditions, releases), looked up in PostgreSQL: anything not there or taken out of use, with counts; changes nothing; the running API does the same once a day
uv run python -m feeltriva_api.identity_setup                  # the identity provider set up for Feeltriva: email and password only, the API's project and roles, the web app's client, the MCP server's project; a second run changes nothing (--check: says what it would do; --wait SECONDS: for a Zitadel that is starting; --retire-token: afterwards removes the set-up account's token at Zitadel and on disk, which the tests of the provider need, so not on a developer's machine unless asked). It speaks only to the Zitadel of this stack
uv run python -m feeltriva_training.baseline_reproduction      # M4.1: the supplied baseline run again, unchanged, into data/derived/m4_1_baseline/ and compared file by file with the supplied results (needs the six archives; about a minute; overwrites nothing that was supplied)
uv run python -m feeltriva_training.eligibility                 # M4.2: the data cards and which sources may train a model (--write docs/DATA_CARDS.md after a card changes)
uv run python -m feeltriva_training.archive11                   # M4.2: the anomalies of the archive-11 baseline and its labels, measured (needs archives 11, 12, 16; about 3 minutes; writes data/derived/m4_2/)
uv run python -m feeltriva_training.model_views                 # M4.3: the model views of the eligible sources and their split, as Parquet and a manifest in data/derived/m4_3/<hash>/ (reads PostgreSQL with MIGRATION_DATABASE_URL; about 25 minutes). `--sources "archive 11"`: archive 11 alone, in a manifest of its own (M4.8, E154; about 3 minutes); then train, evaluate and cards with that manifest and `--sources "archive 11"`
uv run python -m feeltriva_training.train --views data/derived/m4_3/<manifest>   # M4.4: the four first models per eligible source, fitted on train and measured on validation; every run recorded in data/derived/m4_4/ (--sources, --models, --missing unknown; archives 12, 15, 16 take hours and several GB: run one source and model per process on this machine)
uv run python -m feeltriva_training.ceiling --views data/derived/m4_3/<manifest>  # M4.4: the highest first-choice accuracy any model can reach per source with these features (no test partition read; with --merges also each label read as its condition after the reviewed merges, and the label pairs that share a profile, M4.7; reads PostgreSQL with MIGRATION_DATABASE_URL)
uv run python -m feeltriva_training.evaluate --views data/derived/m4_3/<manifest> # M4.5: each source's chosen model calibrated and tested ONCE (a ledger in data/derived/m4_5/ refuses a second read of a test partition)
uv run python -m feeltriva_training.cards --views data/derived/m4_3/<manifest>    # M4.6: model cards for every run, charts and the promotion decision (docs/model_cards/)
uv run python -m feeltriva_training.figures && (cd apps/web && pnpm figures:png ../../docs/images/m4)   # M4: the figures for the README and articles, SVG and PNG (docs/images/m4/)
uv run python -m feeltriva_mcp.remote                          # the product's MCP tools over HTTP on 127.0.0.1:8100/mcp (stateless; a token is accepted only when it was issued for this server; with Zitadel the three MCP_AUTH_ settings the set-up prints (M6.4a5); `dev:<name>` tokens with the development sign-in)
```

Run the PostgreSQL suite **without** `-m "not archives"` at least once per sub-step when the
archives are in `data/raw/`: the real-archive tests were skipped that way from M1.7 to M1.12 and a
failing one went unnoticed (BUG-015).

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **Feeltriva**. Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> If any GitNexus tool warns the index is stale, run `npx gitnexus analyze` in terminal first.

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `gitnexus_impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `gitnexus_detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `gitnexus_query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `gitnexus_context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `gitnexus_impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `gitnexus_rename` which understands the call graph.
- NEVER commit changes without running `gitnexus_detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/Feeltriva/context` | Codebase overview, check index freshness |
| `gitnexus://repo/Feeltriva/clusters` | All functional areas |
| `gitnexus://repo/Feeltriva/processes` | All execution flows |
| `gitnexus://repo/Feeltriva/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
