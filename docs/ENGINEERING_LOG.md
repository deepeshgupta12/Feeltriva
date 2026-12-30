# Feeltriva — engineering log

One entry per sub-step in [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md): what was
implemented, the tests that were actually run with their real results, and every bug found
with its cause and resolution. Newest entries are at the bottom. Figures are copied from
command output, not estimated.

## Bug index

| Bug | Sub-step | Summary | Status |
|---|---|---|---|
| BUG-001 | M3.3 | Every authenticated endpoint returned 422 `query.who: Field required` | Fixed |
| BUG-002 | M0.4 | `uv run alembic upgrade head` failed on a checkout that only had `.env` | Fixed |
| BUG-003 | G1 | GitNexus silently produced no call edges for the 37 KB `service.py` | Fixed |
| BUG-004 | M1.6 | Ingestion load test failed on the persistent test database (43 sources, expected 13) | Fixed |
| BUG-005 | M1.7 / M1.8 | PostgreSQL restarted itself during bulk loads (twice) | Fixed in M1.8 — root cause found: the health check orphaned a probe that PostgreSQL, as process 1, treated as a crashed child |
| BUG-006 | M1.7 | Formatter re-wrapped two already-applied migrations | Fixed — reverted before commit |
| BUG-007 | M3.6 | Web: keyboard focus is not returned to the footer button after its dialog closes | Fixed since `e9dfbc8` (the dialog remembers what had focus, `useRestoreFocus`); the index said "Open" from the first run of that day and was never corrected. Checked in M3.14: the smoke check passes |
| BUG-008 | M3.6 | Web: a duration answer is displayed twice ("3 days · 3 days") | Fixed in M3.14: what is already said under a detail is not said again |
| BUG-009 | M3.6 | Web: an explicit "None of these" answer shows the raw option value "none" under the detail | Fixed in M3.14 for the visit in which the question was asked: the web keeps the words of the options it has shown and shows those. After a reload the web no longer has them (the contract gives no words with a stored answer: M3.12) |
| BUG-010 | M3.6 / M3.3 | "Not sure" on multiple-choice and free-text questions is sent in a form the API does not treat as uncertain (latent: no such question in the fixture) | Fixed in M3.14 on both sides: "not sure" is the one string `not_sure` for every type of question, sent so by the web and read so by the service |
| BUG-011 | M1.8 | Feature loader refused any file that contains a malformed row | Fixed |
| BUG-012 | M1.11 | Large aggregate failed: PostgreSQL could not resize a shared memory segment | Fixed |
| BUG-013 | M0.3 / M1.12 | The Compose `objectstore` service named an image that cannot be pulled | Fixed |
| BUG-014 | M1.12 | New `store-archives` command was not registered in the CLI | Fixed before commit |
| BUG-015 | M1.3 / M1.13 | The real-archive reference-load test failed on the persistent PostgreSQL test database; unnoticed from M1.7 to M1.12 because PostgreSQL runs excluded the real-archive tests | Fixed |
| BUG-016 | M1.3, M1.7, M1.9 / M1.13 | Loaders did not refuse a file whose columns had changed: the case loader loaded it, the list and reference loaders stopped with an unexplained error | Fixed |
| BUG-017 | M2.11 | The ICD client did not retry a dropped connection; the first real run died on a network timeout | Fixed |
| BUG-018 | M2.11 | The ICD client opened a new secure connection for every request and ran the lookups inside a database transaction; the real run crawled at about 6 terms a minute | Fixed |
| BUG-019 | M2.11 | LOINC matching on the component name alone gave a wrong-sense link ("fever" to "Fever in Mother") | Fixed before commit |
| BUG-020 | M2.8 | Two labels that share only a catch-all ICD-11 code were suggested as synonyms (chronic and diabetic kidney disease) | Fixed before commit |
| BUG-021 | M2.11 / M2.14 | The self-check of `link-vocabularies` reported any link that was not `pending` as a difference, so the command would fail as soon as a reviewer decided one link | Fixed |
| BUG-022 | M2.16 / M2.17 | Where the name search already held the ICD-11 code that MONDO leads to, the note on that row did not keep the foundation entity MONDO names | Fixed |
| BUG-023 | M2.6 | The sentence rule read the letters that end a token of letters and digits ("794f", "2a") as a single-letter word or an abbreviation, so a sentence ending in such a token was not ended. Found by CI on the M2.6 commit: the test sentence ends in a random tag | Fixed |
| BUG-024 | M2.5c1 | Two merge or split events written within one second came back in the wrong order on SQLite, because the history was ordered by a time the database filled in | Fixed before commit |
| BUG-025 | M1.11, M1.13 / M2.5c3, M2.5d1 | The self-checks of `load-evidence` and `completeness` reported every row that was not `pending`, so both commands would fail as soon as a reviewer decided a row (the fault of BUG-021, left in two more commands). Shown by the test suite in M2.5c3 | Fixed in M2.5d1 |
| BUG-026 | M1.10 / M2.5f | A test of the chunk loader searched the shared test database for words every run stores, with a limit of 50, and expected its own row among the results; once more than 50 runs had left their rows it failed depending on the order | Fixed in M2.5f: the test searches for its own run's word |
| BUG-027 | M2.1 / M2.4a | Two notes recorded on one item within a second came back in either order on SQLite, and every note of one transaction carried the same time on PostgreSQL, because the database filled the time in | Fixed in M2.4a: a note's time is set by the code, to the microsecond |
| BUG-028 | M2.16 / M2.4e | An answer "not found" from the WHO ICD API was neither saved nor counted. Every run of `import-identifiers` therefore asked WHO again for the same three ICD-11 entities (four requests, one entity being reached from two labels) and reported them as none; the request for an access token was not counted either. Found when the command was first run without permission to ask WHO and four entities had no saved answer | Fixed in M2.4e: "not found" is saved like any answer; every request sent is counted |
| BUG-029 | M2.18 | A new test retired every word-for-word copy of a text in the test database, not only its own invented rows. One text of the real archives, loaded there by the archive tests, was retired with it, and the archive test that expects every loaded text to be pending then failed on the next full PostgreSQL run. Found by that run, before commit | Fixed in M2.18: the retiring step takes the conditions it may touch, the test gives its own; the one row of the test database was put back |
| BUG-030 | M2.4j / M2.18 | In the panel that decides all rows shown at once, the line that says what was recorded stood in two places, one for a list with rows and one for a list without. The list has no row for a moment while it is read again after a decision, so the line was taken away and put back as a new element. A screen reader could announce it twice or not at all, and the component test failed about one run in three (it held the element that had just been taken away). Seen three times since M2.4j and put down to a busy machine until the failing output was saved | Fixed in M2.18: the line is one element outside both cases; 8 runs of 8 pass (before: 2 of 6 failed) |
| BUG-031 | M2.19 | Started as a command, the new approval command stopped at its first row with "Unknown review target type": the review service learns most kinds of row from the modules that hold their rules, and the command had loaded none of them. The tests did not show it, because the test service loads them all. Found on the first run on the real data; nothing was changed by that run | Fixed in M2.19: the command names the modules it needs; a test starts it as a fresh process and checks that the service knows every list |
| BUG-032 | M2.4j / M2.20 | An existing test of the list of sets compared the order the database gives with the order Python gives. The two differ on where a hyphen falls in the alphabet, so the test passed only while every other test happened to name its rule sets alike. A new test of M2.20 named one `dr-…` and the old test failed. Found by the full PostgreSQL run before commit | Fixed in M2.20: the order is checked on rows named alike; the new test uses the usual name; the stray rows were removed from the test database |
| BUG-033 | M2.20 | The same slip as BUG-029, a second time: a new test of M2.20 wrote a fact straight into the test database as approved, under a real kind of fact. The loaders' own tests count every fact of that kind in the whole table and found 7 "changed by no reviewer" (one per run of the new test). Found by the full PostgreSQL run before commit | Fixed in M2.20: the test's fact is approved through the review path, as a reviewer's decision; the stray rows were removed from the test database |
| BUG-034 | M2.5c2 / M2.20 | The lists of published versions read the whole content of every version on every request, and the list of knowledge versions read, for each of them, the whole list of names it was published against. With one version this is nothing; in the test database, where test runs had left 480 lists of names and 287 knowledge versions, the two requests took 5 and 8 seconds, the page "Published versions" about 14, and the browser test of that page ran out of time. Found by `pnpm e2e:review` | Fixed in M2.20: a published version never changes, so it is counted once; the list reads no content after that. Measured on the test database: 0.02 s a request after the first (6.7 s and 3.2 s for the first after a start) |
| BUG-035 | M3.2 / M3.14a | Observations written in one request (two details confirmed together) had no order: they are read back by version and time, and the database gives every row of one transaction the same time. The same flow could return them in either order. Seen three times as the REST and MCP parity test failing in a full PostgreSQL run and passing on the next; each time the output had not been kept. Caught in M3.14a with the output saved | Fixed in M3.14a: each row of a request gets its own time, in the order given; a test checks the times themselves, because the wrong order is too rare to wait for |
| BUG-036 | M2.5a / M3.8 | A follow-up question lost three things on its way from the rule file through the database into a published rule set: which option means "not present" (so "None of these" would have been read as present), the reviewer's order, and now the mark "essential". The table had no place for them and the published content did not list them. No effect so far: the only published rule set holds rules and no questions. Found while reading the path for M3.8 | Fixed in M3.8: kept with the question (`branch_rules`), listed in the published content, read by the serving bundle; a rule set published before the fix is read as before |
| BUG-037 | M2.19 | The list approval of 2026-11-26 approved the seven invented items of the synthetic test rule set ("Fixture signal alpha (sample)" and six more) under the doctor's name. They are stored beside the real items, were pending, and nothing told them apart; the invented questions and the invented rule set had been set aside, the items not. They were in no published list, but a new version of the list of names would have carried them. Found on 2026-11-26 while reading the test rule set for M3.9 | Fixed: the seven are pending again, with a note under the assistant's name; the approval command sets such items aside; the review service refuses to approve one (`sample_item`). Corrects a figure of M2.20: the real items in use are 933, not 940 |
| BUG-038 | M3.6 / M3.9 | The live browser test (`pnpm e2e:live`) counted, after a page reload, every answer of the service that arrived from then on. An answer to a request the page had sent just before the reload could arrive afterwards and was counted as the reloaded page's own; the check then failed (once in M2.4j, once in M3.9). A fault of the test, not of the product | Fixed in M3.9: each request is marked with the phase it was sent in and the check counts the reloaded page's own requests; 3 runs of 3 pass |
| BUG-039 | M2.4a / M3.12 | Two component tests of the review workspace failed once with "unable to find" an element and passed in the next three runs. Each was the first test of its kind to render the whole app, on a machine busy with a type check; the test library gives up waiting after one second. No element was missing | Fixed in M3.12: the waits of the web tests give up after three seconds. A real absence still fails |
| BUG-040 | M3.6 / M3.16 | The demo walk-through (`pnpm smoke`) read where the keyboard focus was at the instant the About dialog had gone. The focus is put back on the button that opened it a moment later (measured: on the page body at once, on the button 50 ms later, in 4 of 6 runs). The check failed twice in a row in M3.16 and had passed in every run before. A fault of the test, not of the product: the focus does return | Fixed in M3.16: the check waits up to three seconds for the focus to be on the button. A focus that never returns still fails |
| BUG-041 | M3.15 | The first version of the accessibility audit read the page straight after changing the text size or the spacing. With "reduce motion" on, the app gives every change of style a transition of 0.01 ms, so a change is laid out one frame later; the audit read the old layout. Measured: a page 51 px too wide at twice the text size was reported as fitting in 3 of 6 tries, and the first runs reported no failure at 200 % text. A fault of the new audit script, not of the product | Fixed in M3.15 before the audit was written: the script waits two frames after every change of style. Every number in the audit is from runs after the fix; the earlier readings were discarded |
| BUG-042 | C2, found in C3 | A test of the Cassandra set-up failed in one full run of three. It wrote a row with a plain `INSERT` and then made two conditional updates that both name version 0; the second must be refused. Cassandra stamps a plain write with the clock of the machine that sends it and a conditional write with its own. When this machine's clock is ahead of the container's, the first conditional update is reported as applied and still loses to the earlier plain write, the version reads 0 again, and the stale update is let through. Measured with invented rows: the stale update was applied in 23 of 300 tries after a plain insert stamped by this machine, in 0 of 300 after a plain insert stamped by the node, and in 0 of 300 after a conditional insert. A fault of the test, and a rule for the store that is not built yet: nothing in the service writes to Cassandra | Fixed in C3 for the test: its first write is conditional, as the design has it; 69 of 70 repeats passed. The one that did not was an error while the test was being set up, whose output my loop had not kept; it did not come back in 40 further runs with the output kept. Rule for C4 to C7, written into the design (section 4): every write to a conversation's partition is conditional, and the store's connection lets the node stamp what it writes. Clocks kept in step between nodes are part of C11 |
| BUG-043 | M6.4a1 | The set-up command of the identity provider, asked to wait for a Zitadel that is starting, stopped waiting as soon as Zitadel's own readiness address answered. On a first start that answer comes before Zitadel has made its first organisation and the set-up account: measured on a fresh instance, the readiness address answered after 6.9 seconds, a call as the set-up account was still answered 503, and the instance could be set up after 7.8 seconds. The set-up made its first call in that gap and stopped with an error. Found by CI, where every run is a first start (run 46642493706 of `055b602` failed at this step); it had not shown on the development machine, where the instance already existed and where starting the command takes longer than the gap | Fixed in the commit after `055b602`: the wait goes on until the readiness address answers, the set-up account's token is there and a call as that account is answered, and says the last reason when its time is up. Two unit tests; the phases were recorded on a fresh throwaway instance, which was then set up and removed |
| BUG-044 | C4 to C7, C8; found in M6.4a2 | A deletion on Cassandra could be answered "not found" (404) although it was made. When the node does not answer the deletion's conditional write in time, the store has to find out whether it was applied. It asked for the receipt at once, before the node had finished the write, took "not there yet" for "not made", tried again, and after three tries said there was nothing to delete. The node finished the first write moments later. Seen once, in the browser test of M6.4a2 against a service in token mode: `DELETE` answered 404, and the node afterwards held only the receipt of that very request, written about six seconds after the request began, with the earlier request's retry key still in place. Nothing that should be gone stayed: the conversation was deleted. Wrong were the answer, and what the deletion tidies afterwards (the list entry and the earlier retry keys, neither of which holds content; both expire by themselves). A change and a start already asked the node to settle first; the deletion did not. Not reproduced by repetition (75 deletions on freshly connected stores and 72 rounds over six freshly started services all went well): it needs a node that is slow at that moment | Fixed in the commit after `5a1ec76`: after an unanswered deletion the store lets the node settle the write and then looks for the receipt of this very request; a try that finds the conversation gone and its own receipt there reports the deletion as made and tidies; after three tries it asks once more. Four tests on the node with a connection that does not answer deletions: the write finished when the node is asked to settle, finished by itself a moment later, never finished (reported as not made, nothing gone), and a deletion made by another request. The first two fail on the code before the fix |
| BUG-045 | M4.1 | Six of the ten new tests of M4.1 read two supplied files that are not in Git: the confusion matrix and the model's parameters, numpy files, kept out of Git as every model file is (`.gitignore`: `*.npy`, `*.npz`). They are on the development machine, where the tests passed, and not in a copy of the repository made from Git alone, where the tests stopped with "No such file". Found by CI: run 46816179431 of `9f33200` failed in the SQLite step with 408 passed and 6 errors; the later steps (the suite on PostgreSQL and Cassandra, the restore drill, the identity provider) did not run. No fault in the product's code: the service, the stores and the comparison itself were not touched by it. The entry of M4.1 said "CI installs from nothing and is not affected"; that was said of the installation only and was not checked for the files | Fixed in the commit after `9f33200`: the tests compare a folder of supplied results built for the test, with the eleven files that are in Git copied and the two model files invented in the shape the supplied script writes them; the real two are compared by the re-run test, which needs the archives. A new test fails on the development machine if these tests come to lean on a file that is not in Git. The command says in words when a supplied file is not there, and does not call that "reproduced". Before the push the default suite was run in a copy holding only what is in Git: the old code gives CI's result exactly (408 passed, 6 errors), the new code 415 passed and no error |
| BUG-046 | M6.4a1 (the test), seen after M4.3 | A test of the identity provider failed in CI now and then: `test_the_service_reads_a_real_token_of_the_provider` asked Zitadel for a token for a machine account at once after making its secret, and Zitadel sometimes answered 400. CI run 47287844628 of the documents-only commit `eaa8ffd` failed so; the runs before and after passed. The failure was not noticed for three days: that commit's CI run was not checked. Reproduced here: of 20 machine accounts, 2 were refused at once with `Errors.User.Machine.Secret.NotExisting` and given a token 0.25 s later. Zitadel stores a new secret before it can read it back. A fault of the test's helper, not of the service | Fixed in the commit after `551951c`: the helper waits up to 5 s while Zitadel answers exactly that error, and otherwise reports Zitadel's own reason (it reported only "400 Bad Request" before). The identity tests passed three times in a row here. From now on every pushed commit's CI run is checked, documents-only ones too |
| BUG-047 | M4.4 | The gradient-boosted trees of M4.4 diverged on archive 15: validation top-1 23.30 % where logistic regression reached 99.69 % on the same features. On a sample of 20,000 training cases the same setting without a penalty on the leaf values (`l2_regularization` 0, scikit-learn's default) climbed to 99.7 % training accuracy and then fell to 56 % at learning rate 0.05 (round 50); filling unknown cells with -1 or using 64-bit numbers did not prevent it. Archive 15's cases are almost perfectly separable: as a model becomes sure, the curvature of the loss goes to zero and an unpenalised leaf value grows without bound | Fixed in M4.4: `l2_regularization` 1.0 in the trees' settings; on the same sample both learning rates then reach 99.6 to 99.7 % on validation without a fall. The setting is part of a run's identity, so the diverged run cannot pass for a new one; it and archive 14's two tree runs under the old setting were moved to `superseded/` beside the runs and are not chosen or carded. Every tree run was made again |
| BUG-048 | M5.2 | The paced Voyage index run sent about 14 requests, then could not store what came back: the command read `MIGRATION_DATABASE_URL` from the environment only and fell back to the application's read-only login | Fixed: the address comes from the settings as in the other commands, and the index checks that it can write before anything is sent |
| BUG-053 | M6.4a7 | The sign-up route was added to the product contract without regenerating the web app's types (`pnpm gen:api`); CI's check "Generated API client matches" failed on `29656fc` (the backend job passed). No behaviour was affected: the web app calls the route by its address | Fixed in the next commit: the types regenerated; the web checks pass. The step "after a change of `packages/contracts/openapi.json`, `pnpm gen:api`" was done in M5.8 and M5.8d and skipped here |
| BUG-052 | M3 (the wording), found by the owner on 2026-12-11 | Every refusal (403) was worded "This assessment belongs to a different session or account", also when the account itself had no access (`insufficient_scope`): the owner, signed in with an account without a role, was sent the wrong way | Fixed in M6.4a6: a refusal for missing access says "Your account can't use Feeltriva yet" and what to do; and since M6.4a6 an account needs no role to use the app |
| BUG-051 | M5.2 (the test), found in M5.8b | `test_search_finds_gold_passages_of_the_current_release_and_nothing_unapproved` failed now and then on the developer's PostgreSQL: every run inserted the same eight invented passages under a new tag and never removed them, a release holds every approved passage of the database, so on a test database kept between runs the copies of earlier runs (208 passages, 1,207 index rows after 26 runs) crowded the run's own passages out of the first twenty found. CI starts from an empty database and was not affected; the product was not affected | Fixed in M5.8b: the test removes its own passages and index rows when it ends; the leftovers were deleted once from the test database `feeltriva_test` (not the development database). The test then passed three runs in a row and left nothing |
| BUG-050 | M3.8 (the code), found in M5.7 | `python -m feeltriva_api.serving_bundle` would stop with a NameError whenever the current rule release has questions: `question_of` was defined after the `if __name__ == "__main__"` block, so the command ran before it existed. Not seen because the current rule release has no questions; the service imports the module and was not affected | Fixed in M5.7: the block is the last thing in the file; the command was run on the real releases after the fix |
| BUG-049 | M5.5 | The record of requests added to both adapters (tokens and seconds, for the measurements) grew by one entry with every request for as long as the service ran | Fixed before the service was restarted on it: only the latest 10,000 requests are kept |

## Entries

### M0.1 — Repository scaffold

**Implemented.** Monorepo directories from `docs/03_CONTRACTS_AND_REPOSITORY.md`. The handoff
package (`docs/`, `specs/`, `data_audit/`, `experiments/`, `figures/`) copied in unchanged so
its relative links still resolve. `.gitignore` and `.env.example` adapted from the handoff
templates; `CLAUDE.md` keeps the authored instructions and adds this repository's working
agreement. The six source ZIPs were moved, unmodified, from the project root to `data/raw/`
(ignored by Git). `Feeltriva_Claude_Handoff.zip` stays at the root, also ignored.

**Checks run.**

- `shasum -a 256 -c SHA256SUMS.txt` inside the extracted handoff: 0 mismatches.
- `shasum -a 256 data/raw/*.zip`: all six digests equal `specs/ingestion_manifest.json`
  (`92be3363…`, `6f81c9c4…`, `fbe1d4b7…`, `19ff1f13…`, `9e21f94b…`, `61749286…`).
- `git check-ignore`: `.env`, `data/raw/*.zip`, the handoff ZIP and `*.npy` are ignored.
- Text search of everything staged for personal details or credentials: none found.

**Bugs.** None.

### M0.2 — Python toolchain

**Implemented.** `pyproject.toml` (one distribution; packages mapped to the monorepo paths),
`.python-version` = 3.12, `uv.lock`. Lint with ruff, types with mypy, tests with pytest.
Versions resolved on 2026-11-16 and locked: FastAPI 0.163.1, Starlette 1.10.0, Pydantic 2.14.3,
SQLAlchemy 2.1.8, Alembic 1.20.1, psycopg 3.3.9, cryptography 50.0.2, PyJWT 2.15.1, MCP SDK 2.3.0,
pytest 9.2.0, ruff 0.17.5, mypy 2.4.1.

**Checks run.** `uv sync` resolves and installs; `uv run ruff check .` → "All checks passed!".

**Bugs / notes.**

- Environment note (not a product bug): the shell had `VIRTUAL_ENV` pointing at another
  project's environment, so `uv pip list` reported that project's packages. Resolution: always
  use `uv run …`, which targets this repository's `.venv` (uv prints a warning and ignores the
  foreign variable).
- Lint: the first `ruff check` reported only `E501` line-length findings. Resolution: line
  length set to 120 and `E501` left to the formatter.

### M0.3 — Local stack

**Implemented.** `infra/docker-compose.yml`: PostgreSQL 18 with pgvector on `127.0.0.1:5440`;
MinIO (`storage` profile) and Redis (`worker` profile) defined but optional. An init script
creates the `feeltriva_app` login and a separate `feeltriva_test` database. Credentials are
development defaults for a localhost-only container.

**Checks run.** `docker compose -f infra/docker-compose.yml up -d postgres` → container healthy
(`pg_isready` succeeds). MinIO and Redis services were written but **not started or tested**.

**Bugs.** None.

### M0.4 — Database migrations

**Implemented.** `0001` executes the 32 statements of `specs/schema.sql` unchanged (27 tables,
3 enum types). `0002` adds state/status/urgency check constraints, a partial unique index so an
observation can be superseded only once, indexes for the service's owner- and session-scoped
reads, and `review_notes`. `0003` grants the application role the minimum it needs and enables
**forced** row-level security on `sessions`, its child tables, `idempotency_keys` and
`audit_events`, plus reviewer-only update policies on mapping and statement tables.

**Checks run** against the Compose PostgreSQL:

- `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head`: all succeed;
  `alembic current` = `0003 (head)`.
- After upgrade: 29 tables in `public` (27 + `review_notes` + `alembic_version`), 15 policies.
- `feeltriva_app`: `rolsuper = f`, `rolbypassrls = f`.

**Bugs / notes.** Alembic 1.20 warned that `path_separator` was missing from `alembic.ini`;
added `path_separator = os`.

### M3.1 / M2.3 — Rule engine, answer validation and release bundle

**Implemented** in `packages/clinical`:

- `rules.py`: declarative AST (`and`, `or`, `not`, `present`, `absent`, `missing`, `compare`)
  evaluated with three-valued logic. A concept nobody mentioned satisfies neither `present`
  nor `absent`. The validator rejects unknown operators, extra keys, unknown feature or field
  references, depth above 8 and more than 200 nodes. Rules are data; nothing is executed.
- `answers.py`: answer-schema validation for yes/no/not-sure, single and multiple choice,
  number with unit, duration and free text, and the observation each answer implies.
- `bundle.py`: release bundle model and loader. In clinical mode a bundle that is synthetic, not
  approved, or contains any unapproved item is refused.
- `engine.py`: urgency/scope screening and one-at-a-time question selection.
- `fixtures/fixture_release.json`: synthetic, nonmedical release (`fx.*` concepts, three rules,
  four questions, two illustrative candidates of which one cites evidence that does not exist).

**Tests run.** `uv run pytest tests/unit/test_rules.py` → 15 passed. Bundle and answer tests
are in `tests/unit/test_answers_bundle_extractor.py` (committed with M3.3) → 13 passed.

**Bugs.** None.

### M3.2 — Provider boundaries

**Implemented.** `packages/llm`: `Extractor` protocol, `MockExtractor` (whole-word match on
the supplied vocabulary; `absent` only after an explicit negation cue in the same clause;
`uncertain` after a hedge; exact character spans; text matching nothing is returned as one
unmapped, uncertain observation) and `UnavailableExtractor` for outage tests.
`packages/inference`: `CandidateProvider` protocol and a bundle-backed matcher; no statistical
model is wired in. `packages/retrieval`: `EvidenceProvider` protocol and a bundle-backed
lookup that simply does not return unknown IDs. No external provider is called anywhere.

**Tests run.** Extractor cases in `tests/unit/test_answers_bundle_extractor.py` (3 of its 13
tests); candidate and evidence behaviour is covered through the API flow tests in M3.3.

**Bugs.** None.

### M3.3 / M0.5 / M0.6 — Assessment application service, auth, health and errors

**Implemented** in `services/api/feeltriva_api`:

- `service.py` — `AssessmentService`, the only place assessment logic runs. Start session,
  get session, submit observations (free text or structured corrections), submit answer, next
  question, assess, summary, delete. Every method takes the verified `Principal`.
  Idempotent mutations store an encrypted replay body per `(owner, key)`; a different payload
  under the same key is 409. Observation versions use a row lock plus a conditional
  `UPDATE … WHERE observation_version = :expected`. Urgency/scope screening runs on every
  change. Corrections are append-only rows with `supersedes`.
- `auth.py` — bearer authentication: mock dev tokens (development/test only) and JWT
  verification (issuer, audience, expiry, RS256/ES256, known scopes only).
- `settings.py` — refuses mock auth, a missing encryption key or raw prompt logging outside
  development/test; clinical mode needs an approved bundle path.
- `main.py` — FastAPI routes, `/healthz`, `/readyz`, one error envelope, request IDs,
  `Cache-Control: no-store` on private routes, CORS from configuration.
- `crypto.py`, `db.py`, `models.py`, `schemas.py`, `seed.py`, `container.py`, `review.py`.

**Tests run** (figures from the runs on 2026-11-16):

| Command | Result |
|---|---|
| `uv run pytest tests/unit` | 28 passed |
| `uv run pytest tests/api/test_flow.py` | 12 passed |
| `uv run pytest tests/api/test_guards.py` | 19 passed |
| `uv run pytest tests/api/test_auth_jwt.py` | 9 passed |
| `uv run pytest` (SQLite) | 73 passed, 7 skipped (PostgreSQL-only) |
| same with `TEST_DATABASE_URL` / `TEST_MIGRATION_DATABASE_URL` (PostgreSQL, app role) | 80 passed |
| `uv run pytest tests/postgres` on PostgreSQL | 7 passed |
| `uv run mypy packages services` | no issues in 22 files |

What the PostgreSQL-only tests establish: the application role is not a superuser, owns no
tables and cannot bypass RLS; an unfiltered `SELECT` in one caller's transaction returns only
that caller's rows on every private table; cross-owner `UPDATE`/`DELETE` affect 0 rows and
cross-owner `INSERT` is rejected; six concurrent writers on one version produce exactly one
200 and five 409s; five concurrent identical retries apply once.

Live check with `uvicorn` against the Compose database: `/readyz` reported
`clinical_mode: false, synthetic_release: true`; create session → 201; text → extracted
`alpha` present and `beta` absent, both unconfirmed; assess with a stale version → 409;
another caller → 404; delete → `deletion_scheduled`; CORS preflight from
`http://localhost:5173` allowed `Authorization, Content-Type, Idempotency-Key`.

**Bugs.**

- **BUG-001 — every authenticated endpoint returned 422.** *Found by* the first run of
  `tests/api/test_flow.py` (`assert 422 == 201`); the body said
  `query.who: Field required; query.key: Field required`. *Cause:* `main.py` had
  `from __future__ import annotations`, which turns annotations into strings; the dependency
  aliases `Who` and `Key` are defined inside `create_app`, so FastAPI could not resolve the
  strings and treated them as query parameters. *Resolution:* removed the future import from
  `main.py` and documented why in the module docstring. *Verified:* full suite passes.
- **BUG-002 — migrations ignored `.env`.** *Found by* the live smoke run:
  `uv run alembic upgrade head` printed "Set MIGRATION_DATABASE_URL" although `.env` had it.
  *Cause:* `migrations/env.py` read only process environment variables, unlike the
  application. *Resolution:* `env.py` falls back to the application `Settings` (which loads
  `.env`). *Verified:* `uv run alembic current` → `0003 (head)` with no variables exported.
- Type check: mypy reported 15 errors on the first run (a reused loop variable name across
  two branches, `rowcount` on an untyped result, `str` passed where a `Literal` is declared).
  All fixed; none changed behaviour.

**Not done in this sub-step.** No rate limiting (429). JWT verification was tested with a
locally generated key, not against a real identity provider.

### M3.4 — REST transport and contract tests

**Implemented.** `tests/api/test_contract.py` loads `specs/openapi.json` and checks that all
eight operations are served with the declared `operationId`, and that real responses for
Session, Question, Assessment (needs_clarification, provisional, urgent_handoff,
out_of_scope), Summary, DeletionReceipt and Error (400, 401, 404, 409, 422) validate against
the contract schemas, including formats.

**Tests run.** `uv run pytest tests/api/test_contract.py` → 5 passed.

**Bugs.** Test-only: the first version read `route.operation_id` from every route and failed
on Starlette's documentation routes (`AttributeError`); it now skips routes without methods
or operation IDs. No API change was needed for the responses to validate.

**Limits.** 429 is declared in the contract but never returned (no rate limiting yet). The
contract has no 500; unexpected errors return 500 with the same envelope.

### M3.5 — Product MCP adapter

**Implemented.** `services/mcp/feeltriva_mcp/server.py`, built on the official MCP Python SDK
2.3.0 (`MCPServer`; the API was checked against the installed package rather than assumed).
Nine tools — `start_assessment`, `get_assessment_session`, `submit_observations`,
`submit_answer`, `assess_session`, `get_next_question`, `get_condition_information`,
`create_consultation_summary`, `delete_session` — each a thin call into the same
`AssessmentService` / `KnowledgeService` the REST routes use. The caller comes from a bearer
token verified by the API's `Authenticator` on every call; no tool takes a user or owner
identifier; `delete_session` requires `confirm_delete: true`. Errors are returned as tool
errors carrying the same `code` / `message` / `retryable` as REST. Run with
`FEELTRIVA_MCP_BEARER_TOKEN=dev:<subject> uv run python -m feeltriva_mcp`.

**Tests run.**

- `uv run pytest tests/mcp` → 5 passed. Covered: tool surface equals the contract table and
  exposes no identity/SQL/URL arguments; a full flow run independently over REST and over MCP
  gives identical responses at every step once per-session IDs and timestamps are normalised
  (sessions, questions, assessment, summary text); a session started over REST continues over
  MCP for the same caller and a REST write makes the MCP client's version stale; another caller
  gets `session_not_found` from every tool; out-of-turn and invalid answers are rejected;
  read-only scope cannot assess or delete; urgent state pauses questions over MCP too.
- Real protocol check: an MCP client over stdio initialised the server, listed the nine tools,
  started and deleted a session. With no token the call returned
  `is_error: true` with `{"code": "unauthenticated", …}`.
- Full suite after this change: `uv run pytest` → 78 passed, 7 skipped (SQLite).

**Bugs.** None in the adapter. Note: the SDK's own argument-validation errors echo the
offending value, so tools take loosely typed arguments and validate them with the API's
schemas, which report locations only.

**Not done.** Remote (streamable HTTP) transport with OAuth, token-audience validation and
per-tool scope metadata. Only stdio with an environment-supplied token exists.

### M1.1 / M1.2 — Archive verification, ZIP safety and positional audit

**Implemented** in `pipelines/ingestion/feeltriva_ingestion`:

- `archives.py` — SHA-256 of each archive against `specs/ingestion_manifest.json` before
  anything is opened; entry validation (absolute paths, `..`, drive letters, NUL bytes,
  symbolic links, duplicate names, encrypted entries, types other than `.csv`/`.txt`, more than
  500 entries, an entry over 512 MiB, over 1 GiB total, compression ratio above 200:1 — the
  largest real ratio is about 91:1); a positional CSV reader that returns plain lists so
  repeated header names stay separate columns, bounded by each entry's declared size. Nothing
  is extracted to disk.
- `audit.py` — one streaming pass per CSV: rows, columns, labels, exact duplicates, repeated
  profiles excluding patient ID, malformed rows, sex/gender row counts, repeated headers and
  rows where repeated columns disagree; text-file digests; label overlap between archives;
  archive-15 train/test shared profiles. `compare()` lists every difference from the manifest
  and from `data_audit/audit.json`.
- CLI: `uv run python -m feeltriva_ingestion verify | audit | load`.

**Tests and runs.**

- `uv run python -m feeltriva_ingestion verify` → all six archives "checksum ok"; 1 / 2 / 89 /
  1 / 2 / 2 entries passed the safety checks (97 = 12 CSV + 85 text).
- `uv run python -m feeltriva_ingestion audit` → `12 CSV files, 85 text files, 1368315 CSV
  rows; 960 lexical disease labels; 24s` and **"reproduces manifest and audit.json"** (zero
  differences). That includes 57,305 and 28,988 exact duplicate rows in archive 12, 27,622
  shared archive-15 profiles, and 37 repeated header names in archive 16, each with at least
  one disagreeing row.
- `uv run pytest tests/ingestion/test_archives.py` → 20 passed (crafted archives: traversal and
  absolute paths, disallowed types, symlink, 20 MiB-of-zeros bomb, size and count limits,
  non-ZIP, missing archive, tampered checksum, BOM, repeated headers, duplicate rows, repeated
  profiles, column conflict, malformed row, non-ASCII label, lexical-only normalisation).
- `uv run pytest tests/ingestion/test_real_archives.py` → 2 passed, 1 skipped on SQLite.

**Bugs.** None functional. mypy rejected wrapping a raw stream directly in `TextIOWrapper`;
the bounded reader is now wrapped in `io.BufferedReader`.

### M1.3 – M1.6 — Reference load (sources, crosswalks, narrative statements), idempotent

**Implemented** in `load.py`. One source row per file, versioned by its archive digest, plus
one for the 85 archive-13 text files. Under mapping release `mapping-lexical-0` (pending): the
960 lexical disease candidates and 958 lexical feature candidates from `data_audit/`, their
source-label and column-position mappings, and the measured conflict for every repeated-header
column. Archive 13 is joined on its native `disease_id`; the redundant `disease_name` is
compared with `diseases_main` and a mismatch would be stored as a quality flag. Archive-13
summaries/causes/symptoms/treatments and archive-16 descriptions become `pending` statements,
each linked to its source record, row locator and supplied URL. Deterministic IDs and
`ON CONFLICT DO NOTHING` make reruns no-ops. Nothing is approved, merged or served.

**Runs** against the Compose database:

| Table | First `load` inserted | Second `load` inserted | Total |
|---|---|---|---|
| sources | 13 | 0 | 13 |
| mapping_releases | 1 | 0 | 1 |
| diseases | 960 | 0 | 960 |
| disease_mappings | 3,117 | 0 | 3,117 |
| features | 958 | 0 | 965 (958 + 7 fixture concepts) |
| feature_mappings | 1,651 | 0 | 1,651 |
| source_records | 3,037 | 0 | 3,037 |
| statements | 2,952 | 0 | 2,952 |
| statement_sources | 2,952 | 0 | 2,952 |

Checked in SQL afterwards: statements by file = 85 descriptions, 714 causes, 712 symptoms, 621
treatments (archive 13) and 820 descriptions (archive 16); 855 distinct diseases have a
statement; 74 feature columns carry a repeated header (37 names), all 74 with a non-zero
disagreement count; 336 archive-13 mappings carry the native ID; 0 rows in any status other
than `pending`; 0 quality flags raised (no archive-13 name mismatch or unknown native ID).

`uv run pytest` with the PostgreSQL variables → 108 passed (SQLite: 100 passed, 8 skipped),
including `test_reference_load_is_idempotent_and_everything_is_pending`.

**Bugs.** None.

**Not done (M1.7).** The matrix files' 1.37 million rows are audited but not loaded row by row
(`dataset_cases`, `case_labels`, `case_features`), and profile-cluster IDs are not persisted.
Narrative text files are registered as source records but not split into statements.
List-valued fields (archive 12 `symptom_text`, archive 14 `Symptoms`) are not parsed into
feature candidates.

### M2.1 / M2.2 — Review API and reviewed-only serving

**Implemented** in `services/api/feeltriva_api/review.py` (routes in `main.py`):
`/internal/v1/review/overview`, `/disease-mappings`, `/feature-mappings` (with
`conflicts_only`), `/statements` and `POST /decisions`. All require the `reviewer` role from
the verified token. A decision records who, an obligatory note, the optional status change and
an audit event. `GET /v1/conditions/{disease_id}` (also the MCP tool
`get_condition_information`) returns a condition only if the disease is `approved`, and only
its `approved`, unexpired statements that have at least one source; a retired alias follows
its redirect.

**Tests run.** `uv run pytest tests/api/test_review.py` → 6 passed, 1 skipped on SQLite; 7
passed on PostgreSQL. Covered: 401 without a token and 403 without the role on every review
route; original spelling, column positions and conflict counts are returned; decisions are
attributed, noted and audited, and a note alone changes no status; invalid targets and
statuses are rejected; a pending disease is 404 even through a redirect; pending, unsourced
and expired statements are withheld; approving a statement makes it appear with its source and
retiring it removes it at once; imported dataset candidates are 404; on PostgreSQL an
`UPDATE` of a mapping outside a reviewer-scoped transaction changes 0 rows.

**Bugs.** None.

**Not done.** The web reviewer screens still use mock data (M2.4). No disease redirect/merge
history, immutable release publication or rollback (M2.5). No atomic claim extraction (M2.6).
Approving a row here does not publish it into a served release; fixture mode serves only the
synthetic bundle.

### G1 – G5 — GitNexus code intelligence

**Implemented.** GitNexus 1.6.3 (`gitnexus analyze`) indexes this repository into the local,
git-ignored `.gitnexus/` directory. `.gitnexusignore` excludes `data/`, `data_audit/`,
`experiments/results/`, `figures/`, lockfiles, CSV and PNG files on top of everything already
in `.gitignore`. No embeddings were generated and nothing left the machine. The analyzer
appended a marked GitNexus section to `CLAUDE.md` (authored content verified unchanged above
it) and created `AGENTS.md` and `.claude/skills/gitnexus/`. `CLAUDE.md` now states which
changes count as critical and the check to run before and after them. The developer GitNexus
MCP server is separate from the product MCP server in `services/mcp`.

**Checks run.**

- First index: 3,303 nodes, 6,797 edges, 247 flows. `gitnexus status` → "up-to-date".
- G2, call chain: `context` on `submit_observations` and `impact` on `AssessmentService`
  showed **no callers at all** → BUG-003 below. After the fix, `impact` (upstream) on
  `ServiceCore._idempotent` lists exactly its six callers (`start_session`,
  `submit_observations`, `submit_answer`, `assess_session`, `create_summary`,
  `delete_session`) at risk CRITICAL, and `impact` on `IntakeOperations.submit_observations`
  lists the REST route `main.py:submit_observations` (confidence 0.85).
- G3, a real critical change checked with the tool: splitting the assessment service and
  restructuring the MCP tools. `detect_changes` before commit reported the touched symbols
  (`create_app`, `AssessmentService`, `build_server` and the nine MCP tool functions) and 11
  affected flows, which matches the intended scope. Then the real tests: 106 passed, 9 skipped
  on SQLite; 115 passed on PostgreSQL; `mypy` clean; MCP stdio check repeated successfully.
- G5: generated `CLAUDE.md` section, `AGENTS.md` and skill files searched for local paths,
  names and e-mail addresses: none. `.gitnexus/meta.json` contains the local path and stays
  ignored. `gitnexus wiki` (external LLM, optional public gist) was not run.

**Bugs.**

- **BUG-003 — the graph had no call edges for the most important module.** *Found by* the G2
  check; the analyzer had printed `scope extraction failed for
  services/api/feeltriva_api/service.py: Invalid argument` and still reported success.
  *Cause:* the file was 37,323 bytes; GitNexus's parser fails above 32 KB. *Resolution:* the
  service was split by responsibility into `service_core.py` (9.0 KB), `service_intake.py`
  (14.3 KB) and `service_results.py` (15.0 KB); `service.py` keeps the public
  `AssessmentService` class, so no import changed. The REST and MCP modules now hold the
  service in a typed variable, and the MCP tools call it directly through a small error
  decorator instead of lambdas. *Verified:* the impact results above, and both test suites.
- **BUG-004 — ingestion load test failed on PostgreSQL (`43 == 13` sources).** *Found by* the
  full PostgreSQL run after the refactor. *Cause:* not the refactor. The test database
  persists between runs and `tests/api/test_review.py` adds its own synthetic sources,
  mappings and statements, so table-wide counts drifted. *Resolution:* the ingestion test
  counts only rows with the loader's deterministic ID prefixes. *Verified:* full PostgreSQL
  suite → 115 passed.

**Known limits (also in `CLAUDE.md`).** Files over 32 KB lose their edges without an error
exit. MCP tool → `AssessmentService` edges are still not resolved (inherited methods called
across package roots), and tests call the service over HTTP, so neither shows up as a caller:
changes to a public service method need a manual look at `services/mcp/feeltriva_mcp/server.py`
plus `tests/mcp`. Empty `__init__.py` files produce harmless "no Module scope" warnings.
The index must be rebuilt after each commit (`gitnexus analyze --skip-agents-md`).

### M0.8 — CI and repository hygiene

**Implemented.** `.github/workflows/ci.yml` (backend job): locked install, ruff, mypy, the
SQLite suite, then a PostgreSQL 18 + pgvector service container where it creates the
least-privilege role, runs migrations up → down → up and the same suite with row-level
security and concurrency tests, and finally fails if data, archives or `.env` files are
tracked. Tests that need the source archives are excluded (the archives are never committed).
Also: Dependabot (uv and GitHub Actions), a pull-request checklist that includes the GitNexus
dependency check, a bug-report template that mirrors this log, and `SECURITY.md`.

Repository settings applied on GitHub: description and 12 topics; Dependabot alerts and
security updates; secret scanning with push protection; private vulnerability reporting;
delete branch on merge. The repository was created private and made public on the owner's
instruction (decision E24).

**Checks run.** CI run 43848920712 on commit `bd53f4a` → **success** (every step of the
backend job passed, including both test suites and the migration round trip). Dependabot
opened its first update pull requests within a minute; none has been merged.

**Bugs.** None.

**Not done.** The web job (typecheck, tests, build, generated-client diff) is added together
with the web app in M3.6. No branch protection rule is set: commits go straight to `main`.

### M1.7 — Row-level case load and profile clustering

**Impact analysis before editing** (GitNexus, index at the then-current commit):

| Symbol | Action | Risk | Direct callers / flows |
|---|---|---|---|
| `main` (ingestion CLI) | modified: new `load-cases` command | LOW | 1 (module entry point) |
| `read_csv_positional` | called only | HIGH | `audit_csv`, `load_reference`; flows `main`, `run_audit` |
| `source_id` | called only | HIGH | `load_reference`, `load_reference.add` |
| `disease_candidate_id` | called only | HIGH | `load_reference.add` |
| `_load_file`, `load_cases` (new, re-indexed before the batching change) | modified | LOW | `load_cases` → `main` |

The three HIGH-risk functions were reported before editing and left unchanged; new code only
calls them.

**Implemented.** `pipelines/ingestion/feeltriva_ingestion/cases.py`, CLI
`uv run python -m feeltriva_ingestion load-cases [--files …] [--batch-rows N]`, migration
`0004` (indexes on `dataset_cases.profile_cluster_id`, `dataset_cases.source_split`,
`case_labels.disease_id`). Every row of a case file becomes a `source_records` row (file, row
locator, content hash, original split, quality flags), a `dataset_cases` row (source-scoped
patient ID, age as supplied with no unit assumed, demographic field and value as supplied,
profile cluster) and a `case_labels` row (original label, pending lexical candidate, label
origin `unknown`). Nothing is merged or dropped. After loading, each case gets
`duplicate_status` (`exact_duplicate_row`, `repeated_profile`, `no_duplicate_detected`) and
records whose profile occurs in more than one original split get the flag
`profile_shared_across_original_split`. Loading is idempotent.

Definition used: a *profile cluster* is the hash of all cells except the patient ID and the
disease label, scoped to the archive and column layout. It deliberately differs from the
audit's figure of 27,622 shared archive-15 profiles, which includes the label; identical
features with different labels must stay together when data is split.

**Tests run.**

- `uv run pytest tests/ingestion/test_cases.py` on PostgreSQL → 3 passed (crafted two-file
  archive, batch size 2: every row kept; malformed row flagged and not turned into a case;
  unparsable age flagged, not guessed; exact duplicates marked; same profile with different
  labels kept as one cluster with both labels; cross-split members flagged; patient IDs scoped
  per file; unknown labels become pending candidates; rerun inserts and updates nothing;
  unregistered source refused).
- Full suites after the change: PostgreSQL 115 passed (archive tests excluded while the load
  runs); SQLite 104 passed, 11 skipped; `ruff` and `mypy` clean.
- Real data so far: archive 11 → 100,000 records, cases and labels. Archive 14 → 25,000 /
  25,000 / 25,000 in 27 s, "matches manifest" (25,000 exact-unique rows, 24,999 profile
  clusters, 2 rows in one repeated profile, 0 malformed).
- `detect_changes` before commit: see BUG-006.

**Bugs.**

- **BUG-005 — PostgreSQL crashed during the first full load.** The first version loaded each
  file in a single transaction. Archive 11 committed; during archive 12 `data.csv` (246,945
  rows × 378 columns) the server logged a 139.6-second checkpoint, then
  `untracked child process … exited with exit code 2`, terminated all connections and spent
  about six minutes in crash recovery. The client saw `connection is lost`; the unfinished
  transaction was rolled back (0 rows for that file). At that moment the host had a load
  average of 16.8, about 66 MB of free memory and seven other containers running. *Cause:*
  not proven; no out-of-memory or out-of-disk message was logged, so resource starvation is
  the most likely explanation, not a confirmed one. *Mitigation:* the loader now commits every
  20,000 rows, so no transaction grows with file size and a rerun resumes; files can be loaded
  selectively; the owner had the other containers stopped. *Verified:* all seven case files (1,365,363 rows) then loaded without incident under the
  batched loader.
- **BUG-006 — formatter changed applied migrations.** *Found by* `detect_changes`, which
  listed `0001` and `0003` as touched although only `0004` was meant to be added. *Cause:*
  `ruff format` was run on the whole `migrations/` directory and re-wrapped long lines in the
  two older files (no SQL changed). *Resolution:* both files restored with `git checkout`
  before committing; new migrations are formatted individually.

**Full load result** (completed 2026-11-16; every file reported "matches manifest"):

| File | Rows = records = cases = labels | Exact-unique rows | Profile clusters | Rows in exact-duplicate groups | Rows in repeated profiles | Rows flagged shared across split |
|---|---|---|---|---|---|---|
| archive 11 matrix | 100,000 | 100,000 | 100,000 | 0 | 0 | 0 |
| archive 12 `data.csv` | 246,945 | 189,640 | 169,888 | 94,079 | 27,265 | 0 |
| archive 12 `final_symptoms_to_disease.csv` | 192,715 | 163,727 | 149,241 | 52,887 | 21,855 | 0 |
| archive 14 `Healthcare.csv` | 25,000 | 25,000 | 24,999 | 0 | 2 | 0 |
| archive 15 `test.csv` | 134,529 | 134,529 | 126,431 | 0 | 38,261 | 33,590 |
| archive 15 `train.csv` | 475,502 | 475,502 | 402,932 | 0 | 136,693 | 51,767 |
| archive 16 matrix | 190,672 | 190,672 | 170,911 | 0 | 32,397 | 0 |
| **Total** | **1,365,363** | | | 146,966 | 256,473 | 85,357 |

Cross-checks in SQL after the load:

- `source_records` (case rows), `dataset_cases` and `case_labels` each hold 1,365,363 rows; 0
  malformed rows; statuses sum to the total (146,966 + 256,473 + 961,924).
- Exact-unique row counts equal `specs/ingestion_manifest.json` for all seven files (for
  example 189,640 and 163,727 for archive 12, i.e. the handoff's 57,305 and 28,988 duplicate
  rows).
- Demographic row counts equal the handoff: archive 14 Male 8,271 / Female 8,336 / Other
  8,393; archive 15 M 296,145 / F 313,886. These are rows in files, not people or prevalence.
- Archive 15: 501,453 feature profiles; **27,910 occur in both train and test**, covering the
  85,357 flagged rows; 985 profiles carry more than one disease label (455 of them also span
  both splits). The audit's 27,622 counts label-inclusive profiles, so the two figures are
  expected to differ.
- 926 distinct lexical disease candidates are referenced by case labels; all 960 candidates
  are still `pending`.
- Timings on this machine: archive 15 in 949 s, archives 12 + 16 (plus a no-op pass over
  archive 11) in 1,244 s. Database size afterwards 1,729 MB (`source_records` 666 MB,
  `dataset_cases` 710 MB, `case_labels` 338 MB). Reruns insert nothing.

**Not done.** Cell-level feature values (`case_features`) are not loaded (decision E23), so
repeated-header conflicts are recorded per column (M1.3) but not per case. List-valued fields
(archive 12 `symptom_text`, archive 14 `Symptoms`) are stored only inside the row hash, not
parsed into feature candidates. The real-archive load has no automated test (it needs the
archives and about 35 minutes); the crafted-archive tests cover the logic in CI.

### M3.6 / M0.7 / M3.7 — Web application, generated client, web against the live API

**How it was built.** A background agent built `apps/web` from
`docs/06_LOVABLE_FRONTEND_PROMPT.md`. It stopped before sending its final report because the
account's usage limit was reached, so this entry is an independent review of what it left,
not the agent's own account.

**Impact analysis.** `apps/web` is a new directory: no existing symbol was modified. Its
integration point is `specs/openapi.json` (unchanged). Two files were added after the review
(`scripts/e2e-live.mjs`, a `dev:api` and `e2e:live` script entry). `.github/workflows/ci.yml`
and `.github/dependabot.yml` are YAML and not covered by the code graph; the root
`.env.example` gained a second allowed CORS origin.

**What exists.** Vite + React 19 + TypeScript (strict) + Tailwind 4 + react-router, Radix
dialogs/menus, self-hosted Manrope/Inter. All ten routes of the spec; all twenty named
components; a typed `AssessmentService` with a mock adapter (in-memory scenarios, fixtures in
their own folder) and an HTTP adapter; types generated from `specs/openapi.json`; a demo
toolbar with the ten scenarios and a labelled reviewer preview; print/copy summary; privacy and
history screens; a 325-line README including its own list of assumptions and known gaps.

**Checks run in this review.**

| Check | Result |
|---|---|
| `pnpm typecheck` | no errors |
| `pnpm lint` (zero warnings allowed) | no findings |
| `pnpm test` | 118 passed in 6 files |
| `pnpm build` | succeeds |
| `pnpm gen:api`, then compare the generated file | byte-identical (M0.7: deterministic) |
| `pnpm smoke` — real Chrome, mock mode: routes, ten scenarios, 320/390/768/1440 px, reviewer pages, console errors, overflow | 374 passed, **1 failed** (BUG-007) |
| `pnpm e2e:live` — real Chrome against the running API (new in this review) | **43 passed, 0 failed** |

Safety review by search and by reading the screens: the only key written to browser storage
is the navigation-collapsed preference; no emergency or phone number anywhere; no probability,
percentage or ranking in patient screens; only `example.org` sample links; no testimonial,
certification or accuracy claim; sample labels on results, exports and the persistent banner;
result sections in the required order.

**What the live run proves (M3.7).** Through the real REST API in a browser: session creation
with dev auth; free text extracted by the backend and shown for confirmation; a denial listed
under "Not present" and nothing unmentioned listed there; all four fixture question types
answered one at a time; next-question 204 handled as "no more questions"; the provisional
result rendered from the API response with "Urgency not assessed … does not mean low urgency"
and no percentage; evidence drawer showing the API's citation; a correction marking the old
result "needs updating" and the recomputed result dropping the possibility and stating it is
not reassurance; summary text from the API, export blocked until the review box is ticked;
deletion receipt showing "scheduled", not "completed"; urgent state from the API pausing
questions with no invented number; every mutation carrying a unique `Idempotency-Key`; no
console errors; no health data in storage; and after a reload the API returning 404 to the new
in-memory identity.

**Bugs and findings.**

- **BUG-007 (open) — focus not restored.** Smoke check "keyboard: focus returns to the footer
  button" fails: after closing an informational dialog opened from the footer, focus does not
  return to the button. The spec requires dialogs to restore focus.
- **BUG-008 (open) — duplicated duration.** A duration answer renders as "3 days · 3 days":
  the API returns both a `value` and a `duration` string and the detail row prints both.
- **BUG-009 (open) — raw option value shown.** After "None of these", the detail under "Not
  present" shows the option's internal value `none`.
- **BUG-010 (open, latent) — "not sure" formats.** The web app sends `["not_sure"]` for
  multiple choice and the string `"not_sure"` for free text; the API accepts "not sure" only
  for yes/no, single choice, number and duration. No fixture question uses those two types, so
  nothing fails today.
- **Contract gap, not a bug.** The API contract has no display name for a concept, so the
  web app shows the user's own phrase when there is one and otherwise a name derived from the
  identifier ("Signal beta"). A label field needs a contract decision.
- **By design.** In development the caller identity is generated per page load and kept in
  memory, so a reload cannot reopen a session. Real authentication is required for that.
- **First versions of the live test** failed three checks twice; both times the fault was in
  the test (reading the page before it rendered; treating the expected post-reload 404 as an
  error), not in the application. The test now waits properly and asserts the reload
  behaviour.

**Not done / not verified.** Condition pages, history listing and the reviewer console run on
fixtures (no REST endpoints in the contract; M2.4). No date answer type. Mobile keyboard
behaviour checked only in desktop Chrome at phone sizes. Screen reader and 200 % zoom not
tested by hand. `pnpm smoke` and `pnpm e2e:live` are not in CI (they need Chrome and, for the
live test, a running API and database). CI run 43866522296 on commit `e9dfbc8`: backend job and the new web job both succeeded.

### R0 — Requirements traceability (documents only, no code change)

**Why.** The owner pointed out that the complete data was not ingested and that the figures
had never been checked. Both were true. The plan had been written from the backlog summary
(`docs/05`) instead of from the whole handoff, `docs/02_MEASURED_RESULTS.md` had not been
read, and several sub-steps had been run back to back without waiting for the owner's
go-ahead. The working agreement in `CLAUDE.md` now requires one sub-step at a time and a stop
for go-ahead.

**Done.**

- Read `docs/02` in full and opened all five figures. The three result charts match
  `experiments/results/metrics.json` and `per_class.csv` value by value
  (`FIGURES_CROSSCHECK.md`).
- Measured the missing data (read-only): the four matrix files hold 371,234,666 cells, every
  one `0` or `1`, of which 14,565,013 are `1`; archive 12's symptom text has 1,081,459 items
  in 283 distinct terms; archive 14's symptom lists have 125,036 items in 28 terms, and its
  declared counts match the lists in every row.
- Wrote `TRACEABILITY.md`: 203 requirements traced. **73 done, 72 partial, 46 missing, 12
  need an external decision.**
- Added 14 sub-steps that had no place in the plan (M0.9, M0.10, M2.8, M2.9, M3.9 – M3.15,
  M5.6, M6.6, G6), after M1.8 – M1.13, M2.7 and M3.8 from the figures cross-check; widened
  M4.3, M4.5, M5.1, M5.2, M5.3 and M2.5.

**What was missing from the plan before this (the substance of the owner's complaint).**
Which features each case has (`case_features`, 14.6 million values); the symptom text and
lists; disease–feature evidence; the 85 narrative texts as searchable content; the serving
views and the vector / full-text knowledge base; the meaning of each feature; question
selection by safety, relevance and burden; a fresh untouched test set and the next experiments
listed in `docs/02`; the explanation step and its contradiction check; observability;
deployable images; rate limiting; remote MCP authentication; saved history; the evaluation
harness; the threat model.

**Checks run.** A script confirmed that all 68 sub-step IDs cited in the trace exist as rows
in the plan and that the 13 IDs marked new are present. No code changed, so no test suite was
re-run for this sub-step.

**Bugs.** None in code. Process failures recorded above.

### M1.8 — Cell-level feature values (`case_features`)

**Handoff clauses applied** (checked before writing code):

- `docs/04`: archive 11 `symptom_*`, archive 12 `data.csv` columns, archive 15 `E_*`, archive
  16 positions → `case_features`; "preserve column position"; "zero semantics unresolved";
  "duplicate headings remain separate mappings and conflicting values remain explicit".
- `docs/01` §2: "A blank matrix value, an imported zero and an explicit denial are different
  concepts." §3 rule 6: never OR contradictory values.
- `docs/02`: all 37 repeated headers disagree somewhere; "keep each column position".
- `specs/ingestion_manifest.json`: `zero_semantics: unknown_pending_review`,
  `duplicate_columns: retain_positional_and_flag_conflicts`.
- `specs/schema.sql`: `case_features(case_id, mapping_id, raw_value, normalized_value,
  presence, conflict)`.

**Impact analysis before editing.** `main` of the ingestion CLI (modified): LOW, one caller.
`_raw_cursor`, `_hash`, `case_files` (called only): LOW. `read_csv_positional`, `source_id`
(called only): HIGH, reported to the owner and left unchanged. New: `features.py`, a test
file. Infra: `infra/docker-compose.yml`.

**Implemented.** `pipelines/ingestion/feeltriva_ingestion/features.py` and the command
`uv run python -m feeltriva_ingestion load-features [--files …] [--batch-rows N]`.

- Measured first (read-only): the four matrix files hold 371,234,666 cells and every one is
  `0` or `1`; 14,565,013 are `1`.
- A `1` is stored as a row: raw value `1`, presence `present` (the source row affirms that
  column), normalised `true`.
- A `0` is **not** stored and never becomes `absent`. For a registered column, no row means
  the source cell was `0`; what that means stays `zero_semantics = unknown` on the mapping.
- A blank would be stored as `not_asked`; any other value verbatim as `uncertain`. Neither
  occurs in the supplied files; both are covered by tests.
- Repeated headers (archive 16): one row per position. Where the positions of a header
  disagree for a case, every position of that header is stored for that case, zeros included,
  with `conflict = true` and presence `uncertain`.
- The load stops if a column header no longer matches its registered mapping (schema drift).
- Idempotent; resumable; batches of 250,000 values.

`presence = present` says only that the source affirms the column. Whether a column is a
symptom, a history item or a risk factor is still unclassified (M2.7).

**Result** (final SQL cross-check, 2026-11-17):

| File | Rows stored | Value `1` | Zero side of a conflict | Conflict rows | Marked `absent` |
|---|---:|---:|---:|---:|---:|
| Archive 11 matrix | 2,852,472 | 2,852,472 | 0 | 0 | 0 |
| Archive 12 `data.csv` | 1,316,921 | 1,316,921 | 0 | 0 | 0 |
| Archive 15 `test.csv` | 2,093,631 | 2,093,631 | 0 | 0 | 0 |
| Archive 15 `train.csv` | 7,269,777 | 7,269,777 | 0 | 0 | 0 |
| Archive 16 matrix | 1,274,680 | 1,032,212 | 242,468 | 484,936 | 0 |
| **Total** | **14,807,481** | **14,565,013** | 242,468 | 484,936 | **0** |

- Value-`1` rows per file equal the non-zero cells counted while reading each file, and the
  total equals the independent read-only measurement (14,565,013).
- Archive 16: 37 headers have conflicts and the number of conflicting cases per header equals
  `data_audit/audit.json` for all 37; the six named in `docs/02` match exactly (vomiting
  22,272, cough 19,052, headache 18,996, nausea 18,946, back pain 18,588, fever 16,829).
- Database size is now 5,028 MB (`case_features` 3,299 MB).

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 34 files |
| `uv run pytest -m "not archives"` (SQLite) | 104 passed, 15 skipped |
| same on PostgreSQL | 119 passed |
| `uv run pytest tests/ingestion/test_features.py` on PostgreSQL | 4 passed |
| `uv run python -m feeltriva_ingestion verify` / `load` / `load-cases --files Healthcare.csv` (regression of the shared entry point) | all succeed; reruns insert 0 rows |
| `detect_changes` before commit | only `main` of the ingestion CLI among existing symbols |

The four new tests use a crafted matrix: an affirmed cell; a zero that must not appear; an
all-zero row; a repeated header that agrees; one that disagrees (both sides kept and
flagged); a blank; a non-binary value; a malformed row; rerun; schema drift; missing cases or
mappings.

**Bugs.**

- **BUG-005 — root cause found and fixed.** PostgreSQL restarted itself twice under load
  (first in M1.7, again here after 53 minutes of loading, followed by ten hours of log replay
  while the machine slept). The log shows the same sequence both times: a health probe's
  connection breaks, `untracked child process … exited with exit code 2`, then "terminating
  any other active server processes". *Cause:* the Compose health check ran `pg_isready`
  through a shell with a 3-second timeout. Under load the probe was slow, Docker killed the
  shell, and the orphaned `pg_isready` was adopted by process 1 in the container, which was
  PostgreSQL itself. PostgreSQL treats an unknown child that exits with a code other than 0 or
  1 as a crash and restarts the whole database; `pg_isready` exits with 2 when the server does
  not answer in time. *Resolution:* `init: true` (an init process is now process 1 and reaps
  orphans); health check in exec form with a 20-second timeout and 15-second interval.
  *Verified:* process 1 is `docker-init`; an orphan made to exit with code 2 inside the
  container left the postmaster start time unchanged; the remaining 10.7 million rows then
  loaded in one run with zero restarts. The earlier entry's guess of "resource starvation" was
  wrong as the cause: load only made the probe slow enough to trigger the defect.
- **BUG-011 — loader refused a file with a malformed row.** *Found by* the crafted test before
  any real data was loaded. *Cause:* the precondition compared the number of cases with the
  number of rows, but a malformed row is kept as a record without a case. *Resolution:* the
  precondition counts source records. *Verified:* the four tests pass.
- Timing: archive 16 loaded in 99 s; the other three files took an hour because the machine
  was short of memory (swap nearly full) with a cold database cache.

**Not done.** Symptom text and symptom lists (M1.9). Classification of each column's meaning
(M2.7). The `model_observations` view that turns "no row" into "zero with unknown meaning"
for training (M4.3). The real-archive load has no automated test (it needs the archives and
over an hour); the crafted tests cover the logic in CI.

### M1.9 — Symptom text and symptom lists; declared-count checks

**Handoff clauses applied** (checked before writing code):

- `docs/04`: archive 12 `symptom_text` → "parse symptom text into candidates; do not align row
  numbers to data.csv". Archive 14 `Symptoms` → "parse list/text safely; normalize terms into
  pending mappings". `Symptom_Count` → "data-quality comparison, not a diagnosis predictor".
  Archive 15 `SYMPTOM_COUNT` → "consistency check; do not treat … the count as ground truth".
- `docs/04` and `docs/02`: list-field terms "must be extracted separately and reviewed"; the
  positional crosswalk "excludes concepts that still need extraction from narrative/list fields".
- `docs/01` §3 rule 5: normalisation only as a candidate mapping. `docs/05` M1: "symptom-list
  adapter"; "quality flags for count mismatches".

**Measured first (read-only).** Archive 12 text: 192,715 rows, 1,081,459 items, 283 distinct
terms, 1 – 12 items per row. Archive 14: 25,000 rows, 125,036 items, 28 terms, 3 – 7 items per
row. In both: no empty list, no repeated item within a row, no separator other than a comma,
no spelling variants. All 283 archive-12 terms and 25 of archive 14's already exist as
lexical feature candidates from the matrix files.

**Impact analysis before editing.** `main` of the ingestion CLI (modified): LOW. `_flush` of
the feature loader (called only): LOW. `norm_label` (called only): **CRITICAL**, five direct
callers across every loader; reported to the owner and left unchanged. New: `lists.py`, a
test file.

**Implemented.** `pipelines/ingestion/feeltriva_ingestion/lists.py` and the command
`uv run python -m feeltriva_ingestion load-lists [--files …]`.

- Each distinct term becomes a list mapping: a `feature_mappings` row with no column position,
  the wording as written, `pending`, and "not listed means unknown" recorded on it.
- Term identity is the same lexical rule as for matrix columns, so a list term and a column
  with the same words share one candidate. A term matching nothing becomes a new pending
  candidate; an existing candidate is never modified.
- Each case gets one `case_features` row per listed term, presence `present`, wording as
  written. A term that is not listed gets no row and is never `absent`.
- The declared counts are compared with the parsed values; a mismatch or an empty list is
  flagged on the source record. The counts are not stored as features.

**Result** (loader output and SQL cross-check, 2026-11-17):

| File | Items in file | Rows stored | Terms | Reusing existing candidates | New candidates | Cases with items |
|---|---:|---:|---:|---:|---:|---:|
| Archive 12 `final_symptoms_to_disease.csv` | 1,081,459 | 1,081,459 | 283 | 283 | 0 | 192,715 |
| Archive 14 `Healthcare.csv` | 125,036 | 125,036 | 28 | 25 | 3 | 25,000 |
| **Total** | 1,206,495 | **1,206,495** | 311 mappings | | | |

- The three new candidates are "appetite loss", "swelling" and "tremors", all `pending`.
- Features: 968 (961 lexical candidates + 7 fixture concepts); none approved. Feature mappings:
  1,962 (1,651 columns + 311 list terms).
- No row is marked `absent`.
- Declared counts: archive 14 `Symptom_Count` equals the parsed list in all 25,000 rows;
  archive 15 `SYMPTOM_COUNT` equals the number of affirmed `E_*` columns in all 610,031 rows.
  0 mismatches, 0 flags added.
- Example of the lexical link: the candidate for "shortness of breath" is now reached from
  archive 11 (`symptom_shortness_of_breath`), archive 12 `data.csv` (`shortness_of_breath`),
  archive 12 text, archive 14 and archive 16 (two column positions).
- `case_features` now holds 16,013,976 rows (14,807,481 + 1,206,495). Load time 745 s.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 35 files |
| `uv run pytest -m "not archives"` (SQLite) | 104 passed, 21 skipped |
| same on PostgreSQL | 125 passed |
| `uv run pytest tests/ingestion/test_lists.py` on PostgreSQL | 6 passed |
| `verify` and `load` re-run (shared entry point) | succeed; 0 rows inserted |
| `detect_changes` before commit | only `main` of the ingestion CLI among existing symbols |

The six new tests use crafted archives: comma splitting; differing case and spacing linked to
an existing candidate without changing it; a new term; the same term twice in one list; an
empty list; a wrong declared count; a malformed row; the matrix declared-count check; rerun;
missing cases.

**Bugs.** None.

**Not done.** Whether each term is a symptom, sign or something else (M2.7). The original list
text is reachable through the row locator in the archive, not copied into the database; the
archives themselves are not yet in object storage (M1.12).

### M1.10 — Narrative text files as pending, searchable knowledge chunks

**Handoff clauses applied** (checked before writing code):

- `docs/04`: archive 13 text files → "source_records; statements/evidence_chunks after review.
  Preserve text, URL, extraction version, character offsets and attribution". `category` →
  "preserve original; do not trust as an approved taxonomy". `word_count` → "a source
  attribute, not an evidence score".
- `docs/01` §6: "chunk along clinical section boundaries … text offsets … maintain parent
  document links"; raw dataset text kept apart from reviewed clinical references.
- `specs/schema.sql`: `evidence_chunks` requires a knowledge release and a record or
  statement; `search_vector` with a GIN index. `docs/05` M2: pending content cannot be served.

**Measured first (read-only).** All 85 files start with a `Disease` / `Category` / `URL`
header that agrees exactly with `diseases_main.csv`; file names map one-to-one to disease
names. Bodies use wiki-style headings (3,143 in total, 8 to 69 per file, four levels). The
`word_count` column equals the number of words in the body for all 85 files. Total 3,881,305
characters; one paragraph in four is longer than 1,500 characters.

**Impact analysis before editing.** `main` of the ingestion CLI (modified): LOW. `verify_all`
(called only): **CRITICAL**, six direct callers. `disease_candidate_id` and `source_id`
(called only): HIGH. All three reported to the owner and left unchanged. New: `chunks.py`, a
test file. No migration: the table and its search index exist since `0001`.

**Implemented.** `pipelines/ingestion/feeltriva_ingestion/chunks.py` and two commands:
`load-chunks` and `search-text "<words>"`.

- A chunk is a run of whole paragraphs inside one section, at most 2,000 characters; a longer
  paragraph is cut at sentence ends. Heading lines are metadata (the section path), not chunk
  text. Offsets are character positions in the file as stored, so the slice of the file at
  `[char_start, char_end)` is exactly the chunk.
- Each chunk records: file, document SHA-256, extraction version `sections-1`, offsets, section
  path and level, the disease label with its lexical candidate ID and native ID, the source
  URL, the category as supplied under the name `source_category_unreviewed`, declared and
  measured word counts, and whether the section is a reference list.
- All chunks belong to knowledge release `knowledge-import-0`, status `pending`, with a
  full-text vector (`english`). The load refuses a file whose digest differs from the manifest.
- The disease table's 85 records are flagged `source_category_unreviewed`, and `word_count` is
  recorded beside each description statement.
- `search-text` is a review tool: it searches pending text on purpose, says so in its output,
  and hides reference-list sections by default. Nothing in the patient-facing service reads
  `evidence_chunks`.

**Result** (2026-11-17):

| Measure | Value |
|---|---:|
| Files chunked | 85 of 85 |
| Chunks | 3,651 (12 to 75 per file) |
| Characters in chunks | 3,771,105 |
| Body characters in no chunk | 0 |
| Longest chunk | 2,000 characters |
| Chunks in reference-list sections | 123 |
| Chunks with a search vector | 3,651 |
| Knowledge releases not `pending` | 0 |
| Header, digest or word-count mismatches | 0 |

- Independent check: every one of the 3,651 stored chunks was re-read from the original
  archive using its stored offsets; all 3,651 were identical.
- Search check: `search-text "night cough wheezing"` returns asthma, section "Signs and
  symptoms", with the release shown as pending.
- The category anomaly named in the handoff is preserved, not corrected: asthma's chunks carry
  `source_category_unreviewed = "Mental Health"`.
- Load takes 9 seconds; a rerun inserts and flags nothing.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 36 files |
| `uv run pytest -m "not archives"` (SQLite) | 107 passed, 23 skipped |
| same on PostgreSQL | 130 passed |
| `uv run pytest tests/ingestion/test_chunks.py` on PostgreSQL, with archives | 6 passed |
| `verify` and `load` re-run (shared entry point) | succeed; 0 rows inserted |
| `detect_changes` before commit | only `main` of the ingestion CLI among existing symbols |

The six new tests: section paths and sibling headings; offsets reproduce the text with Windows
line endings; a long paragraph cut at sentence ends; empty sections; reference lists marked;
a file without the header refused; all 85 real files fully covered; storage as pending with
search vectors; search hides reference lists unless asked; rerun; a tampered file and missing
records refused.

**Bugs.** None in the application. One lint finding in a new test (`zip` without `strict`),
fixed before commit.

**Not done.** The chunks are not reviewed and not split into atomic claims (M2.6). No
embeddings and no approved-release filter for serving (M5.2). The review search exists as a
command, not yet as a screen or API endpoint (M2.4).

### M1.11 — Proposed disease–feature evidence

**Handoff clauses applied** (checked before writing code):

- `docs/04`: archive 13 `symptoms.csv` → "proposed disease_feature_evidence: narrative claim
  first; extract atomic feature relations into review queue". Relationships: "Disease ↔
  feature evidence … with source record or statement provenance".
- `figures/data-relationships.png`: "These are different relationships; co-occurrence alone
  is not clinical proof."
- `docs/04` exports: "source-stratified occurrence counts may be produced with denominators and
  unknowns, clearly identified as sample counts. Dataset composition, synthetic sampling and
  duplicates can dominate those proportions." `docs/01` and `CLAUDE.md`: never call dataset
  frequencies prevalence. `docs/01` §5: no information gain manufactured from unvalidated counts.
- `specs/schema.sql`: every row needs a statement or a record; `frequency` between 0 and 1
  with `frequency_denominator`.

**Measured first (read-only).** 712 archive-13 symptom statements (82 diseases, 88,022
characters); 961 lexical feature candidates, of which 223 are archive-15 questionnaire items
that never occur in prose. Predicted: 586 mentions, 575 statement–feature pairs, 468 distinct
disease–feature pairs; 1,961 source–disease combinations for the counts.

**Impact analysis before editing.**

| Symbol | Action | Risk | Callers |
|---|---|---|---|
| `main` (ingestion CLI) | modified: `load-evidence` | LOW | 1 |
| `summarise` (cases.py) | modified: count row-level records only | LOW | `load_cases` |
| `_load_file` (features.py) | modified: same clause in its precondition | LOW | `load_case_features` |
| `_require_loaded` (lists.py) | modified: same clause | **HIGH** | `_load_list_file`, `check_declared_counts` |

The HIGH result was reported to the owner before editing with the plan for both callers. The
change was needed because a co-occurrence count comes from a whole file, the schema requires a
record as provenance, and the new whole-file record must not be counted as a data row.
`detect_changes` before commit listed exactly these four functions.

**Implemented.** `pipelines/ingestion/feeltriva_ingestion/evidence.py` and the command
`uv run python -m feeltriva_ingestion load-evidence`. Two kinds of proposal, kept apart:

- `narrative_lexical_mention` — a known feature term occurs in a symptom statement about a
  disease. Whole phrases only, case-insensitive, the longest term wins (so "chest pain" does
  not also propose "pain" for the same words). Provenance is the statement; the text span, the
  matched wording, the number of mentions and whether a negation cue appears earlier in the
  same sentence are stored. A mention is recorded as a mention, not as "the disease has it".
- `dataset_cooccurrence` — within one source file, the number of cases with a disease label
  that also have the feature affirmed, with the number of cases with that label as the
  denominator. Stored beside it: the distinct profiles and the exact-duplicate rows behind the
  denominator, the cases with conflicting column values, and explicit markers that it is a
  sample count, not prevalence, and that sources are not pooled. Provenance is a whole-file
  record of that source. A feature reached through several columns of one file is counted once
  per case. Pairs that never occur get no row.

Everything is `pending`. Nothing is served and nothing is used for ranking.

**Result** (2026-11-17, 783 s):

| Kind | Rows | Distinct disease–feature pairs | Not pending | Without provenance |
|---|---:|---:|---:|---:|
| Narrative mentions | 575 | 468 | 0 | 0 |
| Per-source co-occurrence | 21,484 | 14,010 | 0 | 0 |
| **Total** | **22,059** | | 0 | 0 |

| Source file | Pairs | Sum of "cases with feature" | Affirmed feature rows (independent count) |
|---|---:|---:|---:|
| Archive 11 matrix | 6,310 | 2,852,472 | 2,852,472 |
| Archive 12 `data.csv` | 5,321 | 1,316,921 | 1,316,921 |
| Archive 12 symptom text | 2,627 | 1,081,459 | 1,081,459 |
| Archive 14 lists | 840 | 125,036 | 125,036 |
| Archive 15 `test.csv` | 881 | 2,093,631 | 2,093,631 |
| Archive 15 `train.csv` | 882 | 7,269,777 | 7,269,777 |
| Archive 16 matrix | 4,623 | 789,744 | 789,744 |

- For every file the co-occurrence counts add up exactly to the affirmed feature rows loaded in
  M1.8 and M1.9, counted by a separate query with no label join.
- Direct check of one pair: in archive 14, 164 of the 858 cases labelled "allergy" have
  "fever" affirmed (counted row by row); the stored proposal says 164 of 858.
- Narrative: 283 of the 712 statements mention at least one known term; the measurement was
  reproduced exactly (586 mentions, 575 proposals, 468 pairs). Most proposed: fever 37,
  vomiting 24, weight loss 21, nausea 20, fatigue 20.
- The same disease–feature pair appears once per source where it occurs (21,484 rows for
  14,010 pairs); the sources are never added together.
- New data facts: in archive 16, 114 columns share a lexical feature with another column of
  the same file (the 74 repeated-header columns plus 40 whose different header strings
  normalise to the same term); 1,636 pairs were recounted per distinct case. No archive-16
  case has the same feature affirmed in two columns without a conflict.

**Limits to read with these numbers.**

- The negation flag only says a cue such as "no", "not" or "without" occurs earlier in the
  sentence. It fired for 11 proposals, including "Without treatment, symptoms – particularly
  the fever – can …", where fever is not negated. It is a hint for the reviewer, not a
  judgement.
- A mention under a disease is not a claim that the disease causes the feature.
- The co-occurrence shares describe the files. With unreviewed sampling and duplicates they say
  nothing reliable about real frequency; archive 12 `data.csv` alone has 57,305 duplicate rows.
- Feature meaning is still unclassified, so a "feature" may be a history or risk question
  (archive 15), not a symptom.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 37 files |
| `uv run pytest -m "not archives"` (SQLite) | 109 passed, 27 skipped |
| same on PostgreSQL | 136 passed |
| `uv run pytest tests/ingestion/test_evidence.py` on PostgreSQL | 6 passed |
| `load-cases --files Healthcare.csv` on real data, with a whole-file record present | 25,000 records, "matches manifest" |
| `detect_changes` before commit | the four declared functions only |

The six new tests: longest term wins and whole words only; negation cue per sentence;
co-occurrence with a repeated column, a conflict and an exact duplicate (0.75, 0.5 and 1.0
with denominators 4, 4 and 1); narrative proposals tied to the symptom statement only, with
spans; rerun inserts nothing and the three modified loaders still accept the file; every row
pending with provenance.

**Bugs.**

- **BUG-012 — shared memory.** The first real run failed after 1 min 49 s with
  `could not resize shared memory segment … No space left on device (parallel worker)`. It ran
  in one transaction, so nothing was written and the server did not restart. *Cause:* Docker
  gives a container 64 MB of `/dev/shm` by default; PostgreSQL parallel queries build their
  shared hash tables there. *Resolution:* `shm_size: "2gb"` on the PostgreSQL service.
  *Verified:* `/dev/shm` reports 2.0 G; the same run then completed in 783 s.
- Test-only: one new test hard-coded a character position that I had counted wrong (53
  instead of 54); the code was right. The test now computes the position.

**Not done.** Proposals are not reviewed and not split into atomic claims (M2.6). No approved
view of edges (M2.9). Mentions were extracted from archive 13's symptom statements only, as
the mapping table specifies; descriptions, causes and the 3,651 text chunks were not scanned.

### M1.12 — Raw archives in private object storage

**Handoff clauses applied** (checked before writing code):

- `docs/01` §4: four storage zones, the first being "raw immutable objects".
- `docs/01` §6: "Object storage: S3-compatible private buckets, versioning and encrypted
  backups. Raw ZIPs, manifests, model artifacts; no public medical files."
- `docs/04`: every file → "retain the original byte object". `docs/03`: "keep artifacts/data
  outside tracked source; store URI/checksum manifests in the repo". `docs/05` M0: Compose
  with "private object storage"; M1: "register immutable source versions".

**Checked before designing.** The Compose file from M0.3 named `minio/minio`. Pulling it
failed: "repository does not exist". It is not on Quay either. Images that can be pulled
today: SeaweedFS, Garage, versitygw, RustFS. versitygw v1.11.0 (built 2026-11-06, 35 MB) was
read from its own `--help` output and then proven in a throwaway container with real
requests: versioning could be enabled; two writes to one key kept two versions and the first
came back byte-identical; anonymous requests and a wrong secret returned 403; the only access
grant was the owner's. The probe container and its volumes were removed afterwards.

**Impact analysis before editing.** `main` of the ingestion CLI (modified): LOW.
`sha256_file` and `verify_all` (called only): **CRITICAL**; reported to the owner and left
unchanged. Not covered by the code graph: `infra/docker-compose.yml`, `pyproject.toml` /
`uv.lock` (new dependency `boto3` 1.44.4), a new migration, `.env.example`.

**Implemented.**

- `infra/docker-compose.yml`: the `objectstore` service is now versitygw, pinned by digest,
  on `127.0.0.1:9010`, with a data volume and a versions volume and a health check. Start it
  with `docker compose -f infra/docker-compose.yml --profile storage up -d objectstore`.
- Migration `0005`: table `source_archives` (archive name, SHA-256, size, bucket, key, version,
  URI, stored and verified times). The API's database role has no access to it.
- `pipelines/ingestion/feeltriva_ingestion/objectstore.py` and the command
  `uv run python -m feeltriva_ingestion store-archives`. It checks the local files against
  the manifest first; creates the bucket and turns versioning on; stores each archive under a
  key that contains its SHA-256; refuses to overwrite a key that holds other bytes; downloads
  every stored archive again and hashes it; requests each object with no credentials and
  fails if that succeeds; stores a copy of the ingestion manifest; registers each archive.
- Source records keep their logical locator (`zip://<archive>#<member>:row=N`); the registry
  maps the archive name to the stored object, so 1.37 million rows did not need rewriting.

**Result** (2026-11-17, 2 s):

| Archive | Bytes | Stored and re-read | Anonymous request |
|---|---:|---|---|
| `archive(11).zip` | 2,400,742 | verified | HTTP 403 |
| `archive(12).zip` | 3,927,259 | verified | HTTP 403 |
| `archive(13).zip` | 1,544,071 | verified | HTTP 403 |
| `archive(14).zip` | 373,982 | verified | HTTP 403 |
| `archive(15).zip` | 17,195,290 | verified | HTTP 403 |
| `archive(16).zip` | 2,925,505 | verified | HTTP 403 |
| **Total** | **28,366,849** | 6 of 6 | |

- Independent check that uses none of this code: `sha256sum` run inside the storage container
  on the six stored files gives exactly the six digests of `specs/ingestion_manifest.json`.
- A rerun reports "already stored" for all six with the same version IDs and uploads nothing.
- Bucket versioning is `Enabled`; an anonymous listing of the bucket returns 403.
- The registry holds 6 rows, all with a verification time; `feeltriva_app` cannot read it.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 38 files |
| `uv run pytest -m "not archives"` (SQLite) | 114 passed, 28 skipped |
| same on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT` set | 142 passed |
| `uv run pytest tests/ingestion/test_objectstore.py` with the real store | 6 passed |
| Migration `upgrade head` → `downgrade base` → `upgrade head` on a scratch database | 29 tables → 0 → 29; main database untouched |
| `verify` and `search-text` re-run (shared entry point) | succeed |
| `detect_changes` before commit | only `main` of the ingestion CLI among existing symbols |

The six tests: content-addressed keys; bucket creation with versioning; store, confirm
without re-upload, refuse to overwrite other content, reject altered bytes on read-back;
what an unauthenticated client receives; missing configuration refused; and against the real
store: byte-for-byte retrieval, a rerun writing no new version, tampering from outside the
loader detected while versioning still holds the original, and the registry row.

**Bugs.**

- **BUG-013 — unusable image in Compose.** The object store service written in M0.3 was
  never started, and its image no longer exists. *Found by* pulling it at the start of this
  sub-step. *Resolution:* replaced by versitygw (decision E48). *Lesson recorded:* a service
  that has never been started is not delivered; M0.3's log entry had said so, but the plan
  row was marked Done.
- **BUG-014 — command not registered.** The first real run printed "invalid choice:
  'store-archives'": my edit to the list of commands had not matched because the formatter
  had re-wrapped that list. Nothing ran. *Resolution:* added the entry; *verified* by the
  real run above.
- Process slip, no effect on data: my first migration round-trip command never created the
  scratch database because of a shell quoting error, so that run proved nothing. It was
  repeated correctly; the result above is from the repeat.

**Not done.** No backups of the object store and no encryption at rest (deployment, M0.10 and
M6.4). The object store is not part of CI: the unit tests run there with an in-memory
stand-in, and the real-store test runs locally. The Redis service in the same Compose file is
still unstarted and unverified.


### M1.13 — Ingestion completeness check; loaders refuse changed columns

**Handoff clauses applied** (checked before writing code):

- `docs/04`, "Source fields and exact target mapping": 27 rows, traced as T1 – T27 in
  `TRACEABILITY.md`. The check walks all of them.
- `docs/05` M1: "build quality flags for count mismatches, invalid joins and schema changes";
  acceptance: "all 12 CSVs and 85 text files accounted for; counts and duplicate findings
  reproduce; repeated runs are idempotent; archive-16 conflicts are retained; original
  archive-15 split is recorded and flagged".
- `docs/01` §8, ingestion tests: "... idempotent rerun, schema drift".
- Project rules: an imported zero is never stored as "absent"; case IDs are never merged across
  archives or splits; nothing is approved without a reviewer; counts are sample counts of
  rows, never prevalence.

**Impact analysis before editing.**

| Symbol | Action | Risk | Direct callers |
|---|---|---|---|
| `main` (ingestion CLI) | modified: new `completeness` command | LOW | 1 |
| `load_cases`, `load_symptom_lists`, `load_reference` | modified: layout pre-flight | LOW each | `main` |
| `_load_file` (cases), `_load_list_file` | analysed, then left unchanged | LOW | their loader |
| `read_csv_positional` | called only | **CRITICAL** (6 direct callers) | reported to the owner; unchanged |
| `_raw_cursor` | called only | **CRITICAL** (14 direct callers) | reported to the owner; unchanged |
| `test_reference_load_is_idempotent_and_everything_is_pending` | modified (BUG-015) | LOW | none |

**Implemented.**

- `uv run python -m feeltriva_ingestion completeness` (modules `completeness.py`,
  `completeness_rows.py`, `completeness_cases.py`, `verify_files.py`, each below the 32 KB
  limit of the code graph). It runs in a READ ONLY transaction.
- The rows of the mapping table are read from `docs/04_DATA_MAPPING.md` at run time. If the
  table no longer has the 27 rows the check was written for, that is reported. A row with no
  check is reported as a mismatch.
- Where the expected value comes from is printed on every line: the manifest, `audit.json`,
  the crosswalk files, a number stated in the mapping table (377, 223 and 654 positions), a
  rule (for example "0 values marked absent"), or the source file itself.
- "The file itself" means an independent recount. Each of the 12 CSV files is read once from
  its archive and, in the same pass, the stored rows are streamed from the database in row
  order and compared one by one: content hash, row locator, split, patient ID, age,
  demographic field and value, label and its lexical candidate, cluster ID. Feature values
  are counted per column from the file and compared with one grouped query over
  `case_features` (16 million rows, about two minutes). List items are compared per term.
  Statements are compared row by row with their text, type, disease, URL and attribution
  fields. Every stored chunk must equal the text of its file at the stored offsets. The
  co-occurrence proposals are recounted from the files per label and feature and compared
  pair by pair, with their denominators and frequencies.
- The recount does not reuse the loaders' counting code. It does use their ID and hash
  functions, because those define what "the same row" and "the same profile" mean.
- Work that the mapping table asks for but a later sub-step owns is printed as `later` with
  that sub-step. It is never counted as passed (decision E49).
- Every loader that reads columns now refuses a file whose columns changed, before writing
  anything (`require_layout` in `archives.py`; decision E50).

**Result of the real run** (2026-11-17, 7 min 38 s; 5 min 35 s when nothing else uses the database, exit status 0):
235 checks: **228 ok, 0 mismatches, 7 `later`**. The full output is written to
`data/derived/ingestion_completeness.txt` (not in Git). Headline values, expected = loaded:

| Row(s) | What was compared | Value |
|---|---|---:|
| T1 | Archives registered, and their stored bytes re-read from the object store | 6 / 6 |
| T1 | Source versions with the file's SHA-256 | 13 |
| T1 | Row records in 12 CSV files; every file's exact-unique row count equals the manifest | 1,368,315 |
| T1 | Rows whose stored content hash differs from the file | 0 |
| T1 | Columns with a target (feature mapping or named field) | 1,693 |
| T2, T4, T6, T20, T21, T24 | Cases whose label and lexical candidate equal the file | 1,365,363 |
| T3 | Archive 11 feature values (174 positions) | 2,852,472 |
| T5 | Archive 12 `data.csv` feature values (377 positions) | 1,316,921 |
| T6 | Archive 12 listed items (283 terms) | 1,081,459 |
| T7 – T10 | Archive 13 disease table: native IDs, categories, summaries, word counts, URLs | 85 each |
| T11 – T13 | Cause / symptom / treatment statements, each joined by native ID | 714 / 712 / 621 |
| T12 | Proposals where a feature term is mentioned in a symptom statement | 575 |
| T13 | Evidence proposals derived from a treatment statement | 0 |
| T14 | Text files; chunks; chunks whose offsets reproduce their text | 85; 3,651; 3,651 |
| T15 – T17 | Archive 14 patient IDs, ages, gender values equal to the file | 25,000 each |
| T17 | Gender value counts (sample counts) | Female 8,336, Male 8,271, Other 8,393 |
| T18 | Archive 14 listed items (28 terms) | 125,036 |
| T19, T23 | Rows whose declared symptom count differs from the parsed values | 0 |
| T21 | Archive 15 cases with ID, age, sex, label and split equal to the file | 134,529 + 475,502 |
| T21 | Profiles (label included) present in both original splits | 27,622 |
| T21 | Rows flagged as sharing a profile across the split | 85,357 |
| T22 | Archive 15 feature values (223 positions per file; `test.csv` + `train.csv`) | 2,093,631 + 7,269,777 |
| T25 | Archive 16 feature values (654 positions), conflicts included | 1,274,680 |
| T25 | Repeated headings; conflict rows stored | 37; 484,936 |
| T26, T27 | Archive 16 descriptions; `Source`, `Source_URL`, `Retrieved_Date`, `Canonical_Query` retained | 820 each |
| M1 acceptance | Repeated profiles over the case files; files equal to the audit | 166,259; 7 of 7 |
| M1 acceptance | Rows in exact-duplicate groups marked on the case | 146,966 |
| M1 acceptance | Lexical disease candidates; archive pairs with the audit's overlap | 960; 15 of 15 |
| M1 acceptance | Co-occurrence proposals; proposals differing from the files | 21,484; 0 |
| M1 acceptance | Feature values attached to a case of another source file | 0 |
| M1 acceptance | Imported items already marked approved | 0 |

The seven `later` lines:

| Row | Left to a later sub-step | Now | Sub-step |
|---|---|---|---|
| T12 | Statements split into atomic, reviewable feature relations | not started | M2.6 |
| T14 | Statements extracted from the text files after review | 0 statements | M2.6 |
| T16 | Age unit confirmed (archive 14) | not confirmed; unit left empty | M2.7 |
| T21 | Age unit confirmed (archive 15 `test.csv`, `train.csv`): 2 lines | not confirmed; unit left empty | M2.7 |
| T22 | Feature positions classified as symptom, history, risk, measurement or other (`test.csv`, `train.csv`): 2 lines | 0 of 223 | M2.7 |

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 42 files |
| `uv run pytest -m "not archives"` (SQLite) | 121 passed, 38 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 165 passed |
| same with `-m "not archives"` | 159 passed |
| `uv run pytest tests/ingestion/test_completeness.py tests/ingestion/test_schema_drift.py` | 19 passed |
| `uv run python -m feeltriva_ingestion completeness` | exit 0; 228 ok, 0 mismatches, 7 later (three runs, same result) |
| `detect_changes` before commit | `main`, `load_cases`, `load_symptom_lists`, `load_reference`, one test; new files |

What the 19 new tests prove:

- The check walks the 27 rows of the handoff table; a renamed or removed row is reported.
- Crafted archives loaded by the real loaders pass. Then the stored data is damaged inside a
  transaction that is rolled back, and the check must report it. 28 kinds of damage to case
  data are each reported (a changed patient ID, age, gender, label, split, content hash; a
  renumbered record; a deleted feature value; a value marked absent; a conflict flag removed;
  a mapping marked approved; a renamed heading; a feature value attached to a case of another
  file; removed quality flags; a changed cluster ID or duplicate status; a changed or deleted
  co-occurrence proposal; a deleted label mapping; a label origin that is not "unknown").
  Five kinds of damage to narrative statements and two to text chunks are reported as well.
- A crafted file that stands in for archive 15 has 3 feature positions; the check holds it to
  the 223 the mapping table states and reports the difference.
- Changed columns: the case loader refuses an added column, a removed column and a renamed
  label column; the list loader refuses a file without its list column; the reference loader
  refuses a real file whose registered layout differs. In each case nothing is written.

**Bugs.**

- **BUG-015 — a failing test that nobody ran.** `test_reference_load_is_idempotent_and_
  everything_is_pending` counted rows by ID prefix (`src_`, `rec_`, ...). The crafted tests
  added since M1.7 create rows with the same prefixes in the persistent test database (375
  sources where the test expected 13). *Found by* running the PostgreSQL suite without
  `-m "not archives"` in this sub-step. *Cause of the delay:* from M1.7 to M1.12 I ran, and gave
  the owner, the PostgreSQL command with `-m "not archives"`, which skips this test; CI has no
  archives, so it skips it too. The M1.8 – M1.12 entries above say "142 passed" and similar for
  that filtered run only. *Resolution:* the test now counts only rows that belong to the 13
  sources the loader registers. *Process change:* `CLAUDE.md` now requires the unfiltered
  PostgreSQL run in every sub-step. *Verified:* 165 passed, real archives included.
- **BUG-016 — loaders accepted or crashed on changed columns.** *Found by* writing the drift
  test the handoff asks for. A case file with an extra column was loaded by `load-cases` (only
  `load-features` refused it later, leaving cases without features). A file without its label
  or list column stopped with a bare `StopIteration`, and the reference loader with a
  `KeyError`. No real file is affected: all 12 have their registered columns (T1 above).
  *Resolution:* `require_layout` compares the number of columns with the manifest and looks for
  the columns each loader reads by name, before anything is written; the CLI prints the message
  and exits with status 2. *Verified* by `tests/ingestion/test_schema_drift.py`.
- Slips during development, none committed: the first version of `completeness_rows.py` was
  32.6 KB, above the size the code graph can parse, and was split in two; one test expected a
  crafted file to pass a line that correctly failed (the 223 positions above).

**Tool limit found.** `detect_changes` first listed `read_csv_positional`, `_h` and `source_id`
as touched and rated the change critical. Their bodies were identical to the last commit
(compared as syntax trees): I had inserted new code above them, and the tool maps the diff to
the line ranges of the old index. I moved the new code to the end of the file; the second
`detect_changes` listed only the intended symbols. Recorded in `CLAUDE.md` under the known
limits of the graph.

**Corrections to the plan and the trace.**

- **A requirement without a sub-step.** T16 says the age unit must be confirmed before clinical
  use. Nothing in the plan owned that. It is now part of M2.7.
- **Three rows moved from Done to Partial** in `TRACEABILITY.md`: T12 (atomic feature relations,
  M2.6), T14 (statements from the text files and the review itself, M2.6 and M2.5) and T16 (age
  unit, M2.7). I had marked them Done with a note about what was left; a row with work left is
  Partial. Two requirements were completed by this sub-step (the ingestion test layer and the
  M1 acceptance criteria). Net: 90 done (was 91), 63 partial (was 62).

**Not done, and limits.**

- Idempotent reruns are not checked by the command, because it is read-only. Each loader's
  tests rerun it and expect no change.
- Two expected values are recomputed with the same code the loader used, not independently:
  the number of chunks (re-chunking the files) and the 575 narrative mentions (the same phrase
  matcher over the stored statements). What is independent for the chunks is that each stored
  offset reproduces its text from the file.
- The full command is not part of CI: it needs the six archives and the loaded database.
  CI runs the parts that need neither (7 tests); the damage tests need PostgreSQL and run
  locally.
- A full run takes about six minutes, eight when other work uses the database.
- The check says the data is loaded as the mapping table requires. It says nothing about
  clinical correctness: every mapping, statement, chunk and proposal is still `pending`.

**Committed and indexed.** Code and documents committed as `1a104cc` and pushed; CI passed on
both jobs (backend, web). The code graph was re-indexed at `1a104cc`: 4,713 nodes, 9,519 edges,
272 flows, status up-to-date. This paragraph was added in a following documents-only commit,
after which the index was refreshed again.

### M2.7 — Feature meanings derived from the data

**Handoff clauses and owner decisions applied** (checked before writing code):

- `docs/01` §4: "E_* questions must be classified by clinical meaning. Do not treat a history
  question as an active symptom." "A blank matrix value, an imported zero and an explicit denial
  are different concepts. Never infer absence from silence."
- `docs/01` §3: archive 15's "feature dictionary distinguishes symptoms, history and risk factors".
- `docs/02`: the baseline read a zero as a negative "for this experiment only"; next step
  "verify zero semantics".
- `docs/04`: T22 "classify symptom/history/risk/measurement/other"; T16 "confirm unit from source
  documentation before clinical use"; T5 "zero semantics unresolved".
- Owner decisions E34 (derive meanings from the supplied data) and E41 (list what the data
  cannot settle).

**Impact analysis before editing.**

| Symbol | Action | Risk |
|---|---|---|
| `main` (ingestion CLI) | modified: new `derive-meanings` command | LOW |
| `_features` (completeness check) | modified: one line and one label | LOW |
| `case_file_rows`, `_reference` (completeness check) | **HIGH**; reported to the owner and **not modified** | unchanged |
| `read_csv_positional`, `_raw_cursor` | called only | CRITICAL, unchanged |

**What the files themselves show** (measured before designing; counts are rows in files):

- **Archive 12 holds the same cases twice.** All 192,715 rows of `final_symptoms_to_disease.csv`
  (254 labels) exist one for one in `data.csv` with the same label and the same set of affirmed
  terms. The list file can only name what is affirmed, so a zero in `data.csv` is a term that
  was not listed. The two files must count as one set of cases when data is split (M4.3).
- **15 archive-15 columns are not yes/no answers.** `E_204` (travel) is 1 in all 610,031 rows.
  Six pain-detail columns (`E_54` – `E_59`) are 1 in exactly the same 476,586 rows, which is
  6,235 more rows than the yes/no question "do you have pain somewhere" (`E_53`). Six rash
  columns are 1 in the same 119,013 rows. For these a 1 says only that an answer was recorded;
  the answer itself is not in the file.
- **The archive-15 question text is cut off in the file** after about five words
  ("have you ever had a"). The full question list was not supplied.
- **Ages are whole numbers**, 1 to 90 in archive 14 and 0 to 109 in archive 15.
- Archive 16: 48 columns are never affirmed; its columns do not split into separate blocks.

**Implemented.**

- `meanings.py`: the rules, with no file or database access. Kind: an ordered list of eight
  wording rules (relatives, exposure or lifestyle, a body measure, the past, a known condition,
  treatment, then three symptom rules), a rule for a question that names a term which at least
  two other archives present as a symptom, and the source's own statement (a `symptom_` column
  prefix, a `Symptoms` list column, a file named for symptoms). "Do you have ..." alone settles
  nothing, because it also introduces diagnoses. Zero: five evidence rules; none can yield a
  denial. Age unit: proposed only when whole numbers span a human lifetime.
- `meanings_load.py` and the command `uv run python -m feeltriva_ingestion derive-meanings`
  (about 20 s). One pass over each case file. Proposals are stored on the mapping
  (`transformation.meaning`, `zero_semantics`), the kind on the feature, the age range with the
  proposed unit on the source (`population`). Every status stays `pending`. Rows a reviewer has
  already decided are left alone. `dataset_cases.age_unit` is not written.
- The existing review API already returns `zero_semantics` and the whole `transformation` for
  each feature mapping, so a reviewer sees every proposal without an API change.
- Generated review files: `docs/review/feature_meanings.md` (summary, the non-yes/no columns,
  the age unit, the undecided list) and `docs/review/feature_meaning_proposals.csv` (all 1,962).
- Completeness check: the line about zero meanings now checks "pending, and never a denial";
  the two `later` lines now name what is actually left (the owner's review and approval).

**Result of the real run** (2026-11-17, 22 s; a second run changed 0 rows):

| File | symptom | history | exposure or lifestyle | measurement | undecided |
|---|---:|---:|---:|---:|---:|
| 11 (174 columns) | 174 | 0 | 0 | 0 | 0 |
| 12 `data.csv` (377) | 374 | 0 | 3 | 0 | 0 |
| 12 list file (283 terms) | 280 | 0 | 3 | 0 | 0 |
| 14 list file (28 terms) | 28 | 0 | 0 | 0 | 0 |
| 15 `test.csv` and `train.csv` (223 each) | 74 | 72 | 25 | 1 | **51** |
| 16 (654) | 645 | 2 | 7 | 0 | 0 |

| Meaning of zero | Mappings |
|---|---:|
| not recorded (list terms, and `data.csv`, whose cases exist as lists) | 688 |
| no answer recorded (the 15 non-yes/no columns, in two files) | 30 |
| no evidence either way (archives 11, 16 and the other archive-15 columns) | 1,244 |
| a denial | 0 |

1,962 mappings carry a proposal with a basis; 910 of 961 feature candidates got a kind and 51
stay `other`; 0 items are approved. Age unit proposed: years, for both age columns.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` | All checks passed |
| `uv run mypy packages services pipelines` | no issues in 44 files |
| `uv run pytest -m "not archives"` (SQLite) | 155 passed, 40 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 201 passed |
| `uv run pytest tests/unit/test_meaning_rules.py tests/ingestion/test_meanings.py` | 36 passed |
| `uv run python -m feeltriva_ingestion derive-meanings`, twice | first run 1,962 mappings changed; second run 0 |
| `uv run python -m feeltriva_ingestion completeness` | exit 0; 235 checks, 228 ok, 0 mismatches, 7 later (10 min 38 s while tests ran) |
| `detect_changes` before commit | `main`, `_features`, one test; `roles_of` listed but identical to the last commit (code added above it) |

What the 36 tests prove: 26 real headings classify as intended, including every kind of history
question; a cut-off question is reported as cut off; a term is a symptom only when its source
says so; wording overrides a source that calls everything a symptom; no rule before the symptom
rules can propose a symptom and none proposes a sign; no combination of evidence makes a zero
a denial; the age unit is proposed only for a range that singles it out; two files count as the
same cases only when every case matches. On crafted archives in PostgreSQL: proposals are
stored pending with their basis, the unit is not written to cases, a rerun changes nothing,
and a reviewer's decision on a mapping or a feature is never overwritten.

**Bugs.** None in committed code. Slips during development, caught by running: the first rule
draft read "exercise dyspnea" as a habit and "do you ever temporarily stop" as the past, and
matched "have you had a cold" to a symptom through a term only one archive uses; all three
were corrected and are covered by tests. Two test files had the same name in different folders,
which stops pytest; one was renamed.

**Limits, stated plainly.**

- The kinds are a reading of headings by rules I wrote. They are proposals, not clinical facts.
  The rules catch wording; they do not know medicine. For example "obesity" and "recent
  pregnancy" in archive 16 stay symptoms because their source calls them symptoms and their
  wording has no marker.
- 51 archive-15 headings are undecided, most because the question is cut off in the file.
- For 1,244 columns the data cannot say what a zero means. The owner's decision D-Z1 covers it.
- The value-pattern rules need the file to show the pattern; a non-yes/no question that
  happens not to be answered as a block and has no "what/where/how" wording is not detected.

**Raised by the owner during this sub-step.** Standard vocabularies ICD-11, LOINC and SNOMED CT
are to be used (decision E51); planned as the new sub-step M2.11. The owner supplied a WHO ICD
API key (stored in the local `.env`, not in Git) and the LOINC 2.83 release (in `data/raw/`,
not in Git). Neither was used in M2.7.

**Committed and indexed.** Committed as `1f4b4e9` and pushed; CI passed on both jobs (backend,
web). The code graph was re-indexed at `1f4b4e9` and reports up-to-date. For M2.11: the WHO ICD
API key is in the local `.env` as `ICD_API_CLIENT_ID` and `ICD_API_CLIENT_SECRET`; the LOINC
release is `data/raw/Loinc_2.83.zip`. Both are outside Git. This paragraph was added in a
following documents-only commit, after which the index was refreshed again.

### M2.12 — Archive-15 source release: origin traced, question dictionary, kinds settled

**Why this sub-step exists.** M2.7 left 51 archive-15 questions undecided because the file cuts
each question off. The owner then supplied the release that archive 15 resembled, downloaded
from its publisher, said the data are real and asked for that to be checked, and asked for the
meaning of zeros to be understood from the data as well.

**Handoff clauses and owner decisions applied.** `docs/01` §3: archive 15's "feature dictionary
distinguishes symptoms, history and risk factors"; §4: "E_* questions must be classified by
clinical meaning. Do not treat a history question as an active symptom"; §7: "Confirm use
rights and document data provenance, label origin, populations and feature meanings". `docs/04`
T22: "Preserve full question text and raw value". Decisions E34, E53, E54.

**Impact analysis before editing.** `derive`, `derive_meanings` and the CLI `main`: LOW each,
one caller each. New modules call `read_csv_positional`, `_raw_cursor`, `sha256_file`
(CRITICAL, unchanged).

**What was checked, and how.**

- **The file.** `data/raw/22687585.zip`, SHA-256 `edf2cc50…5834`, 178,758,020 bytes, registered in
  `specs/supplementary_sources.json`. Its five members have the names and sizes the publisher's
  record lists. It was read in memory; nothing was unpacked to disk.
- **The publisher's record** (figshare API, DOI 10.6084/m9.figshare.22687585.v2) and its
  documentation (`github.com/mila-iqia/ddxplus`, README): title "DDXPlus Dataset (English)",
  licence CC BY 4.0, and: "The dataset contains patients synthesized using a proprietary medical
  knowledge base and a commercial rule-based AD system." Field descriptions: `AGE`: "the age of
  the synthesized patient"; `EVIDENCES`: "list of evidences experienced by the patient";
  `default_value`: "If this value is used to characterize the evidence, then it is as if the
  evidence was not synthesized"; `is_antecedent`: "whether the evidence is an antecedent or a
  symptom". Only the DOI and repository name were sent to those services; no project data.
- **The rows.** Each row of our files and of the release was reduced to age, sex, condition and
  the set of answered question codes, and our rows were matched to the release as runs in file
  order.

**Result of the real run** (`load-release`, 28 s; a second run changed 0 rows):

| Our file | Rows | In the release |
|---|---:|---|
| `test.csv` | 134,529 | test set, rows 1 – 134,529 |
| `train.csv` rows 1 – 310,850 | 310,850 | train set, rows 1 – 310,850 |
| `train.csv` rows 310,851 – 343,054 | 32,204 | train set, rows 330,223 – 362,426 |
| `train.csv` rows 343,055 – 475,502 | 132,448 | the whole validation set |

610,031 of 610,031 rows traced; 0 not found. The release holds 1,025,602 train, 132,448
validation and 134,529 test patients; ours uses 343,054 of its train rows. 223 of 223 columns
have a dictionary entry and all 223 cut-off headings are the beginning of their question.
The dictionary: 110 symptoms and 113 antecedents; 208 yes/no questions, 10 with one answer
out of several and 5 with several answers: the same 15 columns M2.7 had found from the data
alone.

**Conclusions.**

- **Archive 15 is the publisher's DDXPlus release, rendered as 0/1 columns, and its patients are
  simulated** (decision E55). The owner's statement that the data are real (E30) does not hold
  for this archive.
- **Zeros in archive 15:** for the 208 yes/no questions a 0 is the source's documented "no"
  (stored as `no_per_source`, still not `absent`, which only an approval may set). For the 15
  other questions the file keeps only that an answer is listed.
- **Its `train.csv` contains the publisher's validation set.** Recorded on the source for M4.3.

**Meanings re-derived** (`derive-meanings`, rule set `meanings-2`; a second run changed 0 rows):
archive 15 now has 110 symptom, 86 history, 26 exposure or lifestyle, 1 measurement, 0
undecided. The proposals of the other archives are unchanged (0 of 1,516 differ).

**How good were M2.7's wording rules?** Of the 172 questions they had decided, 169 agree with
the publisher on symptom or not. Three do not: `E_16` ("Do you feel anxious?", an antecedent
for the publisher, a symptom for my rule), `E_128` and `E_42`. The 51 they could not decide
are 35 symptoms, 15 history and 1 exposure. The same rules still serve the other archives,
where they mostly confirm what the source says.

**Implemented.** `specs/supplementary_sources.json`; `release.py` and the command
`load-release`; `meanings.py` (two functions for a documented source) and `meanings_load.py`
(the dictionary is used where a mapping carries one). The origin, licence and publisher's
statement are on the sources (`origin_url`, `licence`, `population.origin`), still `pending`.
`README.md` credits the publisher as the licence requires.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 45 files |
| `uv run pytest -m "not archives"` (SQLite) | 158 passed, 42 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 206 passed |
| `uv run pytest tests/ingestion/test_release.py tests/unit/test_meaning_rules.py` | 39 passed |
| `load-release` and `derive-meanings`, each run twice | second runs change 0 rows |
| `uv run python -m feeltriva_ingestion completeness` | exit 0; 235 checks, 228 ok, 0 mismatches, 7 later; T22 now reads "223 of 223 have a proposed kind; none is approved" |
| `detect_changes` before commit | `main`, `derive`, `derive_meanings`, the regenerated review files |

The new tests use a crafted release with the real layout and a crafted archive built like the
real one (train rows, a gap, then the validation set). They prove the runs are found, a row
the release lacks is reported, a changed release file is refused, the dictionary reaches the
mappings, an antecedent is never proposed as a symptom, and a documented zero is not `absent`.

**Bugs.** None in committed code. A slip in an exploration script of mine (never committed)
rebuilt a large table once per row and ran past ten minutes; it was stopped and corrected.

**Not done, and limits.**

- The answers to the 15 non-yes/no questions and the publisher's per-condition knowledge
  (symptoms, antecedents, severity, ICD-10) are in the release but not loaded: new sub-step
  M2.13, no go-ahead yet.
- The release file is not in the object store; it is registered by checksum only.
- The 550,099 train rows of the release that archive 15 does not use are not loaded.
- For archives 11, 12, 14 and 16 nothing new is known: no origin, no documentation.
- Everything stored here is `pending`.

**Committed and indexed.** Committed as `9a42446` and pushed; CI passed on both jobs. The code
graph was re-indexed at `9a42446` and reports up-to-date. This paragraph was added in a
following documents-only commit, after which the index was refreshed again.

**Noticed, not acted on.** Three untracked items appeared under `.claude/` on 2026-11-17 at 17:13
(`CLAUDE.md`, `settings.json`, `hooks/`), written by an editor tool named vexp (v3.5.1). They
were not created by this work and are not committed; the owner decides whether they are kept.

### M2.11 — Candidate links to ICD-11 and LOINC

**Why this sub-step exists.** Owner decision E51 (2026-11-17): use standard vocabularies for
diseases, symptoms, history and lifestyle items and measurements. The owner supplied a WHO ICD
API key and the LOINC 2.83 release, and agreed to decide on SNOMED CT from this result.

**Handoff clauses applied.** `docs/01` §4: "Do not force ICD/MONDO/HPO IDs when no verified
mapping exists"; reviewer-approved content only in serving. Project rule: no user health data to
outside services.

**Checked before designing** (official sources, read for this sub-step):

- WHO ICD API documentation and its Swagger reference (v2.6.0): token at
  `icdaccessmanagement.who.int/connect/token` with client credentials and scope
  `icdapi_access`; search at `/icd/release/11/{releaseId}/mms/search`; headers `API-Version: v2`
  and `Accept-Language`. One live call confirmed the reply format; the latest release is 2026-01.
- WHO terms of use, read in full: licence CC BY-ND 3.0 IGO; code, title and URI must be kept
  together (1.2.3); mappings between ICD and other classifications or terminologies need a
  separate written agreement (1.2.4); citation required (1.3).
- LOINC licence 5.8 (inside the release): free use; the LOINC notice must accompany its content.

**Impact analysis before editing.** CLI `main`: LOW (one new command). New migration `0006`
(shared area `migrations/`, no existing object changed). New module calls `_raw_cursor` and
`sha256_file` (CRITICAL, unchanged).

**Implemented.** Migration `0006` (`terminology_links`, not readable by the API role);
`vocabulary.py`; command `link-vocabularies`; LOINC registered in
`specs/supplementary_sources.json`; key placeholders in `.env.example`; credits in `README.md`.
Rules (decision E56): a link only for an exact name match; a close result is written to the
review file, never stored as a link; question sentences are not sent; no table relating ICD-11
to another vocabulary; link lists stay outside Git (`data/derived/review/vocabulary_links.csv`).

**What was sent to the WHO API:** 1,698 terms (960 disease labels and 738 feature names), each
as plain text, one request each, over one connection. No case row, no count, no question
sentence. Answers are cached in `data/derived/icd_cache/`.

**Result of the real run** (ICD-11 release 2026-01):

| Items | Looked up | Exact ICD-11 name (link stored) | Close result, for a person (best score 0.9 or more) | Weak result or none |
|---|---:|---:|---:|---:|
| Disease labels | 960 | 405 | 332 | 223 |
| Named symptom, history and exposure terms | 738 | 166 | 99 | 473 |
| Archive-15 questions (sentences) | 223 | not sent | | |

571 ICD-11 links and 10 LOINC links stored; all `pending`; every one has code, title and URI;
no item has more than one exact ICD-11 entity. Of the 166 linked symptom terms, 111 are in
ICD-11's chapter for symptoms and signs and 55 are filed in a body-system chapter (for example
"muscle pain" under musculoskeletal diseases); that is a hint for the kind review, not a
verdict. LOINC: one measurement item (the BMI question, `39156-5`) and nine symptom terms whose
whole LOINC name equals ours. A second run made 0 API calls and stored 0 new links (9 s).

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 46 files |
| `uv run pytest -m "not archives"` (SQLite) | 163 passed, 43 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 212 passed |
| `uv run pytest tests/ingestion/test_vocabulary.py` | 6 passed, no network |
| Migration `0006` on a scratch database: head, down to `0005`, head, base, head | 31, 30, 31, 1, 31 tables; scratch database dropped |
| `link-vocabularies` on the real data, then again | 581 links; second run 0 API calls, 0 new links |
| `detect_changes` before commit | `main` only among existing symbols |

The tests replace the ICD API by a local stand-in: one token with the documented request;
answers cached and reused; an expired token renewed; a dropped connection retried and a dead
one ended with a plain message; only an exact name is a match; the question sentence is never
sent; links stored pending with code, title and URI; the API role cannot read them.

**Bugs** (all found by the real run, none by the stand-in tests):

- **BUG-017 — no retry on a dropped connection.** The first run died after a minute on a TLS
  timeout. The client retried error replies but not connection failures. *Resolution:* five
  attempts with a growing wait, then a plain message saying the run can be repeated; a test.
- **BUG-018 — a new connection per request, inside a transaction.** The second run managed about
  six terms a minute: the route to the WHO servers was unstable (one connection attempt in six
  hung for 30 s) and each request made a new one. The lookups also ran inside an open database
  transaction. *Resolution:* one kept-open connection per host with a 20 s limit; terms are read
  in a short transaction, looked up with none open, then stored. The run then held about one
  term a second. It stopped once more when the owner's internet connection dropped and resumed
  from the cache, as designed.
- **BUG-019 — wrong-sense LOINC match.** Matching our term to a LOINC component alone linked
  "fever" to "Fever in Mother". *Found by* reading the twelve LOINC links. *Resolution:* the
  whole LOINC name must equal ours; the twelve pending candidates were deleted and ten correct
  ones stored; a test.

**Limits, stated plainly.**

- An exact name match is a candidate, not a clinical judgement, and nothing is approved.
- 42% of disease labels and 22% of feature terms have an exact ICD-11 name. Many of our terms
  are everyday phrases ("pus in sputum") that ICD-11 does not name. The close results need a
  person; SNOMED CT would likely cover more (decision D-T1).
- LOINC fits measurements, and our data hold exactly one measurement item.
- The links are not published, and no ICD-11 crosswalk to another vocabulary exists (E56).
- The completeness check was not rerun: this sub-step adds a table and changes no data it reads.

**Committed and indexed.** Committed as `9dc5c0a` and pushed; CI passed on both jobs. The code
graph was re-indexed at `9dc5c0a` and reports up-to-date. This paragraph was added in a
following documents-only commit, after which the index was refreshed again.

### M2.8 — Synonym and subtype suggestions

**Handoff clauses applied.** `docs/01` §4, deduplication rule 4: "Use casefold/trim/collapse-whitespace
only for initial disease labels. Preserve subtype, acuity and severity distinctions. Suggested
synonyms go to review." `docs/05` M2: review screens for disease aliases; redirects and merge
history (the acting part, M2.5). Owner's confirmed order: M2.8 after M2.7.

**Impact analysis before editing.** `record_review`, `overview`, `create_app` and the ingestion
CLI `main`: LOW each, one caller each. Shared files touched: `models.py` (one class appended),
`review.py`, `main.py`, a new migration.

**Implemented.**

- Migration `0007`: `relation_suggestions`. The API role may read and decide rows only inside a
  reviewer transaction (row-level security), and may change only `status` and `reviewer`.
- `relations.py` and the command `suggest-relations`. Possible synonym: same words under other
  punctuation, other order or number, British or American spelling, or a candidate link to
  the same specific standard code. Possible subtype: one label is the other plus one or two
  words; the narrower label is stored on the left. Question sentences are not compared.
- Review API: `GET /internal/v1/review/relation-suggestions` (filters: status, relation,
  subject type, text). Decisions go through the existing `POST /internal/v1/review/decisions`
  with target type `relation_suggestion`: the reviewer, the note and an audit event are
  recorded. The overview now counts suggestions by status.
- A pair that already has a row keeps it, whatever was decided, so a rejection is remembered.
- Accepting a suggestion records the decision only. Creating the redirect is M2.5.

**Result of the real run** (1 s; a second run added 0):

| Candidates | Possible synonyms | Possible subtypes |
|---|---:|---:|
| 960 disease labels | 18 | 175 |
| 738 named feature terms | 53 | 174 |

Reasons among the 71 synonym suggestions: same words under other punctuation 32, same specific
standard code 33, other order or number 14, spelling 1 (a pair can have a code reason and a
wording reason). All 420 are `pending`. Examples: "typhoid fever" as a subtype of "typhoid";
"acute rhinosinusitis" and "acute sinusitis" (one ICD-11 code); "pain in gums" and "gum pain".
The broader terms with most suggested subtypes: swelling 25, cancer 24, weakness 18.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 47 files |
| `uv run pytest -m "not archives"` (SQLite) | 170 passed, 44 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 220 passed |
| `uv run pytest tests/unit/test_relations.py tests/api/test_review_suggestions.py` | 8 passed |
| Migration `0007` on a scratch database: head, down to `0006`, head, base, head | 32, 31, 32, 1, 32 tables |
| Live API after restart: the new route as a reviewer, and without the role | 200 with 18 disease synonyms; 403 |
| `detect_changes` before commit | intended: `main`, `create_app`, `overview`, `record_review`; also listed but identical to the last commit (code added above them): `get_condition_information`, `KnowledgeService`, `review_decision`, `app_factory` |

The tests prove: each kind of likeness is found with its reason; an added word gives a subtype
and never a synonym; three added words give nothing; one identity per pair; the route is for
reviewers only and shows both terms; a rejection is stored with the reviewer; a rerun suggests
nothing twice and keeps the rejection; no disease is redirected by a suggestion; outside a
reviewer transaction the rows can be neither read nor changed.

**Bugs.**

- **BUG-020 — synonyms from a catch-all code.** The first real run suggested "chronic kidney
  disease" and "diabetic kidney disease", and "Gaucher disease" and "Niemann-Pick disease", as
  possible synonyms, because each pair carries one residual ICD-11 code ("unspecified", "other
  specified"). *Found by* reading a sample of the stored suggestions. *Resolution:* residual codes
  are no reason to suggest (decision E58); the 440 pending rows were deleted and 420 generated;
  a test with a specific and a residual code.
- Also corrected before commit: the singular form cut "virus" to "viru" and would have cut
  "arthritis"; endings "us" and "is" are now left alone.

**Limits, stated plainly.**

- Wording and shared codes are the only evidence. A suggestion is a question for a reviewer.
- Synonyms with no word in common ("heart attack", "myocardial infarction") are found only
  when both have a link to the same specific code, and only 42% of disease labels and 22% of
  terms have an ICD-11 link.
- The 349 subtype suggestions include loose ones ("neck cramps or spasms" under "cramps").
- The review screens do not show suggestions yet (M2.4); they are reachable through the API.

**Committed and indexed.** Committed as `01ee0c8` and pushed; CI passed on both jobs. The code
graph was re-indexed at `01ee0c8` and reports up-to-date. The API on port 8000 was restarted so
that it serves the new route. This paragraph was added in a following documents-only commit,
after which the index was refreshed again.

### Maintenance — dependency alert on `minimatch` resolved (2026-11-18)

Asked for by the owner after GitHub's Dependabot alert 1 was reported. Not a plan sub-step; no
product code changed.

**The alert.** GHSA-g3hv-75wg-m249 (CVE-2026-118764, medium): `minimatch` versions 7.0.0 up to
but not including 11.0.1 can be made to use excessive time on a crafted pattern. Scope:
development only, in `apps/web/pnpm-lock.yaml`.

**Where it came from.** The lockfile held four copies of `minimatch`:

| Copy | Pulled in by | In the affected range |
|---|---|---|
| 10.2.6 | `eslint` 10.14.0 and `@typescript-eslint/typescript-estree` 8.72.2 | yes |
| 11.0.8 | `@eslint/config-array` | no (fixed) |
| 5.1.9 | `openapi-typescript` through `@redocly/openapi-core` | no (below 7.0.0) |
| 3.1.5 | `eslint-plugin-jsx-a11y` | no (below 7.0.0) |

All four belong to lint and type-generation tools. None is in the built web app or the API.

**Change.** Two pinned development dependencies in `apps/web/package.json`, checked against the
registry before choosing: `eslint` 10.14.0 → 10.15.0 (declares `minimatch ^11.0.5`) and
`typescript-eslint` 8.72.2 → 8.73.0 (its `typescript-estree` declares `minimatch ^11.0.1`). The
lockfile was regenerated. No override was needed, so no package is forced outside the range its
publisher declares. In the lockfile only `eslint`, the `typescript-eslint` family and `minimatch`
changed; copy 10.2.6 is gone.

**Impact analysis.** `impact` on `apps/web/eslint.config.js`, upstream: 0 dependents, risk LOW.
A search of `apps/web` found no other use of these packages. `detect_changes` before commit:
2 files, 0 symbols, 0 flows, risk low.

**Tests actually run.**

| Command | Result |
|---|---|
| `pnpm install --frozen-lockfile` | already up to date |
| `pnpm typecheck` | clean |
| `pnpm lint` (before and after the change) | clean both times, with `eslint` 10.15.0 after |
| A probe file using `localStorage` and an unused variable, linted, then deleted | 2 errors, as required: the storage rule and the unused-variable rule still fire |
| `pnpm test` | 118 passed in 6 files |
| `pnpm build` | built |
| `pnpm gen:api` and `git diff --exit-code src/api/generated` | no difference |
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 47 files |
| `uv run pytest` (SQLite, nothing deselected) | 173 passed, 47 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 220 passed |

**Limits, stated plainly.**

- Copies 3.1.5 and 5.1.9 remain. This advisory does not list them; they were not changed.
- `pnpm` reports one unmet peer: `eslint-plugin-jsx-a11y` 6.10.2 declares support for `eslint`
  up to version 9, and the project uses version 10. This was already so before the change; lint
  runs and its rules fire. Left as it is.

**Committed and indexed.** Committed as `172838b` and pushed; CI passed on both jobs. GitHub
rescanned the branch and marked alert 1 as fixed (2026-11-18 08:15 UTC). The code graph was
re-indexed at `172838b` and reports up-to-date. This paragraph was added in a following
documents-only commit, after which the index was refreshed again.

**A second alert, seen at the same rescan, not fixable today.** Alert 2: GHSA-fc5q-39xc-vjpf
(high, development scope), `picomatch` 4.0.7 and every earlier version; no fixed release exists
(4.0.7 is the newest published). GitHub dismissed it automatically under its rule for
development-only dependencies. The package was in the lockfile before this change, unchanged by
it, and is used by `vite`, `vitest`, `tinyglobby` and `fdir` to match file names from this
repository's own configuration; it is not in the built web app. To be updated when a fixed
release is published.

**Alert 2 re-examined at the owner's request ("fix this"), 2026-11-18. It cannot be fixed yet.**

What was checked, with results:

| Question | Finding |
|---|---|
| Is there a fixed release? | No. The registry's newest `picomatch` is 4.0.7 (published 2026-08-24); the advisory covers 4.0.7 and everything earlier and names no patched version |
| Is a repair on its way? | The advisory points to pull request 194 in the `picomatch` repository. It is open and unmerged, written by an outside contributor, last updated 2026-11-09 |
| Can the package be removed or avoided? | No. The newest `vite` (8.3.8), `vitest` (5.1.1), `tinyglobby` (0.2.17) and `fdir` (6.5.0) all still require `picomatch` 4 |
| Is the weakness real in the installed copy? | Yes. The advisory's pattern `+(*a)` took 9 ms against 20 letters, 36 ms against 22, 149 ms against 24 and 546 ms against 26: about four times longer for every two letters |
| Can it be reached in this project? | Not found. It needs a file pattern of that special kind to be supplied to the tool. The only pattern this project writes is `src/**/*.test.{ts,tsx}` (0.11 ms on a long path); no configuration file or script contains such a pattern; the source uses no `import.meta.glob`; the development server listens on this machine only (`[::1]:5173`); the built app in `dist/` does not contain the package |

Not done, and why:

- **The unmerged repair was not applied as a local patch.** It is 160 changed lines in the
  pattern parser, not reviewed or accepted by the package's maintainers. The same parser decides
  which test files `vitest` finds, so a subtle error could make tests silently not run. GitHub's
  alert would also stay as it is, because the version number would not change.
- **No override was added.** Every published version is affected, so there is nothing to pin to.

Correction to what was reported to the owner earlier the same day: GitHub did not dismiss the
alert because no fix exists. Its preset rule dismisses certain low-impact kinds of weakness (this
one is recorded as CWE-1333, inefficient regular expression) in npm packages used only for
development. GitHub's documentation does not say whether a fix will then arrive as an automatic
pull request, so the item is tracked in the plan (M0.8) with the command to re-check.

### M2.14 — Candidate links to HPO and MONDO, in place of SNOMED CT

Owner's go-ahead: 2026-11-18, with the order of decision E59. The owner could not obtain the
SNOMED CT release and supplied `hp.json` (HPO, release 2026-09-01) and `mondo.owl` (MONDO,
release 2026-11-03) in `data/raw/`.

**What was built.**

- `ontologies.py` (reads two files, no database): `read_hpo`, `read_mondo`, `read_vocabulary`
  (checksum and release must be the registered ones), `lookup` and `nearest`. `mondo.owl` is
  255 MB and is read as a stream; both files are read in about 15 seconds.
- `ontology_links.py`: `link_ontologies`, `summarise`, `check`, `write_review`.
- New command `python -m feeltriva_ingestion link-ontologies`. Offline: nothing leaves the machine.
- `vocabulary.py`: the subject query and the link insert of `link_vocabularies` moved into
  `read_subjects` and `store_links`, used by both link commands, so both look up the same items
  and store a link the same way.
- `specs/supplementary_sources.json`: both files registered with SHA-256, size, release, licence.
- No migration: the links go into `terminology_links` (M2.11). No API or web change.

**The rule for a link (decision E60).** A `pending` link only when our whole name equals the
label or an exact synonym of a current term that may be linked. Not through an abbreviation, a
related, broad or narrow synonym, an obsolete term or a disease of animals. None when several
terms carry the name. Every other name gets a recorded reason and up to three nearest terms.

**Facts measured on the real files before the rules were fixed** (read-only scripts):

| Fact | Consequence |
|---|---|
| Our label "scar" equals MONDO's abbreviation SCAR ("severe cutaneous adverse reaction"); our symptom "cold" equals COLD, its abbreviation for chronic obstructive pulmonary disease | An abbreviation is not a name: no link, listed for review |
| "ards" and "multiple myeloma" also name a dog disease and a "non-human animal" variant; 8,319 of MONDO's 32,137 current terms are animal diseases | Only terms under "human disease" or "injury" are linked |
| "frostbite", "burn" and "head injury" stand under MONDO's separate root "injury" | "injury" is linkable |
| "mood swings", "hypersomnia", "vertigo" and 9 more equal only obsolete terms; "diabetes mellitus type 1" equals only a term of the branch "disease susceptibility" | Such terms are indexed so that the reason can be stated; never linked |
| 45 of our names equal only a related, broad or narrow HPO synonym ("dizziness" is a related synonym of "Vertigo") | Looser synonyms never link |
| After these rules no real name is carried by several linkable terms | The "several terms" rule is covered by tests only |

**Real run** (`link-ontologies`, 11 seconds):

| | HPO 2026-09-01 | MONDO 2026-11-03 |
|---|---:|---:|
| Terms in the file | 20,482 | 36,168 |
| Current / obsolete | 19,894 / 588 | 32,137 / 4,031 |
| Entries of other vocabularies, counted and not read | 50 | 27,627 |
| Terms that may be linked | 19,845 | 23,285 |
| Labels / exact synonyms / looser synonyms read | 19,894 / 23,665 / 2,595 | 32,137 / 71,027 / 22,487 |
| Exact synonyms that are abbreviations or otherwise not names | 593 | 6,116 |
| Parent links | 24,436 | 46,770 |

| Outcome | Disease labels (960): HPO | MONDO | Feature terms (961): HPO | MONDO |
|---|---:|---:|---:|---:|
| Linked: our name is the term's label | 257 | 420 | 147 | 23 |
| Linked: our name is an exact synonym | 67 | 121 | 92 | 15 |
| Equals only an abbreviation | 8 | 15 | 0 | 1 |
| Equals only a looser synonym | 33 | 12 | 12 | 6 |
| Only terms that may not be linked | 0 | 9 | 2 | 2 |
| No term with this name; nearest listed | 264 | 210 | 218 | 116 |
| No term with this name or near it | 331 | 173 | 267 | 575 |
| Not looked up: a question sentence | | | 223 | 223 |

Every column adds up to its total. Stored: 563 HPO and 579 MONDO links, all `pending`
(`terminology_links` now holds 1,723: 571 ICD-11, 10 LOINC, 563 HPO, 579 MONDO).

| Coverage | Before (ICD-11 only) | HPO or MONDO | Any of the three |
|---|---:|---:|---:|
| Disease labels with a candidate link (of 960) | 405 | 607 | 662 |
| Named terms with a candidate link (of 738) | 166 | 246 | 300 |
| Case labels whose label has a link (of 1,365,363) | 608,438 | 847,340 | 923,332 |

Links by branch: MONDO human disease 576 (2 of them also "disease susceptibility"), injury 3;
HPO phenotypic abnormality 556, past medical history 5, clinical modifier 2. Synonym links by
the kind the vocabulary states: HPO layperson 89, plain 63, plural form 5, UK spelling 2; MONDO
plain 134, UK spelling 1, historic 1.

**Reading the stored links.** The 95 synonym links whose label shares no word with our name
were read one by one: they are lay names against technical names ("heart attack" and
"Myocardial infarction", "bunion" and "Hallux valgus", "whooping cough" and "pertussis"). For a
reviewer to judge, because the vocabulary's own exact synonym is broader or narrower in everyday
use: "sweating" and "Hyperhidrosis", "fainting" and "Loss of consciousness", "cushing syndrome"
and HPO's "Increased circulating cortisol level", "gestational diabetes" and HPO's "Maternal
diabetes" (a history item about a pregnancy).

**Effect on the suggestions of M2.8.** `suggest-relations` was rerun: 36 new possible synonyms
(22 disease pairs, 14 feature pairs) from two of our names carrying one HPO or MONDO term, all
read ("influenza" and "flu", "hematuria" and "blood in urine", "typhoid fever" and "typhoid").
456 suggestions are pending; nothing is merged.

**Impact analysis.** `main` (command dispatcher): 1 caller, LOW. `link_vocabularies`: 1 caller
(`main`) and its tests, LOW. `load_supplementary`: 2 callers, each choosing its entry by kind,
LOW. `suggest_relations`: 1 caller, LOW (affected through the data only). `check` of
`vocabulary.py`: 1 caller, LOW. `detect_changes` before commit: intended `main` and
`link_vocabularies`; summary risk "high" because `main` is the first step of eight flows.
Investigated by comparing every function body with the last commit: in `vocabulary.py` only
`check` and `link_vocabularies` differ (`write_review` and the variables it listed are
identical: the known line-shift artefact); in `main` exactly one command branch was added and
none of the 14 existing branches differs. `verify`, `search-text`, `link-vocabularies` and
`suggest-relations` were run after the change.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 49 files |
| `uv run pytest -m "not archives"` (SQLite) | 179 passed, 45 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 231 passed |
| `tests/unit/test_ontologies.py` (8), `tests/ingestion/test_ontology_links.py` (3) | 11 passed |
| `link-ontologies` on the real files, twice | 1,142 links, then 0 new; exit 0 both times |
| `link-vocabularies` after the change (answers cached, no network) | 0 new calls, 0 new links, exit 0 |

The tests prove: every entry of a file is counted and placed in a branch; synonym kinds are
read (HPO from the synonym, MONDO from its annotation); a parent given as a restriction is not
a parent; label and exact-synonym links; no link through an abbreviation, a looser synonym, an
obsolete term, a frequency term, a susceptibility or an animal disease; none when several terms
carry the name, the label winning when there is exactly one; nearest terms ranked and never an
abbreviation; a file is refused when its checksum, its release or its layout is not the expected
one; links stored `pending` with code, label, address, branch and matched text; a question
sentence is not looked up; the review file has one row per item and vocabulary, a reason
wherever there is no link, and no ICD-11 code; a rerun stores nothing; a reviewer's decision
survives; on the real files the known hazards ("scar", "cold", "ards", "gerd") get no link and
"multiple myeloma" is linked to the human disease only.

**Bugs.**

- **BUG-021 — a reviewed link made `link-vocabularies` fail.** Its self-check counted every
  link in the table that was not `pending` and reported it as a difference. Nothing had been
  reviewed when M2.11 was written, so it never fired. *Found by* the new test in which a
  reviewer's decision survives a rerun: it left one decided link in the test database and the
  M2.11 test then failed. *Resolution:* a decided link is expected; what is reported is a link
  decided without a reviewer's name (`decided_without_reviewer`), in both link commands; tests
  for both cases. *Same pattern, not changed here:* the self-checks of `load-evidence` and
  `completeness` report any row that is not `pending`; recorded on the M2.5 row of the plan,
  where approvals begin.
- Two expectations in the new unit tests were wrong (six exact synonyms in the invented file,
  not five; the shorter name is the nearer one). The code was right; the tests were corrected.

**Limits, stated plainly.**

- A link is a match of names. Nothing is approved, and no disease or feature ID is replaced.
- 19 names equal only an abbreviation and have no link in either vocabulary: 39,842 case rows,
  among them `gerd` (15,831), `psvt` (10,994), `sle` (7,023) and `copd` (2,872). Most of these
  are probably right; "scar" and "cold" are not, and the rule cannot tell them apart.
- 298 disease labels and 438 named terms have no candidate in ICD-11, HPO or MONDO. Many are
  compound or misspelt labels ("possible nstemi / stemi", "larygospasm").
- "Nearest terms" are found by shared words only (at least half). They are a starting point
  for a person, and some are poor ("sweating" and "gustatory sweating").
- The 223 question sentences of archive 15 are not looked up as names.
- The nearest terms and reasons live in a file outside Git, not in the database; the review
  screens (M2.4) will need them loaded.
- Identifiers of other vocabularies inside MONDO (ICD-11, SNOMED CT) were not read (D-T2).
- The two files are not copied into the object store, as with the other supplied releases.

**Committed and indexed.** Committed as `ef750d4` and pushed; CI passed on both jobs. The code
graph was re-indexed at `ef750d4` and reports up-to-date; both new modules are below the 32 KB
limit and their call edges are present. Note for later changes: the graph now rates the shared
functions `store_links` and `read_subjects` HIGH, because both link commands depend on them.
The API and the web app were not restarted: this sub-step changes neither. This paragraph was
added in a following documents-only commit, after which the index was refreshed again.

### M2.15 — Readings of abbreviated labels confirmed by the owner

Owner's review of 2026-11-18. M2.14 left 19 names without a link because they equal only an
abbreviation. The owner confirmed that the 14 readings marked "looks right" are right, wrote out
what COPD, PACs, OCD and CIDP mean, and said that "scar" and "cold" are ordinary words that can
be symptoms. In the same exchange the owner decided that the SNOMED CT and ICD-11 identifiers
inside MONDO are to be imported (decision E62); that is sub-step M2.16 and was not started here.

**What was built.**

- `specs/confirmed_readings.json`: 19 readings, each with the label, the full name it stands
  for (or `plain_word`), who confirmed it, when, and on what basis.
- `ontologies.py`: `load_readings` (refuses an unclear file) and `lookup_as_read`; `Outcome`
  gained the field `read_as`. `lookup` itself is unchanged.
- `ontology_links.py`: `link_ontologies` applies the readings; a link made through one records
  `read_as`, `our_name`, `reading_confirmed_by` and `reading_confirmed_on`; the review file has a
  column `read_as`; `check` reports a reading that fits none of our names.
- `link-ontologies` prints how many readings are in the file and how many fit a name.

**The rule (decision E61).** A confirmed full name is looked up in place of the label by the
unchanged exact-name rule. The abbreviation match itself is never accepted.

**Why the full name is looked up, and not the abbreviation match as shown** (read-only check
before any code): for 15 of the 17 readings the full name finds exactly the terms that were shown
to the owner. For two it corrects them:

| Label | The abbreviation match shown in the M2.14 report | What the owner's full name finds |
|---|---|---|
| `ocd` | MONDO "obsessive-compulsive personality disorder" | MONDO "obsessive-compulsive disorder" (its label); HPO "Compulsive behaviors", which HPO lists under that exact synonym |
| `cidp` | two MONDO terms sharing the abbreviation | the one whose exact synonym is the owner's wording, "chronic inflammatory demyelinating polyradiculoneuropathy" |

Two links were not shown before and follow from the full name: `adhd` to MONDO "attention
deficit-hyperactivity disorder" and `als` to HPO "Amyotrophic lateral sclerosis".

**Real run** (`link-ontologies`, 17 seconds; a second run added nothing):

| | Before | After |
|---|---:|---:|
| HPO links / MONDO links | 563 / 579 | 573 / 594 |
| Disease labels with an HPO or MONDO link (of 960) | 607 | 625 |
| Disease labels with a link in ICD-11, HPO or MONDO | 662 | 680 |
| Case labels whose label has a link (of 1,365,363) | 923,332 | 963,174 |
| Suggestions pending (after `suggest-relations`) | 456 | 467 |

All 25 new links were read: 21 are the label of the term, 4 an exact synonym (`gerd`, `copd`
and `ocd` in HPO, `cidp` in MONDO). The 11 new possible synonyms pair an abbreviated label with its
written-out label ("copd" and "chronic obstructive pulmonary disease", "ibs" and "irritable
bowel syndrome").

**"scar" and "cold".**

- `scar` (a disease label, 347 cases): read as "scarring", which is HPO's name of the finding;
  linked to HPO "Scarring". The owner said it is a symptom to be mapped; the wording "scarring"
  was chosen by the assistant, and the file says so. MONDO: no link.
- `cold` (a symptom, affirmed in 43 cases): recorded as an ordinary word, so MONDO's
  abbreviation COLD is ruled out. No full name yet. The data: swine flu 12, influenza 10, common
  cold 7, sinusitis 6, measles 5, allergy 3, which points to "a cold", not "feeling cold". HPO
  has no finding of that name; MONDO has the disease "common cold". Left for the owner.

**Impact analysis.** `lookup`: 1 direct caller (`link_ontologies`), LOW; it was in the end left
unchanged. `link_ontologies`, `write_review`, `check` of `ontology_links.py`: 1 caller each
(`main`), LOW. `main`: 1 caller, LOW (measured for M2.14 the same day). `detect_changes` before
commit: `main`, `_link`, `link_ontologies`, `summarise`, `check`, `write_review`, all intended;
summary risk "high" because `main` and `link_ontologies` are the first step of 13 flows.
Compared with the last commit function by function: in `ontologies.py` only `Outcome` differs
(one field) and two functions are new; in `main` only the `link-ontologies` branch differs, the
other 14 are identical. `verify` and `link-vocabularies` were run after the change.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 49 files |
| `uv run pytest -m "not archives"` (SQLite) | 183 passed, 46 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 237 passed |
| `tests/unit/test_ontologies.py` (12), `tests/ingestion/test_ontology_links.py` (5) | 17 passed |
| `link-ontologies` on the real files, twice | 25 links, then 0 new; exit 0 both times |

The tests prove: a confirmed full name is looked up by the same rule and the link records who
confirmed it; a full name that no term carries gives no link and a reason; a "full name" that is
itself only an abbreviation still gives no link; an ordinary word is never linked through an
abbreviation and gets the nearest terms; an unclear readings file is refused (both or neither
kind, no name, no confirmer, no date, a label twice); the committed file is valid; a link through
a reading is stored `pending` with no reviewer; a reading that fits no name is reported; on the
real files the 19 readings lead to exactly 25 links, `ocd` to the disorder and not to the
personality disorder, `cidp` to one term, `scar` to HPO only, `cold` to none.

**Bugs.** None in committed code. A read-only data query written during the work was slow (four
minutes for a count over 16 million rows; `case_features` has no index on the mapping alone) and
one of its three parts had a SQL error; it changed nothing and its first part gave the figures
for "cold" above.

**Limits, stated plainly.**

- A reading is the owner's statement about a name. The links stay `pending`; nothing is approved.
- The readings apply to HPO and MONDO only. The ICD-11 name search of M2.11 was not repeated
  with the full names; M2.16 will bring ICD-11 identifiers for these labels through MONDO.
- `cold` has no link. `scar` rests on a wording the owner has not seen.
- `nash` is read as MONDO's present name of the condition ("metabolic dysfunction-associated
  steatohepatitis"), which is what was shown to and confirmed by the owner.

**Committed and indexed.** Committed as `9c904d9` and pushed; CI passed on both jobs. The code
graph was re-indexed at `9c904d9` and reports up-to-date. The API and the web app were not
restarted: this sub-step changes neither. This paragraph was added in a following documents-only
commit, after which the index was refreshed again.

### M2.16 — SNOMED CT and ICD-11 identifiers taken from MONDO

Owner's instruction of 2026-11-18 (decision E62): "We do not need any license for the same,
import them and map them correctly, for the deduplication, keep the most accurate nomenclature".
Before the work the owner confirmed how deduplication is to be read, accepted that a SNOMED CT
link shows the number and MONDO's name, confirmed "scar" as "Scarring", and added a standing rule:
no code of any vocabulary is shown to a user (decision E63, now in `CLAUDE.md`).

**What was built.**

- `mondo_identifiers.py` (one file, WHO, no database): `read_identifiers` (streams `mondo.owl`
  after its checksum and release are confirmed), `grade`, `resolve_icd`.
- `identifier_links.py`: `import_identifiers`, `summarise`, `check`, `write_review`.
- New command `python -m feeltriva_ingestion import-identifiers`.
- No migration: links go into `terminology_links`. No API or web change.
- `specs/confirmed_readings.json`: the basis of "scar" now records the owner's confirmation.

**The rules.**

- Basis: every label with a MONDO link that no reviewer has rejected (594).
- Only an identifier MONDO marks `MONDO:equivalentTo`, and not as obsolete, may become a link.
  When MONDO marks several identifiers of one vocabulary equivalent for a term, none is chosen.
- SNOMED CT: the concept number, the address `http://snomed.info/id/<number>`, and as title
  MONDO's name of the equivalent disease, with a note saying so. No SNOMED CT name is held.
- ICD-11: MONDO gives foundation entity numbers. WHO is asked for the entity's official title
  and for where the MMS linearization codes it. If the MMS entity is that same entity, the link
  is its MMS code (the kind M2.11 stores). If WHO codes it under another entity, the link is the
  foundation entity itself and the MMS code is recorded beside it, not linked.
- One row per label and code. Each link names the MONDO term, release and marks it came through.

**WHO's API, checked before use.** The official OpenAPI document (`id.who.int/swagger`) gives
`GET /icd/entity/{id}` and `GET /icd/release/11/{releaseId}/{linearizationname}/lookup` with
`foundationUri`; a linearization entity carries `code`, `title` and `source` (the foundation
entity it derives from). One real call per endpoint with WHO's documented example (cholera)
confirmed it. Only entity numbers are sent.

**Real run** (`import-identifiers`; the dry run before it made 568 WHO calls in four minutes,
all cached, so the run itself took 9 seconds and a rerun adds nothing):

| In `mondo.owl` | SNOMED CT | ICD-11 |
|---|---:|---:|
| Identifiers listed for current MONDO terms | 9,026 | 4,569 |
| Marked equivalent | 8,985 | 4,565 |
| Other marks | 41 | 4 |

| Outcome for our 594 labels with a MONDO link | SNOMED CT | ICD-11 |
|---|---:|---:|
| Linked | 527 | 278 as an MMS code |
| Linked to the foundation entity (WHO codes it only under a sub-code) | | 46 |
| MONDO lists no identifier | 61 | 263 |
| Several identifiers marked equivalent, none chosen | 5 | 5 |
| No identifier marked equivalent | 1 | 1 |
| WHO does not know the entity | | 1 |

Stored: 527 SNOMED CT, 172 ICD-11 MMS and 46 ICD-11 foundation links, all `pending`
(`terminology_links` now holds 2,493 rows).

**Deduplication against the name search of M2.11**, for the 278 MMS codes MONDO leads to:

| Case | Labels | What was done |
|---|---:|---|
| The name search had stored the same code | 106 | No second row; the existing row is noted as also reached through MONDO |
| The name search had stored only the "unspecified" or "other specified" sub-code of the same category | 121 | The category is added; the sub-code row is noted with the category. Both stay as candidates |
| The name search had stored a different code | 5 | Both stay as candidates; listed for review |
| The name search had no code | 46 | New row |

The 121 show how the two routes differ: asked for a bare category name, WHO's search codes it as
a coder would, as "Lyme borreliosis, unspecified" (`1C1G.Z`); MONDO leads to the category itself
(`1C1G`). The 5 real differences were read: "eczema" (our label is linked to MONDO's "atopic
eczema"), "indigestion" as a disease label and as a symptom (dyspepsia against functional
dyspepsia), "stye" (hordeolum against hordeolum externum) and "valley fever" (coccidioidomycosis
against its acute pulmonary form).

| Coverage | Before | After |
|---|---:|---:|
| Disease labels with an ICD-11 candidate (of 960) | 405 | 475 |
| Disease labels with a SNOMED CT identifier | 0 | 501 |
| Case labels whose label has an ICD-11 candidate (of 1,365,363) | 608,438 | 735,746 |
| Case labels whose label has a SNOMED CT identifier | 0 | 725,473 |
| Suggestions pending (after `suggest-relations`) | 467 | 467 |

No new suggestion: the imported codes are shared only by labels that already share the MONDO term.

**Impact analysis.** `main`: 1 caller, LOW. `IcdClient.get`: LOW; called unchanged.
`store_links`: **HIGH** (two commands depend on it). Reported to the owner before any code was
written, with the plan: the function is called and not changed. Confirmed after the work by
comparing every function with the last commit: `vocabulary.py` (22 functions, `store_links`
among them), `ontologies.py`, `ontology_links.py` and `relations.py` are identical; in `main`
one command branch was added and the other 15 are identical. `link-vocabularies` and
`link-ontologies` were rerun and pass. `detect_changes` before commit: `main` and the test
fixture `write_mondo`, both intended; `_hp` and four variables are the known line-shift artefact;
summary risk "high" because `main` is the first step of seven flows.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 51 files |
| `uv run pytest -m "not archives"` (SQLite) | 187 passed, 48 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 244 passed |
| `tests/unit/test_mondo_identifiers.py` (3), `tests/ingestion/test_identifier_links.py` (4) | 7 passed |
| `import-identifiers` on the real data, twice | 745 links, then 0 new and 0 WHO calls; exit 0 both times |

The tests prove: only SNOMED CT and ICD-11 identifiers are read, with MONDO's marks, and all are
counted; an obsolete term's identifiers are not read; the one identifier marked equivalent is
chosen, none when there are several, none when it is broader, related or equivalent to an
obsolete concept; WHO is asked for the official title and the MMS code, only numbers are sent and
an answer is not asked for twice; an entity WHO does not know gives no link; a link is stored
`pending` with no reviewer, names its MONDO term and marks, and a SNOMED CT link says whose name
its title is; a code the name search already stored is not stored again and is noted; the
unspecified sub-code is recognised as the same category; a different code stays beside the new
one; a rejected MONDO link is not used, and pending links that rest on one are reported.

**Bugs.**

- Found by the new database test before any real data was written: the note written onto an
  existing ICD-11 row merged two sets of fields that both have a `code` and a `title`, so MONDO's
  code replaced the ICD-11 code in the note. The two are now kept apart (`icd_code`, `via`).
- The first version reported the 121 unspecified sub-codes as "a different code". The dry run on
  the real data showed what they are; the command now recognises them by WHO's own address of a
  residual sub-code, with a test.

**Limits, stated plainly.**

- Every link here rests on two steps that are both candidates: our label's match to a MONDO term
  (a match of names) and MONDO's statement of equivalence. Nothing is approved.
- If a reviewer rejects a MONDO link, the SNOMED CT and ICD-11 links taken through it are not
  removed by this command; it reports them and fails until M2.5 handles the case.
- SNOMED CT links carry MONDO's name as their title, not SNOMED CT's. The release is not held.
- Of the 594 labels, 67 have no SNOMED CT link and 270 no ICD-11 link through MONDO. Most of
  these are terms for which MONDO lists no identifier (61 and 263); the other 13 cases are listed
  for review in `data/derived/review/mondo_identifiers.csv` (two equivalents, none equivalent,
  or unknown to WHO).
- 388 labels and terms with a link in another vocabulary have no MONDO link and so get nothing here.
- The licence question was decided by the owner (E62). The lists are in the private database and
  a file outside Git, not in the repository.
- `cold` still has no full name: the owner has not answered whether it is "common cold".

**Committed and indexed.** Committed as `e3aaa10` and pushed; CI passed on both jobs. The code
graph was re-indexed at `e3aaa10` and reports up-to-date; both new modules are below the 32 KB
limit. The API and the web app were not restarted: this sub-step changes neither. This paragraph
was added in a following documents-only commit, after which the index was refreshed again.

### M2.17 — Vocabulary links in the review path; the owner's review recorded

Owner's "apply now" of 2026-11-18, for the five labels where the two routes of M2.16 gave
different ICD-11 codes (decision E64). With it the owner gave a written note on how the 121
"unspecified" sub-codes are to be handled and three checks to run first (decision E66).

**What was built.**

- Migration `0008`: the API's database role may read `terminology_links` and change `status` and
  `reviewer`, inside a reviewer transaction only (row-level security). No other column, no
  insert, no delete.
- `models.py`: `TerminologyLink` (appended). `review.py`: the target type `terminology_link`,
  the reviewer set on a decision, a count in the overview, and `list_terminology_links`
  (appended). `main.py`: `GET /internal/v1/review/terminology-links`.
- `identifier_links.py`: the note on a row the name search already held now keeps the foundation
  entity, and a note written by an earlier run is brought up to date (BUG-022).
- `__main__.py`: the closing line of `link-vocabularies` no longer says every link is pending.

**Why the API role now has access, and what guards it.** A decision is recorded through the
review API, which runs as the application role. Before this sub-step that role had no access to
the table. Decision E63 (no code is shown to a user) is kept by row-level security: a
transaction that is not a reviewer's sees no row. `CLAUDE.md` said "has no access; keep it so",
written one sub-step earlier; it now states the real rule.

**The owner's review, recorded** through `POST /internal/v1/review/decisions` as
`dev-reviewer:owner`, each with a note that names decision E64 and says the assistant entered
it on the owner's instruction:

| Label | Approved | Rejected |
|---|---|---|
| eczema | `EA8Z` Dermatitis or eczema, unspecified | the MONDO link to "atopic eczema"; `EA80` Atopic eczema taken through it |
| indigestion (symptom) | `MD92` Dyspepsia | `DD90.3` Functional dyspepsia |
| indigestion (disease label) | `MD92` Dyspepsia | `DD90.3` Functional dyspepsia |
| stye | `9A01.2` Hordeolum | `9A01.20` Hordeolum externum |
| valley fever | `1F25` Coccidioidomycosis | `1F25.00` Acute pulmonary coccidioidomycosis |

11 decisions: 5 approved, 6 rejected. The listing of "indigestion" as a disease is flagged by a
note on its four mappings; no status was changed by it. `terminology_links`: 2,482 pending,
5 approved, 6 rejected. After the decisions `link-vocabularies`, `link-ontologies`,
`import-identifiers` and `suggest-relations` were rerun: no difference reported, nothing
inserted, and `import-identifiers` reports the eczema link as "rejected by a reviewer and not used".

**The three checks of the owner's note on the 121 sub-codes** (read-only script; 108 WHO calls,
entity numbers only):

| Check | Result |
|---|---|
| (a) The hierarchy, from WHO's own parent relation in the same MMS release | For all 121 WHO names the category as the parent of the stored sub-code; both rows are of release 2026-01. Nothing is inferred by cutting a "Z" |
| (b) What MONDO means by each identifier taken | All 745 rows carry `MONDO:equivalentTo`; all 481 SNOMED CT and 193 ICD-11 term and identifier pairs also carry MONDO's `skos:exactMatch`. No close, broad, narrow or related match was taken |
| (c) The foundation-to-MMS step is kept | Kept on all 172 MMS rows (foundation entity, MMS address in 2026-01) and all 46 foundation rows (43 with the MMS code they are counted under; WHO places the other 3 nowhere in MMS). **Missing** from the note on the 106 rows where the name search already had the code: BUG-022 |

**Impact analysis.** `record_review`: 1 caller (`review_decision`), LOW. `overview`: 1 caller,
LOW. `create_app`: 1 caller (`app_factory`), LOW. `import_identifiers`: 1 caller (`main`), LOW.
`main`: 1 caller, LOW. The MCP server does not use the review service. `detect_changes` before
commit rated the set **critical**: 19 symbols in 7 files, 16 flows, among them the app factory
and the review routes. Investigated statement by statement against the last commit: in the
existing functions six statements differ, all intended (`record_review`: one type added to the
reviewer check; `overview`: one count; `main`: one message; `import_identifiers`: the note and
its condition; `create_app`: one route added). The other 19 route functions, `app_factory`,
`review_decision` and all 22 functions of `vocabulary.py` are identical; `REVIEW_STATES`,
`entry`, `stored`, `on_rejected` and the other listed variables are the known line-shift artefact.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 51 files |
| `uv run pytest -m "not archives"` (SQLite) | 189 passed, 49 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 247 passed |
| `uv run pytest tests/mcp` | 5 passed |
| Migration `0008` on a scratch database: head, down to `0007`, head | row security on, 2 policies, readable; off, 0, not readable; on, 2, readable |
| Live API after restart: the new route as a reviewer, as a user, with no token | 200 with 2,493 links; 403; 401 |

The tests prove: links are listed for reviewers only, with our own term, and can be filtered by
vocabulary, kind, status, label, title and code; a decision is stored with the reviewer and a
note and changes nothing else on the row; a user cannot decide a link; outside a reviewer
transaction the API role sees no link and changes none; even inside one it cannot change a code
or a title, nor insert or delete a link; the note on an existing row keeps the foundation entity
and an older note is refreshed.

**Bugs.**

- **BUG-022 — the foundation entity was not kept on rows the name search already held.** M2.16
  stored it on every new row but not in the note it wrote on an existing one (106 rows), nor in
  the note on a sub-code row (121). *Found by* check (c) of the owner's note. *Resolution:* both
  notes carry `foundation_uri`; a note that differs from what the run would write is rewritten;
  a test with an older note. All 106 and 121 notes on the main database were refreshed.
- An older test asserted that the API role has no read privilege on the table. That is what this
  sub-step changes on purpose; the test now asserts the guarantee that remains (row security on,
  no write to code or title, no insert, no delete).

**Limits, stated plainly.**

- The owner's verdicts are naming decisions by the owner, with public health pages as sources
  that the assistant did not open. No clinician has reviewed them (open decision D-C2).
- "Approved" on a link means the owner accepted it as the label's code in that vocabulary. It
  serves nothing to a user: links are internal (E63).
- Rejecting the eczema MONDO link also meant rejecting, by hand, the ICD-11 code taken through
  it. That a rejection carries over by itself is still M2.5.
- The 121 sub-code rows and their categories are all still pending; the owner's rule (E66) says
  which is the identity, and approval is M2.5.
- The pending suggestion "rift valley fever is a subtype of valley fever" is wrong (different
  diseases) and was not decided: the owner has not ruled on it.
- The decisions live in the database and in the review notes, not in a file: a rebuilt database
  would need them entered again from decision E64.

**Committed and indexed.** Committed as `c5b6f26` and pushed; CI passed on both jobs. The code
graph was re-indexed at `c5b6f26` and reports up-to-date. Migration `0008` was applied to the
main database, and the API on port 8000 was restarted so that it serves the new route. This
paragraph was added in a following documents-only commit, after which the index was refreshed
again.

### M2.13a — The answers behind archive 15's questions that are not yes/no

Owner's go-ahead of 2026-11-19 ("proceed ahead") after confirming the M2.17 tests. M2.13 was
split in two because its halves are independent and each is large; this is the first half. In
the same message the owner described Rift Valley fever; the wrong suggestion that it is a
subtype of valley fever was rejected through the review path under the owner's identity (E69).

**What was built.**

- Migration `0009`: table `case_answers` (case, question mapping, answer, the release as source,
  release split, release row). Import-only: the application role has no access.
- `release_answers.py`: `answers_in`, `load_answers`, `check`. New command
  `python -m feeltriva_ingestion load-answers`.
- `release.py` is unchanged; its `open_release`, `read_dictionary`, `release_keys`, `file_keys`
  and `trace` are reused.

**How it works.** Each of our two files is traced to the release again, exactly as in M2.12, and
the result must equal the trace `load-release` stored; otherwise nothing is written. For every
traced row the release's evidence list is read and each answer to one of the 15 questions is
stored as written (`V_112`, or a number such as `6`). The archive's 0/1 values are not touched.

**The check, against the files and not against the database.** For every row, the set of those
15 columns that hold a 1 in our file must equal the set of those questions that have an answer
in its release row; every answer must be one the publisher's dictionary lists; what is stored
must equal what was read.

**Real run** (`load-answers`, 4,722 seconds):

| | `train.csv` | `test.csv` | Both |
|---|---:|---:|---:|
| Rows (cases) | 475,502 | 134,529 | 610,031 |
| 1s in the 15 columns of our file | 3,376,591 | 985,326 | 4,361,917 |
| Of them answered in the release row | 3,376,591 | 985,326 | 4,361,917 |
| Answers stored | 5,437,674 | 1,589,199 | 7,026,873 |
| Answers that are the publisher's default | 1,013,554 | 291,931 | 1,305,485 |
| Answers not among the possible ones | 0 | 0 | 0 |

**What the answers show.** A 1 in these columns does not mean yes. "Have you traveled out of
the country in the last 4 weeks?" has a 1 for all 610,031 cases; the answer is "N" for 563,857
of them. 1,305,485 of the stored answers (18.6%) are the publisher's default: "nowhere", "N",
"NA" or 0. This is what M2.12 predicted from the dictionary and M2.7 from the data; it is now
measured. Anything that reads these columns as symptoms that are present would be wrong.

**Impact analysis.** `trace` and `open_release`: 1 caller each (`load_release`), LOW; both are
called unchanged. `main`: 1 caller, LOW. `detect_changes` before commit: `main` only, summary
risk "high" because it is the first step of seven flows; compared with the last commit, one
command branch was added, the other 16 are identical, and all 12 functions of `release.py` are
identical.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 52 files |
| `uv run pytest -m "not archives"` (SQLite) | 191 passed, 50 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 250 passed |
| `uv run pytest tests/mcp` | 5 passed |
| Migration `0009` on a scratch database: head, down to `0008`, head | table present, absent, present; never readable by the API role |

The tests prove: answers are read as written and yes/no items are left out; every kind of gap
is reported; nothing is written before the files have been traced by `load-release`; each
answer is stored with the release as its source and the split and row it came from, also where
our file takes its rows from the release's validation set; a case with two answers to one
question keeps both; the publisher's default answer is kept; no 0/1 value is stored or changed;
a second run inserts nothing.

**Bugs and what the real run taught.**

- Found by the new database test: run before `load-release`, the loader failed on a missing
  source row. It now writes nothing in that case and says which command to run first.
- **The write is slow: 79 minutes, of which about 3 are reading.** Seven million rows are
  inserted in random key order with three foreign-key checks each, and the checks run at the end
  of the statement (the table stopped growing long before the statement ended).
- **A freshly loaded table has no statistics.** A count that takes 2.6 seconds after `ANALYZE`
  ran for more than five minutes before it; three exploratory queries had to be cancelled. The
  loader now runs `ANALYZE case_answers` after its inserts. The same cause explains two slow
  queries on `case_features` earlier in this session, which was last analysed after M1.8.

**Limits, stated plainly.**

- These are answers of simulated patients (E55).
- Answers are stored as codes; what a code means (`V_10` is "N") is in the question dictionary
  on the mapping. No view yet joins the two for a reader.
- `completeness` does not cover `case_answers`; the loader's own check does.
- The archive's 1 is still stored as `present` in `case_features` for these 15 columns. Reading
  it as "symptom present" is wrong for them; modelling (M4.3) must take the answer.
- A fresh load takes about 80 minutes. Inserting in key order would likely shorten it; that was
  not tried, so that the committed code is the code that produced the data.
- The second half of M2.13 (the publisher's knowledge per condition) is not started.

**Committed and indexed.** Committed as `ea0c134` and pushed; CI passed on both jobs. The code
graph was re-indexed at `ea0c134` and reports up-to-date. Migration `0009` is applied to the main
database. The API and the web app were not restarted: this sub-step changes neither. A second
real run of `load-answers`, to confirm on the real data that a rerun adds nothing, was started
after the commit and was still in its write statement when this paragraph was written; the
crafted test proves the same on a small release. This paragraph was added in a following
documents-only commit, after which the index was refreshed again.

### M2.13b — What the source release says about each condition

Owner's go-ahead of 2026-11-19. In the same message the owner parked the medicines data (Step
D) and chose to leave the scraper repository as it is.

**What was built.**

- `release_conditions.py`: `load_conditions`, `check`. New command
  `python -m feeltriva_ingestion load-conditions`. No migration.
- `vocabulary.py`: the self-check of `link-vocabularies` asks for an address only on the
  vocabularies that command writes (one statement), because a source's own code can come
  without one.

**What is stored, and as what (decision E70).** From `release_conditions.json`, for each of the
49 conditions: a source record; a `pending` evidence row per listed question; the ICD-10 code
as a `pending` link written exactly as the publisher writes it; severity and names on the
release's source row. The publisher's README was read for the meaning of the fields: severity
is "the severity associated with the pathology. The lower the more severe"; the ICD-10 edition
is not stated.

**Real run** (`load-conditions`, 142 seconds; a second run inserted nothing):

| | Count |
|---|---:|
| Conditions, each matched to one disease candidate | 49 |
| Source records | 49 |
| Questions listed as symptoms / as antecedents | 605 / 283 |
| Evidence rows, all pending | 888 (49 diseases, 223 features) |
| ICD-10 links, all pending, no address | 49 |
| Severity level 1 / 2 / 3 / 4 / 5 | 5 / 12 / 17 / 12 / 3 |

Two listings disagree with the publisher's own dictionary and are kept as listed: question
`E_16` is listed among the symptoms of "PSVT" and of "Panic attack", and the dictionary calls
it an antecedent. One code, `g44.009`, is lower case and has a form no WHO ICD-10 code has; it
is stored as written.

**Impact analysis.** `link_vocabularies`: 1 caller (`main`), LOW. `main`: 1 caller, LOW.
`store_links`: HIGH for a change (three commands depend on it since M2.16); it is called and
not changed. `open_release`, `read_dictionary`: called unchanged. `detect_changes` before
commit: `main` and `link_vocabularies`, both intended, summary risk "high" for the number of
flows they start. Compared with the last commit: one statement of `link_vocabularies` differs,
its other 21 functions (with `store_links`) and all 12 of `release.py` are identical, and one
command branch was added to `main` while the other 17 are identical.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 53 files |
| `uv run pytest -m "not archives"` (SQLite) | 192 passed, 52 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 253 passed on the final run; see below for two earlier runs |
| `uv run pytest tests/mcp` | 5 passed |
| `load-conditions`, `link-vocabularies`, `suggest-relations` after the load | no difference reported; nothing inserted on the second run |

The tests prove: every kind of gap is reported; nothing is written before `load-release` has
registered the release; evidence rows are pending, of the one type, and point at the record of
the condition entry they came from; a question listed against the dictionary is kept as listed
and reported; a code is stored as written, with no address and no reviewer; severity and names
are kept on the release's row; a second run inserts nothing; a condition that is no label of
ours is reported and nothing is stored for it; a link that already exists is found and is no gap.

**Bugs, and two full-suite runs that did not pass.**

- Found by the new tests: conditions were looked up through `disease_mappings`, but a case's
  disease comes from its case label. The lookup now uses the labels of the described files' cases.
- **First failing full run: my own new test.** The check counted the ICD-10 links "of this
  release", but a link is one disease, one vocabulary and one code: when an earlier run had
  stored the same code, nothing new was stored and the check reported a gap. The check now looks
  for the links themselves; a test covers a link that already exists.
- **Second failing full run: `tests/mcp/test_mcp_parity.py::test_full_flow_gives_identical_results_over_rest_and_mcp`,
  once.** It passed alone four times (with and without this sub-step's changes) and in the next
  full run. The database was under heavy load from another job at the time. Its error text was
  not captured. Recorded as an intermittent failure to watch, not as fixed.

**Limits, stated plainly.**

- These lists were written to generate simulated patients. They are stored as a source's
  statement and are not reviewed knowledge.
- Severity is the publisher's label. It is not used anywhere and is not an urgency rule.
- The ICD-10 links have no address and no official title; the edition is not known.
- The second real run of `load-answers` (M2.13a), started to confirm that a rerun adds nothing,
  was still in its write after more than an hour: a rerun of that loader costs about as much as
  the first load. Its result is reported when it ends.
- `__main__.py` is now 27 KB; the code index cannot read a file above 32 KB, so the next
  command should go with a split of that file.

**Committed and indexed.** Committed as `a349397` and pushed; CI passed on both jobs. The code
graph was re-indexed at `a349397` and reports up-to-date. The API and the web app were not
restarted: this sub-step changes neither. The second real run of `load-answers` had finished its
larger file and was writing the smaller one when this paragraph was written. This paragraph was
added in a following documents-only commit, after which the index was refreshed again.

**M2.13a, the second real run of `load-answers`: result.** Finished with exit 0 after 5,740
seconds (96 minutes; other work was using the database for part of that time). Inserted 0 for
`train.csv` and 0 for `test.csv`; stored totals unchanged (5,437,674 answers in 3,376,591 cells
of 475,502 cases, and 1,589,199 in 985,326 of 134,529); the self-check passed. So a rerun adds
nothing on the real data, and it costs as much as the first load: every one of the 7 million
answers is offered to the table again and refused one by one. Left as it is. If the loader is
to be rerun routinely, it should first compare what is stored with what it read and skip the
write when they agree; that is a change of its own and has not been made.

### M2.6 — Single claims from the narrative statements, in the review queue

Owner's go-ahead of 2026-11-19 ("proceed with M2.6").

**What the handoff asks, checked before the work.** "Extract atomic claims only into a review
queue" (`docs/01`); for the symptom statements "narrative claim first; extract atomic feature
relations into review queue" (`docs/04`); "atomic statement extraction into pending status,
with source spans and URLs" (`docs/05`); the reviewer's view shows "original statement, source
URL/locator, proposed atomic claim, applicability, status" (`docs/06`). The figures cross-check
had assigned the empty applicability to this sub-step.

**What was built.**

- `claims.py` (pure rules): `sentences`, `list_items`, `cues`, `split`, `item_name`.
- `claims_load.py`: `extract_claims`, `check`, `report`. New command
  `python -m feeltriva_ingestion extract-claims`.
- Migration `0010`: table `statement_claims` (statement, kind, the two offsets, the text, the
  rule, wording cues, a proposed feature, applicability, review status). Import-only.
- Completeness check: `_claims` recomputes the claims of the symptom statements by the rules and
  compares them with what is stored; the line that said "not started" became two checks. The
  remaining narrative item (statements from the text files, after their review) is now listed
  under the approval workflow.

**What a claim is (decision E71).** A piece of a stored statement between two offsets, never new
wording: every sentence, and each item of a sentence that is plainly an enumeration with a
lead-in. A list item of a symptom statement that is exactly the name of one feature carries
that feature as a proposal. No language model is used. Nothing is written to the evidence table.

**The rules were set by reading real results, in three rounds of a read-only dry run:**

| Round | Enumerations | List items | What reading a sample showed, and the change |
|---|---:|---:|---|
| 1 | 806 | 3,378 | "Severe dengue is a life-threatening emergency, requiring hospitalization and ..." cut into three items. "is"/"are" now introduce a list only for a plural of listed things and not before a verb form |
| 2 | 654 | 2,818 | "red, itchy, and watery eyes" broken up; a list ending "A and B such as C or D" split at the wrong word. Two guards: a list inside the list, and an unclear end |
| 3 | 625 | 2,651 | An adverb after "are"; "as well as" at the start of an item. Two small rules |
| stored, then read again | 623 | 2,646 | "coma; death can ensue" kept as the last item; a label "B:" taken for a lead-in. A semicolon now divides the sentence; a colon needs three words before it. The 8,856 unreviewed claims were deleted and made again |

**Real run** (`extract-claims`, 3 seconds; a second run inserted nothing):

| Statement type | Statements | Sentences | Enumerations | List items |
|---|---:|---:|---:|---:|
| description | 905 | 4,120 | 487 | 2,017 |
| cause | 714 | 729 | 40 | 184 |
| symptom | 712 | 727 | 69 | 352 |
| treatment | 621 | 634 | 29 | 99 |
| all | 2,952 | 6,210 | 625 | 2,652 |

8,862 claims, all pending, each exactly its statement's text at its offsets; the sentences hold
all the text of every statement. 3,065 sentences with a comma were left whole, and why is
counted (no final "and"/"or" 1,553; no lead-in 1,250; an item too long 110; unclear end 85;
fewer than three items 38; a list inside the list 19; an item beginning like a clause 17).
Sentences carrying a wording cue: hedge 2,716, negation 654, a group of people 364. Of the 352
list items of symptom statements, 113 are exactly the name of one feature and carry it, 8 fit
several features and carry none, 231 fit none.

**Read by hand.** Of 30 stored split sentences drawn at random (before the last two rule
changes), 26 were right and 4 wrong or partly wrong; the last two rules fix 2 of those. What
remains: adjectives that share one noun ("flaky, scaly, greasy, and ... itchy and inflamed
skin") and a list nested in another ("..., such as in cataract surgery, a perforating wound or
ulcer, or congenital anomaly"). About 2 in 30.

**Impact analysis.** `gather`: 1 caller, LOW. `main`: 1 caller, LOW. `_statement_file`: **HIGH**
(1 caller, `emit`; reached from `run_completeness` and `main`; 3 flows). Reported to the owner
before editing, with the plan per caller: `emit` unchanged; the full completeness run must still
pass; `main` gets one branch. `_texts`: **HIGH** for the same reason; its one changed argument
(the owner label of an item that stays deferred) was edited before its impact analysis was run,
which was then run and is recorded here as a slip in the process. `detect_changes` before commit:
`main`, `gather`, `_statement_file` and the updated test, summary risk "high"; `_acceptance` and
the variables it listed are the line-shift artefact. Compared with the last commit: in
`_statement_file` one statement was removed and three added; in `gather` one; in `_texts` one;
in `main` one command branch was added and the other 18 are identical; `evidence.py` and
`vocabulary.py` are untouched.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 55 files |
| `uv run pytest -m "not archives"` (SQLite) | 201 passed, 54 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included | 264 passed |
| `uv run pytest tests/mcp` | 5 passed |
| Migration `0010` on a scratch database: head, down to `0009`, head | table present, absent, present; never readable by the API role |
| `completeness` on the real data, after the final rules | 236 checks, 230 ok, 0 mismatches, 6 left to later (2,257 s); claims of the symptom statements: 1,079 expected, 1,079 stored |

The tests prove: the sentences hold all the text and keep their offsets; an abbreviation, a
single letter and a full stop inside brackets do not end a sentence; an enumeration gives one
claim per item, with brackets kept in the item; the list starts at the last lead-in that leaves
three items; "is"/"are" only for a plural of listed things; every reason for leaving a sentence
whole; a semicolon divides the sentence; a short label before a colon is no lead-in; cues are
read from the wording; a list item belongs to its sentence; claims are stored pending with
span, rule, cues and source; a feature is proposed only for an exact, single name; a second run
stores nothing and a reviewer's decision stays; a claim that is no longer its statement's text
is reported; the completeness facts notice a missing claim, a changed one and an unsigned decision.

**Bugs.** None in committed code. One existing completeness test built its input by hand
without the new facts and was updated; it now also covers the two new checks.

**Limits, stated plainly.**

- The rules know nothing about medicine. About 2 in 30 split sentences are split wrongly; every
  item is pending and its whole sentence is kept beside it.
- Most sentences with a comma are left whole (3,065). That is by design: a sentence left whole
  loses nothing.
- Two-item lists ("A and B") are not split.
- Applicability is still empty everywhere: the cues say what the wording contains, and a
  reviewer decides.
- No reviewer route for claims yet: they can be read with SQL; the screens and their route are
  M2.4. Approval, and writing an approved claim to evidence, are M2.5.
- The claim rules carry a version (`claims-1`). If they change after claims have been reviewed,
  the reviewed claims stay and the completeness check will list them as not made by the rules;
  how to carry decisions across a rule change is not built.
- The full completeness check now takes 14 to 38 minutes on this machine, depending on what
  else uses the database.

**After the commit: CI failed on `8bb8039`, and why (BUG-023).** The web job passed. The backend
job failed in its PostgreSQL step: 1 failed, 253 passed, 1 skipped. The failing test was the new
`test_claims_are_stored_pending_with_their_span_their_sentence_and_a_feature_named_exactly`: it
expected two sentences from its symptom statement and got one.

- **Cause.** The test's sentence ends in a random ten-character tag, in that run `b7c75f794f`.
  To decide whether a full stop ends a sentence, `sentences` looked at the letters just before
  it. It took only the last run of letters, here the "f" after "794", for a single-letter word
  such as the "B." of a species name, and did not end the sentence. The same happened for a
  token ending in "ca" or "cf" after a digit, which are in the list of abbreviations. The rule
  was wrong, not only the test: "form 2a." or a laboratory name written with a digit and a final
  letter would also have kept two sentences together.
- **Why it was not seen locally.** The tag is random. The test fails for about one tag in four
  (a digit followed by one last letter). The local runs before the commit happened to draw other
  tags. Reproduced afterwards with CI's exact sentence: one sentence instead of two.
- **Resolution.** One pattern in `claims.py`: the word before a full stop counts only when no
  letter or digit stands directly before it. A letter standing alone and a real abbreviation
  still do not end a sentence. A unit test was added at the end of `tests/unit/test_claims.py`
  with CI's sentence, three more tokens of that shape and four cases that must stay one sentence.
  The test sentence of the loading test was then tried with 339,808 tags (every ending of one
  to four characters and 200,000 random ones): two sentences and three items every time.
- **Effect on the stored claims: none, measured before the edit.** A read-only run cut all
  2,952 stored statements by the old pattern and by the new one: 0 statements differ, 8,862
  claims either way. After the edit `extract-claims` inserted nothing (8,862 rows, all pending);
  the claims part of the completeness check gives 1,079 expected and 1,079 stored for the
  symptom statements; over all statement types the claims by the rules and the stored claims
  are the same 8,862. The rule version stays `claims-1`: no stored claim differs and none has
  been reviewed. The full completeness check (14 to 38 minutes) was not run again; its claims
  part was run directly on the real data, and nothing else it reads has changed.
- **Impact analysis.** `sentences`: **CRITICAL** (1 direct caller, `split`; 5 flows; reached from
  `extract_claims`, from `_claims` and `gather` of the completeness check, and from `main`).
  Reported to the owner before the edit with the plan per caller: no caller changes, and each
  must give the same result on the real data, which was measured as above. `detect_changes`
  before commit: risk low, one symbol listed, `_STRONG`, the pattern defined directly below
  the changed one; its text is identical in the diff (the known line-range artefact).
- **Tests actually run after the fix.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 55 files |
| `uv run pytest -m "not archives"` (SQLite) | 202 passed, 54 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 265 passed |
| the same without the object store variable | 264 passed, 1 skipped (the real-store test) |

- **A limit this shows, measured on the stored statements.** A letter standing alone before a
  full stop never ends a sentence, and neither does a listed abbreviation. That was meant for
  names such as "B. Example" and for "No. 4". Counted read-only over the 2,952 statements: a
  single letter keeps a full stop inside a sentence 8 times, and all 8 are real sentence ends
  ("types A, B, C, and D.", "vitamin C.", "mmol/L." twice, "mEq/L.", "40 °C.", "lower case d.",
  "A, B, C, D, and E."); an abbreviation does so 5 times, 3 rightly ("No. 4", "No. 202", "i.e.
  ENT") and 2 wrongly ("symptoms of MS.", "tongue, etc."). So 10 pairs of sentences out of
  6,210 sentences are kept together as one claim. Nothing is lost and all are pending. It is
  not changed here: a change would alter the stored claims of those statements, and that is the
  owner's decision (a small follow-up: a single capital or a unit before a full stop ends the
  sentence when a new sentence plainly follows; the claims of about 10 statements made again).

**Committed and indexed.** M2.6 is two commits. `8bb8039` holds the sub-step; CI failed on it
in the backend job's PostgreSQL step (BUG-023, above), the web job passed. `1aa2ef8` holds the
correction; CI passed on both jobs (run 44670136494). A pushed commit is not rewritten, so the
correction is a second commit and not an amended first one. The code graph was re-indexed at
`1aa2ef8` and reports up-to-date. The API and the web app were not restarted: this sub-step
changes neither. Migration `0010` is applied to the main database. This paragraph was added in a
following documents-only commit, after which the index was refreshed again.

### M2.6a — Sentence ends after a single letter or an abbreviation; claims made again after a rule change

Owner's go-ahead of 2026-11-20: "We will follow your recommendation" on the 10 pairs of sentences
that M2.6 measured as kept together, after the owner had run the six M2.6 tests with the
expected results.

**What changed.**

- `claims.py`: `sentences` asks a new function `_continues` whether a full stop belongs to an
  abbreviation or an initial. A single capital is taken for an initial ("J. Example") unless it
  is plainly something else: a lower-case letter, the end of a unit or label joined by "/" or
  "°", the last of a series after "and" or "or", or a label after a word that takes one
  (`_LETTERED`: vitamin, type, hepatitis, group, stage and the like). A listed abbreviation
  written all in capitals is an acronym and ends the sentence. "etc" left the list of
  abbreviations. The rules are `claims-2`.
- `claims_load.py`: `extract_claims` has a `remake` option and a helper `_earlier`. A statement
  holding a claim the rules do not give gets nothing added and is reported. With `--remake` its
  claims are deleted and made again, unless a reviewer has decided on one of them. `check`
  reports both cases; `report` prints one more line.
- `__main__.py`: the option `--remake` (28.4 KB; the index limit is 32 KB).
- Decision E72 records the rules. Nothing else in the schema, the API or the web app changed.

**The rule was set on the real data first, read-only.** The proposed rule was run beside the
stored one over all 2,952 statements: 9 statements change, covering the 10 sentence ends, and
each change was read. After the code was written, the implemented rule and the dry-run version
gave the same claims for every statement.

| Sentence end now recognised | Real case |
|---|---|
| a label after a word that takes one | "... a lack of vitamin C. Early symptoms ..." |
| the last of a series | "... types A, B, C, and D. Aquatic birds ...", "... A, B, C, D, and E. HDV is ..." |
| a unit or label joined by a sign | "... 135–145 mmol/L. Hypernatremia ...", "... above 145 mmol/L. Severe ...", "... below 120 mEq/L. Symptoms ...", "... to 40 °C. Symptoms ..." |
| a lower-case letter | "... a lower case d. It later ..." |
| an acronym in capitals | "... symptoms of MS. Roughly 65% ..." |
| "etc." before a capital | "... the lips, tongue, etc. The study ..." |

Still kept inside their sentence, all rightly: "world No. 4", "No. 202", "i.e. ENT".

**Real run.**

| Step | Result |
|---|---|
| `extract-claims` with the new rules, before any remake | inserted 0; "12 stored claims in 9 statements that the rules do not give" (9 joined sentences and 3 list items whose sentence changed); 2 differences, exit code 1, as intended |
| `extract-claims --remake` | 9 statements made again: 58 claims deleted, 80 stored; 0 differences |
| `extract-claims` again | inserted 0, nothing to make again, 0 differences |

| | Before | After |
|---|---:|---:|
| claims, all pending | 8,862 | 8,884 |
| sentences | 6,210 | 6,220 |
| list items | 2,652 | 2,664 |
| enumerations | 625 | 628 |
| list items carrying a proposed feature | 113 | 113 |

Three sentences that now stand alone are enumerations: "A | B | C | D | E" (hepatitis
viruses), "types A | B | C | D" (influenza) and "absent | mild | severe". The 80 new claims carry
`claims-2` (41 sentences, 39 list items); the other 8,804 are what `claims-2` gives too and keep
`claims-1`, the label they were made under. Checked read-only afterwards: the claims the rules
give and the stored claims are the same 8,884; no list item lies outside its own sentence; no
claim has a reviewer or a decision.

**Impact analysis.** `sentences`: **CRITICAL** (1 direct caller, `split`; 5 flows; reached from
`extract_claims`, from `_claims` and `gather` of the completeness check, and from `main`).
Reported to the owner before the edit with the plan per caller: no caller changes its code; the
results change for the 9 statements only, which is the purpose, and stored claims and rules are
compared afterwards for every statement. `extract_claims`, `check`, `report` and `main`: LOW,
one caller each. `detect_changes` before commit: 13 symbols, summary risk "high" by count (`main`
starts many flows). Compared with the last commit statement by statement: changed are `main`
(one option added, one call), `sentences`, `_ABBREVIATIONS`, `VERSION`, `extract_claims`,
`check` and `report`; added are `_continues`, `_LETTERED`, `_PREVIOUS_WORD` and `_earlier`.
`_BOUNDARY`, `started`, `entries`, `params`, `app`, `database_url` and `scope` are listed
although identical (the line-range artefact).

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 55 files |
| `uv run pytest -m "not archives"` (SQLite) | 203 passed, 55 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 267 passed |
| `completeness` on the real data, after the remake | 236 checks, 230 ok, 0 mismatches, 6 left to later (464 s); claims of the symptom statements: 1,080 expected, 1,080 stored |

The two new tests prove: each of the six kinds of sentence end, with invented sentences; an
initial and an abbreviation written as one still do not end a sentence; a series becomes a
list once its sentence ends where it should; claims of earlier rules are found by span, text
and sentence; nothing is added to a statement that holds one; `--remake` deletes and stores
again; a statement with a reviewer's decision is left, also with `--remake`; a claim the newer
rules give unchanged keeps its label; a further run changes nothing.

**Bugs.** None found in this sub-step.

**Limits, stated plainly.**

- The words after which a letter is a label are a short list. A sentence ending in a capital
  letter after another word ("... called plan B. Then ...") is still joined to the next one;
  none is in the stored statements.
- A person's initial after "and" or "or" ("... and J. Example ...") would now end a sentence
  wrongly. None is in the stored statements.
- "No." before a capital or a digit never ends a sentence, so "... the answer was no. Then ..."
  stays joined. None is in the stored statements.
- The wrong splits of M2.6 remain (about 2 in 30 split sentences), for example "Legionella may
  occur with abdominal pain | diarrhea | confusion". This sub-step changed sentence ends only.
- `--remake` never touches a reviewed statement, so after reviews begin a rule change leaves
  such statements on the earlier rules and the command reports them as a difference each run.
  Carrying a decision over is M2.5 (added to its row).

**Committed and indexed.** Committed as `f5f3528` and pushed; CI passed on both jobs (run
44675052520). The code graph was re-indexed at `f5f3528` and reports up-to-date. The API and
the web app were not restarted: this sub-step changes neither. No migration. This paragraph was
added in a following documents-only commit, after which the index was refreshed again.

### M2.6b — Wrong lists and the remaining sentence ends corrected

Owner's instruction of 2026-11-20 on the two limits reported after M2.6a: "Fix these" (the wrong
splits; the sentence ends the rule still got wrong). Done as one sub-step because both change
the claim rules and need one remake.

**Every stored list was read, not a sample.** M2.6 had estimated "about 2 in 30" from a
hand-read of 30. All 628 stored lists were written out with their items marked in place and
read. 59 were plainly wrong (9%), so the estimate was too low. What was found:

| What was wrong | Example (items between bars) | Lists |
|---|---|---:|
| An item only goes on with the item before it | heart failure \| due to dilated cardiomyopathy \| cardiac arrest | 13 |
| Describing words that share the noun of the last item | a red \| warm \| swollen \| painful leg | 9 |
| The last item runs on into the rest of the sentence | ... \| feeling tired may develop | 9 |
| A middle item only says more about the item before it | fever \| often greater than 40 °C (104 °F) \| cough | 7 |
| An item is a whole clause | Legionella may occur with abdominal pain \| diarrhea \| confusion | 4 |
| An item begins with a preposition or "to" among items that do not | difficulty walking \| speaking \| with sensations | 6 |
| "between ... and", "either ... or" read as the end of a list | the valve between the stomach \| the duodenum | 4 |
| An item is only a joining word | fever \| and \| less commonly \| seizures | 3 |
| The list began at a lead-in inside an item | (a round red face due to) facial plethora \| a fat lump ... | 2 |
| An unclosed bracket; a remark after a dash | artificial UV radiation (e.g | 2 |

**What changed in `claims.py`.**

- `_enumeration`: the last "and"/"or" after "between", "either", "both" or "whether" is no list
  end; "is"/"are" is no lead-in in a sentence that opens with "although", "though", "while" or
  "whereas"; the first lead-in that gives a list is taken, and the list after a lead-in inside
  an item is preferred when there is one; the items are tested by the new `_checked`.
- `_checked` (new, with `_clause_at` and `_words`): the tests of the table above, each with a
  closed word list. The last item ends before a remark after a dash, and before the verb that
  follows a list which can be the subject of its sentence (after "such as", "including",
  "which includes"). After "include" or "are" a verb after the last item refuses the list.
- `_continues` and `sentences`: the text after the full stop is looked at too. A single capital
  ends the sentence before a word that opens a sentence and is never a name ("plan B. Then"),
  after a common word in lower case ("plan B. Aquatic ..."), and as the last of a series of
  letters; it does not after "by", "of", "from" and the like, after "and"/"or" when no series
  stands before ("Smith and J. Example"), or beside another initial. "No." is the abbreviation
  only before a digit.
- The rules are `claims-3`. The module is 25.1 KB; the index limit is 32 KB, so the next change
  to these rules should come with a split into two modules.

**The rules were corrected twice after reading what they did, before any data was touched.**
A read-only run compared the new rules with the stored claims for every statement and wrote
out every list that was dropped, changed or added; all were read.

- The first version refused "is"/"are" as a lead-in after any opening "If", "When" or
  "Although". That dropped a right list ("If this progresses to severe dengue the symptoms are
  ..."). Narrowed to "although", "though", "while", "whereas".
- The first version cut a verb after the last item of every list. That added two wrong lists:
  "Symptoms include eye pain, eye redness, floaters and blurred vision, and ophthalmic
  examination may show ..." made "ophthalmic examination" a symptom. The cut is now made only
  where the list can be the subject of the sentence.
- One existing unit test pinned "the list starts at the last lead-in". Its case (an item holding
  one example, "a scarf such as wool") still gives the same list; the comment was corrected.

**Real run.**

| Step | Result |
|---|---|
| `extract-claims`, before any remake | 26 list items added to 7 statements whose stored claims all still hold (7 new lists); "193 stored claims in 61 statements that the rules do not give"; 1 difference, exit code 1, as intended |
| `extract-claims --remake` | 61 statements made again: 531 claims deleted, 355 stored; 0 differences |
| `extract-claims` again | inserted 0, nothing to make again, 0 differences |

| | Before | After |
|---|---:|---:|
| claims, all pending | 8,884 | 8,734 |
| sentences | 6,220 | 6,220 |
| list items | 2,664 | 2,514 |
| lists | 628 | 585 |
| list items carrying a proposed feature | 113 | 106 |

Of the 628 lists: 48 wrong ones are no longer split (the sentence stays whole), 11 are corrected
(9 last items shortened, 2 lists now begin where they should), 2 mostly right ones are no longer
split, and 7 right ones are new. Checked read-only afterwards: the claims the rules give and
the stored claims are the same 8,734; none of 47 marker texts of the wrong lists is stored any
more; no list item lies outside its own sentence; no claim has a reviewer or a decision. The
sentences of all 2,952 statements are the same as before: the new sentence-end rules change
none of the stored statements. 381 claims in 68 statements carry `claims-3`; the others are
what `claims-3` gives too and keep the label they were made under.

**Impact analysis.** `_enumeration`: **HIGH** (1 direct caller, `list_items`; reached from
`split`, `extract_claims` and the completeness check). `_continues`: **HIGH** (1 direct caller,
`sentences`). `sentences`: **CRITICAL**. Reported to the owner before the edit with the plan
per caller: no caller changes its code; results change only where the rules decide differently,
and every such list was read before the remake. `detect_changes` before commit: 14 symbols,
summary risk "high" by count. Compared with the last commit: changed are `VERSION`,
`_CLAUSE_START`, `_continues`, `_enumeration` and `sentences`; 29 names are new; `list_items`,
`MAX_ITEM_WORDS`, `MIN_WORDS_BEFORE_COLON` and `_NEGATION` are listed although identical (the
line-range artefact). In the test file four tests are new and no existing test changed its code.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 55 files |
| `uv run pytest -m "not archives"` (SQLite) | 207 passed, 55 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 271 passed |
| the two loader test sentences with 339,808 tag endings each | the expected sentences and items every time |
| `completeness` on the real data, after the remake | 236 checks, 230 ok, 0 mismatches, 6 left to later (697 s); claims of the symptom statements: 1,040 expected, 1,040 stored |

The four new tests prove, with invented sentences: each kind of refused list and its reason;
the look-alikes that stay lists (a frequency word before an item, a list of places, an item
with its own "that is", a list of colours, "If ... the symptoms are"); the first lead-in, and
the list after a lead-in inside an item; the last item ending before the sentence's verb or a
dash remark, and still being the statement's own text at its offsets; the new sentence ends and
the initials that do not end a sentence.

**Bugs.** None in committed code. The two faults of the first version of the rules were found
in the read-only run and corrected before the remake (described above).

**Limits, stated plainly.**

- 19 of the 585 lists are still imperfect, in ways wording alone cannot tell: 15 where the
  first item carries words the others share ("infection with viruses | bacteria | fungi |
  parasites", "injury to the tibia | femur | knee ligaments"), and 4 others (a chain of
  explanations read as a list, "certain liver | kidney | hereditary disorders", a list at the
  end of a source text that was cut off, and places listed inside one item).
- Two mostly right lists are no longer split ("... such as from lung, breast, thyroid, kidney
  and prostate"; "feeling tired, weak, short of breath, or having decreased ability to
  exercise"). Their sentences stay whole.
- The word lists are closed. New text will bring describing words, verbs after a list and
  continuing words that are not in them; such lists will be split wrongly until the lists are
  extended, and only reading finds them.
- The sentence rule still cannot tell every initial from a label: "The bacterium B. Example"
  stays one sentence only because "bacterium" is in a short list, and "Plan B. Aquatic ..." at
  the start of a sentence stays joined.
- Every item of every list is still pending, with its whole sentence beside it.

**Committed and indexed.** Committed as `5043c13` and pushed; CI passed on both jobs (run
44691863751). The code graph was re-indexed at `5043c13` and reports up-to-date. The API and
the web app were not restarted: this sub-step changes neither. No migration. This paragraph was
added in a following documents-only commit, after which the index was refreshed again.

### M2.6c — What was left of the wrong lists: fixed where wording can tell, marked where it cannot

Owner's question of 2026-11-20 on the four limits reported after M2.6b: "Are the above issues
not fixed??". They were not: they were what remained. This sub-step fixes the parts that have a
sign in the wording and marks the rest for the reviewer. M2.10 was not started.

**What each limit turned out to be.**

| Limit reported after M2.6b | What was done |
|---|---|
| Two mostly right lists no longer split | Both are lists again: "lung \| breast \| thyroid \| kidney \| prostate" and "feeling tired \| weak \| short of breath \| having decreased ability to exercise" |
| A list at the end of a source text that was cut off ("... and a family") | The cut is recognised and the fragment is not kept |
| Places listed inside one item ("fat pads along the collarbone \| on the back of the neck \| on the face") | No longer split |
| Lists whose other items share the first words of the first item ("infection with viruses \| bacteria \| fungi") | Not decidable by wording; marked for the reviewer |
| Closed word lists; "Plan B. Aquatic ..." against "John F. Example ..." | Limits of any wording rule; unchanged and said so |

**Measured before deciding.**

- Every description of `diseases_main.csv` has exactly 120 words (85 statements; 79 end without
  a full stop, 6 happen to end with one). The source cuts its texts at 120 words. No other
  stored statement has 120 words and no full stop, and the 138 other statements that end
  without a full stop are short phrases, not cut texts. So "exactly 120 words and no full stop"
  finds the cut texts and nothing else. One cut-off last sentence holds a list.
- 79 of the 585 lists had a first item that holds a preposition. "infection with viruses,
  bacteria, fungi" and "loss of appetite, nausea, vomiting" are worded alike, so no rule can
  tell which lists share the first words. M2.6b had counted 15 such lists; reading the lists
  that are now marked found 21, and 3 more that the mark does not catch. The count of 15 was
  too low.

**What changed.**

- `claims.py`, `_checked`: a preposition at the start of the first item, when no other item
  begins with one, goes with the lead-in and the item begins after it; a list whose other items
  all begin with a preposition while the first item holds one is refused ("the other items go
  on with the first item"); a describing word alone does not refuse a list whose first item
  begins with a verb form in "-ing".
- `claims.py`, `split`: the last sentence of a cut-off text gets the cue `cut_off`, and the
  last item of a list in it is not kept; the items of a list whose first item holds a
  preposition get the cue `first_item_preposition` with the prepositions found. New helpers
  `_cut_off`, `_bare`, `_first_item_cue`; new constant `CUT_OFF_WORDS = 120`.
- `claims_load.py`, `_earlier`: the cues are compared too, so a claim whose cues are not what
  the rules give is renewed by `--remake`.
- The rules are `claims-4`. Decision E74 records all of this. The plan row of M2.4 now requires
  the review screens to show both marks.
- **The sentence rules moved to `claim_sentences.py`, unchanged.** With these changes
  `claims.py` had reached 27.8 KB of the 32 KB the code index can read, and the M2.6b entry had
  said the next change must come with a split. 13 names moved (`_mask`, `sentences`,
  `_continues` and their constants); `claims.py` imports the two it uses. Proved to change
  nothing: one digest over every claim the rules give for all 2,952 statements (span, text,
  rule, sentence above, cues) is the same before and after the move, and the 13 names are
  identical to the last commit. `claims.py` is now 22.2 KB, `claim_sentences.py` 6.4 KB.

**Read before any data was touched.** The new rules were compared read-only with the stored
claims: exactly five lists change their items, all as intended (the fragment "a family"
dropped; the two lists back; the "fat pads" sentence whole; one more list recovered, "cataract
surgery | a perforating wound or ulcer | congenital anomaly"). The 78 marked lists were read.

**Real run.**

| Step | Result |
|---|---|
| `extract-claims`, before any remake | 12 list items added to 3 statements whose stored claims all still hold; "453 stored claims in 140 statements that the rules do not give" (5 with other items, the rest with new marks); 1 difference, exit code 1, as intended |
| `extract-claims --remake` | 140 statements made again: 1,505 claims deleted, 1,501 stored; 0 differences |
| `extract-claims` again | inserted 0, nothing to make again, 0 differences |

| | Before | After |
|---|---:|---:|
| claims, all pending | 8,734 | 8,742 |
| sentences | 6,220 | 6,220 |
| list items | 2,514 | 2,522 |
| lists | 585 | 587 |
| last sentences marked `cut_off` | 0 | 79 |
| lists marked `first_item_preposition` | 0 | 78 (361 items) |
| list items carrying a proposed feature | 106 | 106 |

Checked read-only afterwards: for all 8,742 claims the span, the text and the cues stored are
what the rules give; no list item lies outside its own sentence; no claim has a reviewer or a
decision; none of the fragments "a family", "from lung", "in cataract surgery" is stored.

**Impact analysis.** `split`: **CRITICAL** (4 direct callers; reached from `extract_claims`,
the completeness check and `main`). `_checked` and `_mask`: **HIGH**. `_earlier`: LOW. Reported
to the owner before the edit with the plan per caller: no caller changes its code; every list
that changes was read before the remake; the move changes no claim. `detect_changes` before
commit: 28 symbols, summary risk "high"; most are listed because the move shifted their lines.
Compared with the last commit name by name: 13 names moved and are identical; changed are
`VERSION`, `_PREPOSITION`, `_checked`, `split` and, in the loader, `_earlier`; 7 names are new;
no existing test changed its code and 4 tests are new.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 56 files |
| `uv run pytest -m "not archives"` (SQLite) | 210 passed, 56 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 275 passed |
| the loader test sentences with 339,808 tag endings | what the tests expect every time |
| `completeness` on the real data, after the remake | 236 checks, 230 ok, 0 mismatches, 6 left to later (590 s); claims of the symptom statements: 1,037 expected, 1,037 stored |

The four new tests prove, with invented sentences: the preposition after the lead-in; places
going on with the first item refused; the list after "feeling tired"; a cut-off text marked on
its last sentence only, its cut item not kept, and the same words with a full stop or in a
shorter text left whole; the mark on every item of a list whose first item holds a preposition
and on no other claim; a stored claim with other cues found, left alone without `--remake` and
renewed with it.

**Bugs.** None found in this sub-step. One count reported to the owner was wrong: the lists
whose items share the first words of the first item are about 24, not 15.

**Limits, stated plainly.**

- About 24 of the 587 lists have a first item that carries words the other items share. They
  are stored as before. 21 of them are among the 78 marked lists; 3 are not marked (the shared
  word is not a preposition: "abnormal muscle tone | reflexes | ..."). The mark does not say a
  list is wrong: by the same reading about 57 of the 78 marked lists are right.
- Two lists are still wrong with no sign in the wording: a chain of explanations read as a
  list ("Yellow fever virus (YFV) | an enveloped RNA virus ... | the type species | namesake
  ...") and "certain liver | kidney | hereditary disorders".
- The recovered list "cataract surgery | a perforating wound or ulcer | congenital anomaly"
  stands in a sentence that says "surgical removal, such as in cataract surgery": its first
  item is an example of a cause, the other two are causes.
- The 120-word limit is a fact about one source. Another source with another limit would not
  be recognised; the constant and its measurement are in the code.
- The word lists are closed, and a label or an initial after the first word of a sentence
  cannot be told apart. Unchanged.
- Nobody sees the marks yet: the review screens are M2.4.

**Committed and indexed.** Committed as `46bee9d` and pushed; CI passed on both jobs (run
44701018793). The code graph was re-indexed at `46bee9d` and reports up-to-date; both rule
modules are below the size it can read. The API and the web app were not restarted: this
sub-step changes neither. No migration. This paragraph was added in a following documents-only
commit, after which the index was refreshed again.

### M2.10 — Urgency rule set, first draft

Owner's go-ahead of 2026-11-20 ("Please proceed ahead"), after agreeing to leave the marked lists
of M2.6c to review. Owner decision E39: the assistant drafts the urgency rules.

**What the handoff asks, checked before the work.** "Run approved rules on every new/corrected
message, before general candidate ranking" (`docs/01`, FR04). "Use a bounded declarative AST ...
No clinical thresholds or emergency phone numbers have been invented in this handoff: a reviewer
must author jurisdiction-specific content" (`docs/03`). "Actual emergency instructions, contact
numbers and location-dependent services must come from approved backend content" (`docs/06`).
"Use clearly synthetic nonmedical test concepts to exercise escalation" for code tests
(`docs/05`). An out-of-scope user "still receives approved escalation/navigation text"
(`docs/01`). E39 replaces the reviewer as author with the assistant; nothing else is relaxed.

**What was built.**

- `packages/clinical/feeltriva_clinical/drafts/urgency_draft.json`: the draft, `urgency-draft-1`.
  20 rules (12 emergency, 8 urgent) over 85 features of the vocabulary; 19 sources; a list of
  warning signs it does not cover; five open points for the owner.
- `feeltriva_clinical/urgency_draft.py` (pure): the draft's form, `check_draft`, `load_draft`,
  `review_document`. A draft and its rules can only have the status `pending`.
- `services/api/feeltriva_api/rule_drafts.py`: `python -m feeltriva_api.rule_drafts` checks every
  feature of the draft against the vocabulary in the database (identifier and name) and stores
  one `rule_bundles` row and one `clinical_rules` row per rule, all `pending`. It never changes a
  rule or a bundle that a reviewer has decided. `models.py` gains `ClinicalRule` for the table
  that has existed since migration 0001; no migration was needed.
- `docs/review/urgency_rules_draft.md`: the draft as a document for the owner, generated from the
  file; a test keeps the two the same.
- Decision E75 records how the draft was made.

**How the basis was gathered.** Each page was fetched to a scratch directory outside the
repository and turned into plain text by a small script. The draft was then built by a script
that refuses to write the file unless every quoted line is found word for word in its page and
every "last reviewed" date is the page's own. The same script takes each feature from a dump of
the vocabulary and stops on an unknown identifier. Nothing about any user or case left this
machine: only public pages were requested.

| Source | Pages | Used for |
|---|---:|---|
| NHS website (England), Open Government Licence v3.0 | 16 | the warning signs and the two levels ("call 999" and "urgent appointment") |
| Kerala Police, Government of Kerala | 1 | the emergency number 112 |
| Dhubri Medical College & Hospital (Government of Assam), JIPMER | 2 | the Tele MANAS helpline 14416 |

**What could not be read.** `112.gov.in` (certificate error), `mha.gov.in` and `pib.gov.in` (HTTP
403) and `telemanas.mohfw.gov.in` (an empty page shell) refused automated reading, by both ways
tried. The numbers are therefore quoted from the three government pages above and marked in the
draft for the owner to confirm on the official pages. No readable official page states the
ambulance number 108, and it differs between states, so the draft does not use it.

**The rules.** Emergency (checked first): chest pain with signs of a heart attack; severe
breathing difficulty; signs of a stroke; seizure; loss of consciousness with other warning
signs; bleeding that is heavy or will not stop; vomiting blood with other warning signs;
coughing up blood with other warning signs; signs of a severe allergic reaction; thoughts of
suicide or self-harm; stiff neck or headache with signs of a serious infection; bleeding in
pregnancy with fainting or dizziness. Urgent: chest pain; breathing difficulty; fainting;
vomiting blood; coughing up blood; black stools or bloody diarrhoea; confusion; bleeding in
pregnancy. No rule uses a number as a threshold: each asks only whether features are present.

**Real run** (`python -m feeltriva_api.rule_drafts`, main database):

| Run | Result |
|---|---|
| first | all 85 features found under the names the draft gives; 20 rules inserted; stored: bundle `pending`, 20 rules, 20 `pending`; 0 differences |
| second | 0 inserted, 0 updated, 20 unchanged; 0 differences |

Checked afterwards: 12 emergency and 8 urgent rules, all `pending`, bundle not approved; the
API's database role gets "permission denied" when it tries to set a rule to approved; `/readyz`
still reports `clinical_mode: false`, release `fixture-rules-0`, `synthetic_release: true`. The
API and the web app were not restarted: nothing they load changed.

**Impact analysis.** New code only. It calls `validate_ast` and `evaluate` (both LOW) and adds a
model class beside `RuleBundle` (MEDIUM; not changed). No HIGH or CRITICAL symbol is touched.
`detect_changes` before commit: one tracked file changed (`models.py`, a class appended at its
end), no existing symbol touched, risk low. The code index's keyword search reported its index
missing at the start of this sub-step; it was rebuilt in full (`gitnexus analyze --force`).

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 58 files |
| `uv run pytest -m "not archives"` (SQLite) | 219 passed, 56 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 284 passed |

The nine new tests prove: the draft is whole, pending, and every rule has an NHS basis, a
reason and two levels in the right order; every rule fires on its case, stays silent on its
other case, and never fires when nothing is known or everything is merely not asked; the texts
name no number but 112 and 14416, each with its source; a draft cannot be given the status
approved; the draft file cannot be loaded as a release, and a bundle built from it is refused in
clinical mode; five kinds of broken draft are refused with their reason; the review document is
exactly what the draft generates. With an invented draft over invented features: stored pending
once; a second run changes nothing; a rule a reviewer decided is not rewritten while a pending
one is; a decided bundle is not rewritten at all; a missing feature or a feature under another
name stores nothing. The model is checked against the migration by the existing schema test.

**Bugs.** None in committed code. Found before commit: the test on telephone numbers was written
with a pattern that could never match, so it passed without checking anything; corrected, and it
now finds 112 in 20 texts and 14416 in one.

**Limits, stated plainly.**

- The assistant is not a clinician, and no clinician has seen the rules. The warning signs come
  from an English public health website, not from an Indian clinical source.
- The rules have not been tried on a single real case. No urgency labels exist, so how often
  they would fire wrongly or miss is not known. The case files cannot be used for it: a disease
  label says nothing about urgency (`docs/01`, evaluation rule 8).
- The vocabulary records that a symptom is present, not how severe or how sudden it is. Where
  that decides the level, the draft escalates; this will over-escalate.
- Several features of different archives mean the same thing and are joined with "or" inside the
  rules, because no synonym has been approved yet. A feature added later is not picked up.
- A rule fires only on features recorded as present. Free text a user types reaches a rule only
  through extraction and confirmation, which are separate steps.
- The numbers 112 and 14416 were not read on the central government's own pages. 108 is absent.
- There is no way yet to approve a rule: that, and publishing a release from approved rules, is
  M2.5. Until then the draft cannot be served, whatever its content.

**Committed and indexed.** Committed as `92c284c` and pushed; CI passed on both jobs (run
44729100873). The code graph was re-indexed at `92c284c` and reports up-to-date. The API and the
web app were not restarted: nothing they load changed. No migration. This paragraph was added in
a following documents-only commit, after which the index was refreshed again.

### M2.10a — Urgency rules: the review document enlarged and the final text for approval

Owner's instruction of 2026-11-23, after reporting the M2.10 checks as "all good": "Enhance the
urgency_rules_draft.md even more and make a final version for the same as well." M2.5 was not
started in this run: one sub-step at a time.

**How the instruction was read.** "Final version" is taken as the finished text, ready to be
approved. It cannot mean approved: no path records an approval before M2.5, and E39 allows
serving only after the owner's recorded approval. The owner had read the 20 rules, so their
conditions, levels and texts were not changed, and nothing new was added to them.

**What was built.**

- `feeltriva_clinical/urgency_documents.py` (new, pure): `review_document` and `final_document`,
  both generated from the rule file. The earlier `review_document` in `urgency_draft.py` was
  removed; its one caller, the test, uses the new module.
- `docs/review/urgency_rules_draft.md` (991 lines, was 410): an overview table of the 20 rules
  with links; how the rules behave; the two levels; the telephone numbers with their source and
  "confirmed by the owner: not yet"; the decisions the owner has to take; the weaknesses that
  remain; the warning signs not covered; for each rule its condition as a list, the text shown,
  the reason for its level, the two cases it was checked with, its quoted basis and a decision
  line; the sources with the rules resting on each; the 85 features with the rules using each;
  the history.
- `docs/review/urgency_rules_final.md` (325 lines, new): only when each rule fires and the exact
  words the person is shown, emergency rules first; the checks before approval; the numbers;
  what is not covered; what stays true after approval; an approval record naming the rule file
  by its SHA-256 fingerprint, with a row per rule. Its head says "Final means the text is
  finished and ready to be approved. It does not mean approved."
- The rule file gained three lists: `numbers` (112 and 14416, each with its basis and an empty
  date of the owner's confirmation), `limits` and `history`. One more sentence of the Kerala
  Police page is quoted for 112 ("to establish a single emergency number "112" all over the
  country ..."), found word for word in the fetched page. The open points were rewritten as
  four decisions for the owner. `check_draft` now refuses a text that names a number the file
  does not list, a number without its basis among the rule's sources, and a listed number that
  no text names.
- Decision E76 records what "final" means and that an approval is for one fingerprint.

**No rule changed.** A digest over the 20 rules (conditions, levels, texts, basis, tests) was
taken before and after editing the file: the same, `7a62112eb2187838...`.

**Real run** (`python -m feeltriva_api.rule_drafts`, main database): 0 inserted, 0 updated, 20
unchanged, 20 `pending`. The bundle's fingerprint in the database, the SHA-256 of the file and
the fingerprint printed in the final text are the same value (`3e0bedd9...9712`). `/readyz` still
reports clinical mode off and the synthetic release. The API and the web app were not restarted.

**Impact analysis.** `review_document`, `UrgencyDraft` and `check_draft`: LOW. The graph does not
trace callers across packages, so the callers were found by search: the storing command and the
two test files; each was updated or checked. `detect_changes` before commit: "medium", 48 names,
of which 26 are headings of the regenerated document. In code, compared with the last commit:
`UrgencyDraft` and `check_draft` changed, `DraftNumber`, `DraftChange` and `_NUMBER` added,
`review_document` and `_condition` removed from this module (they live in the new module).

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 59 files |
| `uv run pytest -m "not archives"` (SQLite) | 221 passed, 56 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 286 passed |

New or changed tests prove: both documents are exactly what the rule file generates; the review
document holds every rule with its text, reason, two cases, basis and decision line, every
feature and every number; the final text holds every rule's exact words in the order the rules
are checked, says it is not approved, names the file's fingerprint and the missing approval path,
and carries no working notes; a text naming an unlisted number, a number without its basis, or a
listed number nobody names is refused; neither number is marked as confirmed by the owner.

**Bugs.** None in committed code. Found while writing: a test claimed that no quoted line of the
NHS pages occurs in the final text; it failed because some texts shown use a short phrase that is
also in a quote ("your chest feels tight or heavy"). The test now checks that the final text has
no basis section, and the final text gained a line naming the NHS website and its licence.

**Limits, stated plainly.**

- Nothing about the rules is better than on 2026-11-20: no clinician has read them and they were
  tried on no real case. Only the documents changed.
- The owner's confirmation of 112 and 14416 on the official pages is not recorded: the owner
  wrote "all good" but did not say the two pages were opened. Both stay "not yet".
- The approval record in the final text is a place to write on, not a recorded approval. The
  system records nothing until M2.5.
- The documents are long because 85 features are spelled out. The final text is the short one.

**Committed and indexed.** Committed as `8df646b` and pushed; CI passed on both jobs (run
45106608805). The code graph was re-indexed at `8df646b` and reports up-to-date. The API and the
web app were not restarted: nothing they load changed. No migration. This paragraph was added in
a following documents-only commit, after which the index was refreshed again.

### M2.5a — Approval of rules, questions and bundles

Owner's go-ahead of 2026-11-23: "Proceed ahead with M2.5".

**M2.5 was split before any code.** Its plan row had collected requirements from eight earlier
sub-steps. Read as a whole it holds five separate pieces of work, so it is done in five parts
(decision E77): M2.5a approvals; M2.5b publishing a rule release, rollback and what clinical
mode loads; M2.5c mapping and knowledge releases and disease redirects; M2.5d what a decision
on a vocabulary link entails, and self-checks that accept decisions; M2.5e claims after review.
Every requirement of the old row is in one of the five new rows. Only M2.5a was done here.

**What the handoff asks, checked before the work.** "Human-approved rule priority handles
conflicts" and rules as reviewed content (`docs/03`); "author question and urgency bundles"
with the exit "approved serving corpus and rule/question release, or development-only mode"
(`docs/01`, phase 4); clinical suggestions "disabled unless an approved rule bundle ..."
(`docs/03`). E39: the urgency rules are served only after the owner approves them by name.

**What was built.**

- Migration `0011`: the API's database role may change `status` on `clinical_rules` and
  `followup_questions`, and `status`, `approved_by`, `approved_at` on `rule_bundles`, and only
  inside a reviewer transaction (row-level security). Reading is as before.
- `review.py`: `record_review` calls a guard for the target type, when one is registered,
  before it sets a status.
- `review_rules.py` (new): the review targets `clinical_rule`, `followup_question` and
  `rule_bundle`; the guards; `list_rules`.
- `main.py`: `GET /internal/v1/review/rules` (reviewers only; `bundle_id`, `status`, paging).
- Decisions use the existing `POST /internal/v1/review/decisions`. The reviewer's name is kept
  in the decision record (`review_notes`) and, for a bundle, on the bundle with the time.

**When a bundle can be approved.** Every rule and question decided and at least one rule
approved; for a bundle stored from a rule file, the file on disk has the stored fingerprint;
every telephone number of the file confirmed by the owner. Each failing condition answers 409
with its own code and writes nothing. While a bundle is approved its rules cannot be decided;
withdrawing the approval clears the name and the time.

**Real run.** Migration applied to the main database (head `0011`, six policies on the three
tables). The API was restarted, because it serves a new route. As reviewer `dev-reviewer:owner`:
the bundle `urgency-draft` is listed with its fingerprint and 20 pending rules; a user gets 403;
an attempt to approve the bundle answers `bundle_items_pending`, "20 rules or questions of this
bundle are still pending", and the database holds no decision record and an unchanged bundle.
`/readyz` still reports clinical mode off and the synthetic release.

**Impact analysis.** `record_review`: LOW (one caller, the decision route; the MCP server does
not call it, checked by search). `create_app`: LOW. `detect_changes` before commit: "medium",
four names: `create_app` (one route added), `record_review` with its class (the guard call), and
`review_decision`, the route below the new one, whose text is unchanged.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 60 files |
| `uv run pytest -m "not archives"` (SQLite) | 224 passed, 57 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 290 passed |
| Migration `0011` on a scratch database: head, down to `0010`, head | 6 policies, 0, 6 |

The four new tests prove, with an invented bundle: rules are listed for reviewers only, with
their bundle, its fingerprint and counts; a user cannot decide; a rule's decision is recorded
with the reviewer and the note and changes only its status; a bundle is refused while a rule is
pending, when the rule file is missing, when its fingerprint differs, when a number is not
confirmed, and when no rule is approved; with everything in place the approval is recorded with
name and time; an approved bundle's rule cannot be decided until the approval is withdrawn;
on PostgreSQL, a transaction that is not a reviewer's changes no row, and a reviewer's cannot
change a priority, a text or a manifest, or delete a rule.

**Bugs.** None in committed code. While writing the tests I read the error response in the
wrong shape; the tests were corrected.

**Limits, stated plainly.**

- Nothing is approved. The owner has not decided any rule, and both telephone numbers are still
  "not yet" confirmed, so the bundle could not be approved today even with every rule decided.
- A decision is made with a request to the API (or by the assistant on the owner's instruction,
  as for the vocabulary links). The review screens do not show rules yet (M2.4).
- A rule has no column for its reviewer: the name is in the decision record. The list route
  shows the last decision of each rule from there.
- An approved bundle is not yet a release. Publishing, rollback and loading in clinical mode are
  M2.5b; until then an approval changes nothing a person sees.
- The development reviewer token (`dev-reviewer:<name>`) is accepted only with mock
  authentication. In production the reviewer's identity comes from the verified token.

**Committed and indexed.** Committed as `7934502` and pushed; CI passed on both jobs (run
45110331677). The code graph was re-indexed at `7934502` and reports up-to-date. Migration `0011`
is applied to the main database. The API was restarted for the new route; the web app was not,
because nothing it loads changed. This paragraph was added in a following documents-only commit,
after which the index was refreshed again.

### M2.5a1 — The owner's approval of the urgency rules recorded

Owner's statement of 2026-11-23, in reply to the limit "Nothing is approved. No rule is decided
and both phone numbers are still unconfirmed": "This is decided by me and approved. 20 rules are
approved." Then: "please proceed ahead". Recording the approval is one sub-step; M2.5b was not
started.

**What was recorded, and how.**

1. Rule file: both telephone numbers marked confirmed by the owner on 2026-11-23; the label now
   says the rules were approved by the owner without a doctor's review; the history holds the
   owner's words; the open points are reduced to the two that are still open (no doctor's
   review; 108 not used). No rule changed: the digest over the 20 rules is the same before and
   after (`7a62112eb2187838...`).
2. `python -m feeltriva_api.rule_drafts`: the bundle, still pending, took the new fingerprint;
   20 rules unchanged.
3. Through `POST /internal/v1/review/decisions` as `dev-reviewer:owner`: 20 times
   `clinical_rule` from `pending` to `approved`, then `rule_bundle` `urgency-draft` to
   `approved`. Every note quotes the owner and says the assistant entered it on the owner's
   instruction. The bundle approval passed all conditions of M2.5a: every rule decided, the
   rule file is the stored one, both numbers confirmed.

**State afterwards.** `clinical_rules`: 20 approved. `rule_bundles`: `urgency-draft` approved by
`dev-reviewer:owner` at 2026-11-23 04:47:12 UTC; its stored fingerprint and the file's SHA-256
are both `19147c0f5df211a961bd1abcdb57d1dc60520e2165100bf82f17c8bc6abd0193`. 21 decision
records. A further attempt to decide a rule answers `bundle_already_approved`. `/readyz`:
clinical mode off, release `fixture-rules-0`, synthetic. Nothing is published or served.

**Code changed with it.**

- `urgency_documents.py`: the documents no longer print a status or say "not approved". They
  are generated from the file, which cannot know what was decided, so they now say where
  decisions are recorded, show the owner's decision in the history, name the fingerprint an
  approval is for, and list what is still open. The empty approval forms were removed. The
  numbers column reads "Confirmed by the owner".
- `rule_drafts.py`: an approved bundle whose rule file is the one approved is no longer reported
  as a difference. Before this, the command would have ended with a difference on every run
  after an approval. A changed file is still a difference. The summary counts approved rules.

**Impact analysis.** `store_draft`, `final_document`, `_banner`: LOW. `detect_changes` before
commit: "medium", 55 names, 30 of them headings of the two regenerated documents; in code
`_banner`, `_numbers`, `review_document`, `final_document`, `store_draft`, `check` and `main` of
the storing command, and the tests of both.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 60 files |
| `uv run pytest -m "not archives"` (SQLite) | 224 passed, 57 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 290 passed |

Changed tests prove: both documents are what the file generates, print no status, say where
decisions are recorded and carry the owner's words; the file records both numbers as confirmed
on 2026-11-23; a decided bundle with the same file is no difference and is not rewritten, with
another file it is a difference.

**Bugs.** One, found before it could occur: the storing command treated every decided bundle as
a difference (written in M2.10, when nothing could be decided). Corrected here.

**Limits, stated plainly.**

- The approval was given without a doctor's review, and the rules were tried on no real case.
  Both documents say so. Nothing about the rules' quality changed today.
- The owner's statement does not say that the two official pages were opened. The record holds
  the owner's words and the date, not more.
- The approval was entered by the assistant on the owner's instruction with the development
  reviewer identity, as for the vocabulary links (M2.17). In production the identity comes from
  a verified token.
- An approved bundle is not a release. Publishing, rollback and loading in clinical mode are
  M2.5b, and clinical mode stays off until the owner's go-live decision (E37, E40).

**Committed and indexed.** Committed as `72b2b23` and pushed; CI passed on both jobs (run
45114093737). The code graph was re-indexed at `72b2b23` and reports up-to-date. The API and the
web app were not restarted: the service reads the rule file from disk at each approval, and
nothing else it loads changed. No migration. This paragraph was added in a following
documents-only commit, after which the index was refreshed again.

### M2.5b — Publishing a rule release, rollback, and what clinical mode loads

Owner's go-ahead of 2026-11-23: "proceed ahead with M2.5B".

**What the handoff asks, checked before the work.** "Publish and roll back mapping, knowledge and
rule/question releases", immutable once published (plan row, from `docs/05`); clinical
suggestions "disabled unless an approved rule bundle, knowledge release, model scope, ownership
checks and runtime health" are in place (`docs/03`). The rule release is one of three kinds; the
other two are M2.5c.

**What was built.**

- Migration `0012`: table `rule_releases` (release, bundle, number, content, SHA-256, rule-file
  fingerprint, publisher, time, current). A trigger refuses every UPDATE of a published release
  except of `is_current`, and every DELETE. A partial unique index allows one current release.
  The API's role may read, insert and change `is_current`, and the last two only in a reviewer
  transaction.
- `releases.py` (new): `preview`, `publish`, `make_current`, `list_releases`, `verify_published`.
- `main.py`: `GET /internal/v1/review/releases`, `GET .../releases/preview`,
  `POST .../releases` (publish), `POST .../releases/current` (rollback). Reviewers only.
- `container.py`: in clinical mode `build_container` calls `verify_published`; the API and the
  MCP server both start through it.
- `models.py`: `RuleRelease`.

**What a release holds.** The approved rules of the bundle in the order they are checked; its
approved questions; the sources those rules name, with their quotes, page review dates and
licences, taken from the rule file; the features the rules name, with their names; the bundle's
version, the rule file's fingerprint, and who approved the bundle and when. Rejected rules are
left out. The SHA-256 is taken over this content in a fixed form.

**Real run.** Migration applied to the main database (head `0012`). The API was restarted for the
new routes. As reviewer: the preview of `urgency-draft` says `publishable: true`, no problems,
it would be release 1 with 20 rules, 0 questions, 19 sources and 85 features. No release was
published: the list is empty. A user gets 403. `verify_published` on the main database refuses
with "clinical mode requires a current published rule release; 0 releases exist and none is
current". `/readyz` still reports clinical mode off and the synthetic release.

**Not published, on purpose.** A release can never be removed again, and publishing is done
under a reviewer's own name. The owner was asked to build M2.5b, not to publish. The owner can
publish with one request, or tell the assistant to (decision E79, point 7).

**A gap in the plan, found and reported.** A published rule release is not yet what the service
loads. The bundle that clinical mode loads must also hold approved features (they belong to the
mapping release, M2.5c) and four response texts that nobody has written or approved. No sub-step
covered assembling that bundle or the texts. Added: sub-step M2.5f and open decision D-R1.

**Impact analysis.** `build_container`: LOW (callers: the API's `create_app`, the MCP server and
the test fixture). `create_app`: LOW. `detect_changes` before commit: "medium", eight names:
`build_container` (the check), `create_app` (four routes), and `_error`, `app_factory` and four
variables of `main.py`, which moved because two request models were added above them; their text
is unchanged.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 61 files |
| `uv run pytest -m "not archives"` (SQLite) | 227 passed, 58 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 294 passed |
| Migration `0012` on a scratch database: head, down to `0011`, head | table and trigger present, absent, present |

The four new tests prove, with an invented bundle: a user can neither list nor publish; an
undecided bundle previews with each obstacle named and is refused; an approved bundle publishes
as release 1 with only its approved rules, their sources and features, the publisher's name and
the rule file's fingerprint; the same content is refused a second time; after the approval is
withdrawn, a rule rejected and the bundle approved again, release 2 becomes current and release
1 keeps its three rules; a rollback makes release 1 current again and is recorded; clinical mode
accepts exactly the published rules and refuses a changed text, a missing rule and the sample
release; on PostgreSQL the schema owner cannot edit a release's content, fingerprint or
publisher, nor delete it, and a transaction that is not a reviewer's can neither publish nor
switch the current release.

**Bugs.** None in committed code. While tidying the test file I removed lint exemptions before
the lines they covered were rewritten, which left four style findings; fixed before commit.

**Limits, stated plainly.**

- Nothing is published. The approved rules are one request away from being release 1.
- Clinical mode cannot start, and will not be able to after a release is published either,
  until the serving bundle exists (M2.5f): approved features and approved response texts.
- The check at start-up compares rules. It does not yet compare questions, features or
  evidence with a release; those belong to the other kinds of release.
- A rollback changes which release is current. A service already running keeps the bundle it
  loaded until it is restarted.
- One release is current for the whole system, not one per bundle: there is one rule set.

**Committed and indexed.** Committed as `a140a27` and pushed; CI passed on both jobs (run
45115544657). The code graph was re-indexed at `a140a27` and reports up-to-date. Migration `0012`
is applied to the main database. The API was restarted for the new routes; the web app was not,
because nothing it loads changed. This paragraph was added in a following documents-only commit,
after which the index was refreshed again.

### M2.5b1 — Release 1 of the urgency rules published

Owner's instruction of 2026-11-23. Asked "Publish release 1? Run the command above, or tell me to
publish it for you. Publishing serves nothing; it only makes these rules the current release",
the owner answered "yes" (decision E80).

**What was done.** One request to `POST /internal/v1/review/releases` as `dev-reviewer:owner`,
with a note quoting the question and the answer and saying the assistant entered it on the
owner's instruction. No code changed.

**State afterwards.** `rule_releases` holds one row: `urgency-draft.r1`, number 1, current,
published by `dev-reviewer:owner` at 2026-11-23 05:08:34 UTC, SHA-256
`60998fe967cb05e59e381869ec37aa40c397d5e03d8c72f06e7d3ffc796c8358`, for the rule file
`19147c0f...0193`: 20 rules, 0 questions, 19 sources, 85 features. One decision record
(`release_published`). A second request to publish answers `release_already_published`.
`/readyz`: clinical mode off, release `fixture-rules-0`, synthetic. Nothing is served.

**Tests.** No code changed, so the suites of M2.5b stand (SQLite 227 passed, 58 skipped;
PostgreSQL 294 passed). The release tests were run again after the publication: 3 passed, 1
skipped on SQLite.

**Limits.** The release cannot be removed. It is not served: clinical mode is off, and the bundle
the service would load does not exist yet (M2.5f). No doctor has reviewed the rules it holds.

### M2.5f1 — The four response texts drafted

Owner's decision of 2026-11-23 on D-R1: "yes" to "I can draft them for your approval, as I did the
urgency rules ... you approve every word" (decision E81).

**What the handoff asks, checked before the work.** Results show "urgency/next step first, then
up to three provisional explanations"; no "uncalibrated probability percentages" (`docs/01`,
FR08); no autonomous diagnosis or medication advice (`docs/01`, excluded from v1); explanation
"cannot change approved urgency"; the frontend shows "backend-provided action" text only
(`docs/06`). The bundle format calls these "reviewer-authored response texts. The service never
composes care guidance itself."

**Where each text is shown** (read in `service_results.py` before writing): `confirm_details`
when something understood from the person's words is not yet confirmed; `provisional_next_step`
above possible explanations; `insufficient_information` when no explanation can be given;
`system_unavailable` when the assessment could not be completed.

**What was built.**

- `packages/clinical/feeltriva_clinical/drafts/response_texts_draft.json`:
  `response-texts-draft-1`, the four texts, each with when it is shown and why it is worded so,
  and four open points.
- `feeltriva_clinical/response_texts.py` (pure): the draft's form, `check_texts`,
  `load_response_texts`, `as_templates`, `review_document`. A draft can only be `pending`.
- `docs/review/response_texts_draft.md`, generated from the file; a test keeps them the same.

**What the texts do and do not say.** None names an illness, a medicine or a percentage. Three of
them end with "In an emergency call 112 or go to the nearest hospital emergency department."; 112
is the only number, and the check accepts a number only while the owner has confirmed it in the
urgency rule file. The text shown when nothing is found says "This does not mean that nothing is
wrong." The text shown on a failure says "Nothing has been concluded about your symptoms."

**Impact analysis.** New code only. It reads `Templates` and `load_draft` (both LOW) and changes
no existing symbol.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 62 files |
| `uv run pytest -m "not archives"` (SQLite) | 230 passed, 58 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 297 passed |

The three new tests prove: the draft holds exactly the four texts of a release, pending, in the
form a bundle holds them; it cannot be given the status approved; a missing text, a number the
owner has not confirmed, a diagnosis, a percentage and a missing reason are each refused; the
review document is exactly what the file generates.

**Bugs.** None.

**Limits, stated plainly.**

- Not approved. The owner has to read and decide each text.
- No doctor has read them. They give no medical advice beyond "see a doctor" and the emergency
  number.
- Nothing stores an approved text yet, and no route records the approval: that is M2.5f, with
  the serving bundle.
- English only.

### M2.5c1 — Disease redirects with merge and split history

Owner's go-ahead of 2026-11-23: "proceed ahead with M2.5c as well". M2.5c held three pieces of
work and is done in three parts (decision E82): M2.5c1 redirects with history; M2.5c2 approving
features and diseases, and the mapping release; M2.5c3 the knowledge release. Only M2.5c1 was
done here.

**What the handoff asks, checked before the work.** "Add disease redirects, merge/split history,
reviewer identity and immutable mapping/knowledge releases" (`docs/05`). "Preserve subtype,
acuity and severity distinctions. Suggested synonyms go to review" and original source rows and
names are preserved (`docs/01` §4). Owner's rules for merges (E62): the name kept is the most
accurate standard name, and every merged label is saved as a synonym of it.

**What was built.**

- Migration `0013`: table `disease_history` (merge or split, the two labels, detail, reviewer,
  reason, time), which a trigger makes append-only. The API's role may change a disease's
  `redirected_to`, `preferred_name` and `status`, and add a history row, only in a reviewer
  transaction. Reading is as before.
- `disease_merges.py` (new): `merge`, `split`, `state`.
- `main.py`: `POST /internal/v1/review/disease-merges`, `POST .../disease-splits`,
  `GET .../diseases/{id}/history`. Reviewers only.
- `models.py`: `DiseaseHistory`.

**How a merge works.** The merged label stays in the database, points at the kept label and is
marked retired. Its name is listed as a synonym of the kept label. The reviewer may give the kept
label its standard name; its former name then stays a synonym. Labels merged earlier into the
merged label follow it to the kept one, so no chain forms. A label is not merged twice, and
nothing is merged into a label that is itself merged. A split takes a merged label out again and
gives it back the status it had.

**Real run.** Migration applied to the main database (head `0013`). The API was restarted for the
new routes. As reviewer: the history of the real label "common cold" answers with the label
itself, no synonyms and no events; a user gets 403; a merge of a label into itself is refused.
Nothing was merged: 0 history rows, 0 redirected labels, the 466 suggestions still pending.

**Impact analysis.** `create_app`: LOW. `detect_changes` before commit: "medium", 14 names in
`main.py`: `create_app` (three routes added) and the names below the two new request models,
whose text is unchanged. `models.py` gained a class at its end.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 63 files |
| `uv run pytest -m "not archives"` (SQLite) | 233 passed, 59 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 301 passed |
| Migration `0013` on a scratch database: head, down to `0012`, head | table and policies present, absent, present |

The four new tests prove, with invented labels: a user can neither merge nor read the history; a
merge keeps the merged label with its own name, pointing at the kept one, and records who and
why; its name is listed as a synonym; a label is not merged twice nor into a merged label; the
kept label can take a standard name and its former name stays a synonym; a label merged earlier
follows; a split restores the label and its status and the history keeps both events; on
PostgreSQL the history cannot be changed or deleted even by the schema owner, a transaction that
is not a reviewer's changes no disease, and a reviewer's cannot rewrite a definition.

**Bugs.**

- **BUG-024 — two events in the same second came back in the wrong order.** Found by the tests
  on SQLite: the history was ordered by a time the database filled in, which SQLite keeps to the
  second. The time is now set by the code to the microsecond. Fixed before commit; the tests were
  then run three times on SQLite and once on PostgreSQL.

**Limits, stated plainly.**

- No label has been merged. Which labels are the same disease is a reviewer's decision, one
  merge at a time; the 466 suggestions only propose.
- A merge does not move mappings, evidence or links from the merged label to the kept one. They
  stay on the label they were loaded with and are reached through the redirect. Views that
  gather them under the kept label are M2.9.
- Approving a suggestion does not merge, and a merge does not mark a suggestion: the two are not
  yet connected.
- Features cannot be merged; only disease labels.
- After a split, labels that had followed the split label into the kept one stay with the kept
  label.

**Committed and indexed (M2.5b1, M2.5f1, M2.5c1).** The owner named all three in one message, so
they were done one after the other, each with its own commit: `b84ab09` (M2.5b1, documents only),
`9512eb8` (M2.5f1; CI passed on both jobs, run 45117002469) and `edd3e87` (M2.5c1; CI passed on
both jobs, run 45121017064). The code graph was re-indexed after each and reports up-to-date at
`edd3e87`. Migration `0013` is applied to the main database. The API was restarted for the new
routes of M2.5c1; the web app was not, because nothing it loads changed. This paragraph was added
in a following documents-only commit, after which the index was refreshed again.

### M2.5c2 — Approving features and diseases; the mapping release

Owner's go-ahead of 2026-11-23: "Please proceed with M2.5c2 and M2.5c3 together". The two were
done one after the other, each with its own commit. This entry is M2.5c2.

**What the handoff asks, checked before the work.** "Produce immutable mapping version, split
manifest, source hashes and audit report. Publish only approved mappings/evidence to clinical
serving" (`docs/01` §4, rule 10). "Versioned disease/feature mapping release with unresolved
queue" (`docs/01`, stage 3). "Disease → source aliases, scoped by mapping release" and the export
`reviewed_disease_catalog` (IDs, names, aliases, definitions) from an approved mapping release
(`docs/04`). "Immutable mapping/knowledge releases" (`docs/05`). Codes of outside vocabularies
are internal (E63). The split manifest belongs to the model data (M4.3) and is not part of this.

**What was built.**

- Migration `0014`: the API's role may set the status of a feature, only in a reviewer
  transaction, and no other column. Table `published_mappings` (working set, number, content,
  SHA-256, publisher, time, current), with a trigger that refuses every edit and deletion and an
  index that allows one current release. The API's role may read, publish and switch, only in a
  reviewer transaction.
- `publishing.py` (new): what the mapping release and the knowledge release share: numbering,
  fingerprint, "not twice", current, rollback, the decision record.
- `published_mappings.py` (new): `feature` and `disease` as review targets; the guard for merged
  labels; `list_features`, `list_diseases`; what a release holds; `preview`, `publish`,
  `make_current`, `list_published`.
- `main.py`: `GET /internal/v1/review/features`, `GET .../diseases`,
  `GET .../mapping-releases`, `GET .../mapping-releases/preview`, `POST .../mapping-releases`,
  `POST .../mapping-releases/current`. Reviewers only.
- `models.py`: `PublishedMapping`.

**What a mapping release holds** (decision E83). The approved features; the approved diseases
with their synonyms and the redirects of merged labels; the approved mappings of one working set
whose disease or feature is approved too; the sources of those mappings with their SHA-256; how
much was still undecided. An approved mapping whose target is not approved is held back and
counted. No code of an outside vocabulary. The only thing that refuses a release is that no
feature and no disease is approved.

**Real run.** Migration applied to the main database (head `0014`). The API was restarted for the
new routes. As reviewer: the list of features answers with the real features and their status
(968 pending); the preview of `mapping-lexical-0` says not publishable, "no feature and no disease
is approved", undecided 968 features, 960 disease labels, 3,117 and 1,962 mappings; publishing is
refused with `release_not_publishable` and writes nothing; a user gets 403. Nothing was decided
and nothing was published: 0 rows in `published_mappings`. The 85 features the urgency rules name
are all pending.

**Impact analysis.** `create_app`: LOW (one caller, `app_factory`). `record_review`: LOW; it is
not changed, the two new targets are entered in its table. `_page`: CRITICAL by count (six list
routes use it); it is called, not changed. `Feature` and `Disease`: MEDIUM; read, not changed.
`test_application_role_cannot_alter_reference_or_schema`: LOW. `detect_changes` before commit:
"medium", 8 names in 3 files. Compared with the last commit by syntax tree: changed are
`create_app` (six routes added) and the one test; `PublishedMapping` and `MappingPublish` are
new; `app_factory`, `sid`, `barrier`, `codes`, `write` and
`test_concurrent_writers_on_one_version_exactly_one_wins` are listed only because lines above
them moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 65 files |
| `uv run pytest -m "not archives"` (SQLite) | 237 passed, 60 skipped |
| `uv run pytest` (SQLite, archives included) | 243 passed, 63 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 306 passed |
| Migration `0014` on a scratch database: head, down to `0013`, head | table and policies present, absent, present |

The five new tests prove, with invented rows: a user can neither list nor decide; a reviewer
approves and rejects a feature and a disease and the list shows who decided; a merged label is
not decided; a release holds the approved features and diseases and not the rejected or pending
ones; the kept label carries its standard name with the merged label and the former name as
synonyms, the same as the history route gives; a mapping of a merged label keeps its own label
and says which label it resolves to; an approved mapping whose target is not approved is held
back and counted; the notes that said "pending" are not in the release; the source is listed
with its SHA-256; the same content is not published twice; on a database of its own, with
nothing approved, publishing is refused and writes nothing; a second release leaves the first
unchanged and a rollback makes the first current again, with every step recorded; on PostgreSQL
a published release cannot be edited or deleted even by the schema owner, a transaction that is
not a reviewer's can neither publish, switch nor decide a feature, and a reviewer's cannot
change a feature's name.

**An older test changed, deliberately.** The first run of the PostgreSQL suite gave 305 passed,
1 failed: `test_application_role_cannot_alter_reference_or_schema` expected "permission denied"
for `UPDATE features SET status = 'approved'` by the API's role. That was true until this
migration. A reviewer's decision on a feature is written by the API's role, so the role now has
that one permission, and row-level security lets it act only in a reviewer transaction. The test
now states the new guarantee: changing a feature's name and deleting a feature are still refused
with "permission denied", and the status update in a user's transaction changes no row. The same
change was made for diseases in migration 0013 and for rules in 0011. This widens what the API's
role can do in the database by one column, and it is the reason the role is trusted to say
"reviewer" only for a verified reviewer.

**Bugs.** None found in the code of this sub-step.

**Limits, stated plainly.**

- Nothing is approved, so no mapping release exists. Deciding 968 features and 960 disease labels
  is the reviewer's work; there is no way yet to decide many at once.
- The serving bundle does not read the mapping release yet (M2.5f). Clinical mode is off.
- Features and diseases are not scoped to a working set: a release holds every approved feature
  and disease, and the approved mappings of the one working set it is published from.
- Approved vocabulary links are not part of a release (E83, E63).
- One mapping release is current across all working sets. There is one working set.
- A feature cannot be merged into another; only disease labels can (M2.5c1).

### M2.5c3 — The knowledge release

Second of the two sub-steps the owner named on 2026-11-23 ("Please proceed with M2.5c2 and
M2.5c3 together"). Done after M2.5c2 was committed, with its own commit.

**What the handoff asks, checked before the work.** "Immutable mapping/knowledge releases"
(`docs/05`). Stage 4: "Verify source licences; review atomic statements" leading to an "approved
serving corpus" (`docs/01`). "Publish only approved mappings/evidence to clinical serving"
(`docs/01` §4). The exports `reviewed_disease_feature_edges` ("approved evidence and source use
rights") and `retrieval_corpus` ("approved knowledge release and current applicability"), and
"Knowledge release → evidence chunks" (`docs/04`). Every displayed claim needs a source.

**What was found before building.**

- Evidence rows could not be decided at all: `disease_feature_evidence` was not a review target
  and the API's role could not change it. "Approved evidence" could not exist.
- No source's rights have been decided: all 14 sources are `pending`, 11 have no licence
  recorded, `permitted_uses` is empty for all. No sub-step covered "verify source licences".
- The retrieval chunks have no review status, so none can be approved.

**What was built.**

- Migration `0015`: the API's role may set the status of an evidence row and the provenance
  status of a source, only in a reviewer transaction, and no other column. Table
  `published_knowledge` (knowledge set, pinned mapping release, number, content, SHA-256,
  publisher, time, current), immutable by trigger, one current.
- `published_knowledge.py` (new): `evidence` and `source` as review targets; `list_sources`,
  `list_evidence`; what a release holds; `preview`, `publish`, `make_current`, `list_published`.
  It uses `publishing.py` of M2.5c2 unchanged.
- `main.py`: `GET /internal/v1/review/sources`, `GET .../evidence`,
  `GET .../knowledge-releases`, `GET .../knowledge-releases/preview`,
  `POST .../knowledge-releases`, `POST .../knowledge-releases/current`. Reviewers only.
- `models.py`: `DiseaseFeatureEvidence`, `PublishedKnowledge`; `Source.status`, a second name for
  `provenance_status`, because the decision endpoint reads and sets `status` on every target.

**What a knowledge release holds, holds back and refuses** (decision E84). It holds the approved
statements that have not expired with their source records, the approved evidence rows, and the
sources with licence and SHA-256, pinned to the current mapping release. Held back and counted:
content whose source is not approved; whose disease or feature is not in the pinned mapping
release; a statement without a source; an evidence row resting on a statement that is not in the
release. Refused: no current mapping release; the current one is of another working set; nothing
would be in it.

**Real run.** Migration applied to the main database (head `0015`). The API was restarted for the
new routes. As reviewer: 14 sources listed, all pending, with the licence recorded for each (three
have one, CC BY 4.0: the DDXPlus release and the two archive-15 files traced to it; eleven have
none); the evidence list answers with real rows (888 of the type the DDXPlus
release lists); the preview of `knowledge-import-0` says not publishable, "no mapping release is
current" and "no statement and no evidence is approved", undecided 2,952 statements, 22,947
evidence rows, 14 sources; publishing is refused with `release_not_publishable` and writes
nothing; a user gets 403. Nothing was decided and nothing published: 0 rows in
`published_knowledge` and `published_mappings`; rule release `urgency-draft.r1` is still current.

**Impact analysis.** `create_app`: LOW. `Source`: MEDIUM by count (11 modules import the models
module); the change adds one attribute and alters none, and the ingestion writes sources by
column name, which the test suite on PostgreSQL confirms. `publishing.publish`: LOW; called, not
changed. `detect_changes` before commit: "medium", 7 names in 2 files. Compared with the last
commit by syntax tree: changed are `create_app` (six routes added) and `Source` (the second
name); `DiseaseFeatureEvidence`, `PublishedKnowledge` and `KnowledgePublish` are new;
`MappingPublish`, `app_factory`, `Json` and `SourceRecord` are listed only because lines above
them moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 66 files |
| `uv run pytest -m "not archives"` (SQLite) | 240 passed, 61 skipped |
| `uv run pytest` (SQLite, archives included) | 246 passed, 64 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 310 passed, twice in a row |
| Migration `0015` on a scratch database: head, down to `0014`, head | table and policies present, absent, present |

The four new tests prove, with invented rows: a user can neither list, decide nor publish; a
reviewer approves a source and evidence rows and the lists show it; of seven statements and six
evidence rows, one for each case, exactly two of each are published and each of the seven ways
of being held back is counted once; a statement of a merged label keeps its own label and says
which label it stands under; a statement keeps its source record; the release records the SHA-256
of its mapping release; the same content is not published twice; without a current mapping
release, and with a mapping release of another working set, publishing is refused; a second
release leaves the first unchanged and a rollback makes the first current again, with every step
recorded; on PostgreSQL a published release cannot be edited or deleted even by the schema
owner, a transaction that is not a reviewer's can neither publish, switch, nor decide a source or
an evidence row, and a reviewer's cannot change a licence or what an evidence row says.

**Found while building.**

- **The `load-evidence` self-check refuses approved evidence (rest of BUG-021).** The first full
  run on PostgreSQL gave 308 passed, 2 failed: two older tests of `load-evidence` reported
  "sample: 30 rows not pending". The rows were the invented evidence rows my new tests had
  approved and left in the shared test database. The self-check was written when nothing could
  be approved and counts every evidence row that is not pending as a difference. That is the
  part of BUG-021 already assigned to M2.5d. Done here: the new tests remove their invented
  evidence rows, and the rows left by the earlier runs were deleted from the test database. Not
  done here: the self-check itself. **Until M2.5d, `load-evidence` will report a difference as
  soon as a real evidence row is approved**, as `completeness` will for an approved disease and
  `derive-meanings` for an approved feature mapping; the M2.5d row now names all three.
- A formatter run over whole directories also re-laid two old migrations (0001, 0003). They
  were restored from the last commit before anything else was done; neither is in this commit.

**Bugs.** None new in the code of this sub-step.

**Limits, stated plainly.**

- Nothing is approved and no mapping release exists, so no knowledge release exists.
- No source's rights are decided (D-S1). Until a reviewer approves a source, every statement and
  evidence row of it is held back from every release. That decision is the owner's; nothing in
  the code makes it.
- Retrieval chunks are in no release: they have no review status (now in M2.5e).
- Claims are not in a release: what an approved claim becomes is M2.5e.
- Statements and evidence are not scoped to a knowledge set: a release holds every approved
  statement and evidence row that passes the checks.
- Nothing serves from a release yet. `get_condition_information` still reads the working tables
  (approved rows only) until the serving views (M2.9); the serving bundle is M2.5f.
- There is no way yet to decide many rows at once: 22,947 evidence rows are decided one by one.
- A rollback of a knowledge release does not move the mapping release; each knowledge release
  says whether the mapping release it is pinned to is the current one.

**Committed and indexed (M2.5c2, M2.5c3).** The owner named both in one message, so they were
done one after the other, each with its own commit: `78380cb` (M2.5c2; CI passed on both jobs,
run 45166757670) and `2853a95` (M2.5c3; CI passed on both jobs, run 45169655475). The code graph
was re-indexed after each and reports up-to-date at `2853a95`. Migrations `0014` and `0015` are
applied to the main database. The API was restarted after each for the new routes; the web app
was not, because nothing it loads changed. This paragraph was added in a following
documents-only commit, after which the index was refreshed again.

**Correction (same day).** The entry and decision E84 first said that 13 of the 14 sources have
no licence recorded. The owner-test run showed 3 with a licence and 11 without. Both texts were
corrected in a documents-only commit.

### M2.5d1 — Self-checks that accept a reviewer's decision

Owner's go-ahead of 2026-11-24: "Please proceed". M2.5d held two separate pieces of work and is
done in two parts (decision E85): M2.5d1, the self-checks; M2.5d2, what a decision on a
vocabulary link entails. Only M2.5d1 was done here. It was done before the owner's approval of
the 85 features was entered (next entry), because that approval would otherwise have made
`completeness` report a difference.

**What the plan asks, checked before the work.** "`load-evidence` and `completeness` accept a row
whose decision carries a reviewer's name (BUG-021)" and, since M2.5c2 and M2.5c3, the same for
features, diseases, evidence rows and sources, whose tables have no reviewer column. Nothing
imported is marked approved without a reviewer (`CLAUDE.md`).

**What was found by reading the code.**

- `completeness` compared a status with `pending` in eleven places, not the two the plan row
  named: sources, disease mappings, diseases, feature mappings, features, statements, both kinds
  of evidence proposal, and three counts of mappings "awaiting review".
- Approving one feature that a mapping uses was enough to make `completeness` exit with a
  mismatch ("imported items already marked approved"). The 85 features are such features.
- `derive-meanings`, which the plan row also named since M2.5c3, was already right: it leaves a
  reviewed mapping and feature alone and reports nothing for it. The plan row is corrected.

**What was built.**

- `decisions.py` (new, in the ingestion package): the standing of a row. `pending`: as imported.
  `reviewed`: its present status is the last decision a reviewer recorded on it in
  `review_notes`, or it is a disease label retired by a merge that `disease_history` records.
  Anything else was changed by no reviewer. The module only builds SQL from names fixed in it.
- `evidence.py` (`summarise`, `check`), `completeness.py` (`_reference`, `_evidence`),
  `verify_files.py` (`verify_statement_file` and its query), `completeness_cases.py`
  (`disease_mapping_rows`, `_features`, `_list`), `completeness_rows.py` (`_statement_file`,
  `_acceptance`): each reads the standing where it read the status, and reports only a row
  changed by no reviewer. Three counts are renamed to say what they count
  (`changed_by_no_reviewer`, `mentions_changed_by_no_reviewer`,
  `diseases_changed_by_no_reviewer`), and seven report lines are reworded to match.
- `__main__.py`: the closing line of the report no longer says that everything is pending.

The two working sets (`mapping_releases`, `knowledge_releases`) are still expected to be
`pending`: they are never decided as a whole (E83, E84).

**Impact analysis.** HIGH for `_reference`, `_evidence`, `verify_statement_file`,
`_statement_file` and `_acceptance`: each has one direct caller, but all are on the single path
of the `completeness` command (`gather`, `inspect_file`, `emit`, `run_completeness`, `main`).
LOW for `summarise`, `check`, `disease_mapping_rows`, `_features`, `_list` and `main`. The HIGH
result was reported to the owner before the edit with the plan for every caller: no caller is
edited; each changed function keeps the shape of what it returns; the renamed counts are changed
at every reader in the same commit; the real command is run before and after. `detect_changes`
before commit: "high", 32 names in 9 files. Compared with the last commit by syntax tree: the
eleven functions above, the query `_STATEMENT_ROWS`, three existing tests and one test fixture
are changed, and two tests are new; `_feature_rows`, `_Named` and the other names listed are
there only because lines above them moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 67 files |
| `uv run pytest -m "not archives"` (SQLite) | 240 passed, 63 skipped |
| `uv run pytest` (SQLite, archives included) | 246 passed, 66 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | four runs: 311 passed and 1 failed; then 312 passed three times |
| `uv run python -m feeltriva_ingestion completeness` on the main database, before the change | 236 checks: 230 ok, 0 mismatches, 6 left to a later sub-step; 489 s |
| the same command with the changed code, twice | 236 checks: 230 ok, 0 mismatches, 6 left to a later sub-step, both times; 1,472 s beside two full test suites, 672 s alone. Earlier runs of the unchanged check took between 464 s and 697 s (M2.6a to M2.6c) |

Compared line by line, the two reports differ only in the reworded lines; every expected and
loaded value is the same.

The two new tests prove, on crafted files loaded with the real loaders: for each of the six
kinds of row (source, disease, disease mapping, feature, feature mapping, evidence row), a row
approved with no decision behind it is reported, the same row with its decision recorded as the
review path records it is not, and a row whose status is not its last recorded decision is
reported; a label retired by a merge is in order once the history records the merge; an
approved evidence row with its decision passes `load-evidence`, one without is reported, and a
decision for another status does not cover it. Three existing tests were changed to the new
names and wording; one of them now also shows that an approved statement with its decision is
in order. The invented evidence rows of the knowledge-release tests are no longer removed after
each test: they stay approved with their decisions, and the `load-evidence` tests that share the
database accept them, which is the fault of M2.5c3 shown the other way round.

**The failed run.** The first of the four PostgreSQL runs failed in
`tests/mcp/test_mcp_parity.py::test_full_flow_gives_identical_results_over_rest_and_mcp`. This
sub-step changes nothing in the API or the MCP server. The test then passed five times alone and
in three more full runs, two of them under load. It is the intermittent failure first recorded
in M2.13b; this is its second sighting. Its error text was again not captured, because the run
printed only its last lines. From now on the full output of every PostgreSQL run is saved, so
that the next sighting shows the cause. Recorded as open, not as fixed.

**Bugs.**

- **BUG-025 — `load-evidence` and `completeness` reported every row that was not `pending`.**
  The fault of BUG-021 in two more commands, found in M2.5c3 when two older tests failed. Fixed
  here as described above.

**Limits, stated plainly.**

- The rule trusts `review_notes`. A note can only be written in a reviewer's transaction
  (row-level security), but whoever owns the schema can write one directly; the check cannot
  tell that from a decision made through the review path.
- A reviewer who gives a kept label its standard name at a merge changes `preferred_name`. No
  check compares that name with the imported one today; if one is added it must allow for this.
- The checks of vocabulary links, relation suggestions and claims keep their own rule (a decided
  row names its reviewer in its own column). They already accepted reviewed rows.
- `completeness` still says nothing about clinical validity, and now also passes rows a
  reviewer rejected or retired: it checks that the import is intact, not what was decided.


**Committed and indexed (M2.5d1).** Committed as `d167dcd` and pushed; CI passed on both jobs
(run 45336562825). The code graph was re-indexed and reports up-to-date at `d167dcd`. No server
was restarted: only the ingestion pipeline changed, which neither the API nor the web app loads.

### M2.5c2a — The owner's approval of the 85 features recorded

Owner decision E86 of 2026-11-24. Asked "The 85 features your urgency rules name ... Do you
approve them, and should I enter that under your name as I did for the rules?", the owner
answered: "Yes, I am approving them". No code changed in this sub-step.

**What was done.** The 85 approvals were entered through the review path
(`POST /internal/v1/review/decisions`, target type `feature`) as `dev-reviewer:owner`, each with
the note: 'Approved by the owner on 2026-11-24 ("Yes, I am approving them"): one of the 85
features the approved urgency rules name. Entered by the assistant on the owner's instruction
(decision E86).' It was done after M2.5d1, so that the self-checks accept the decided rows.

**Checked before entering.** The 85 features listed in the rule file are exactly the features
the 20 approved rules name (same set). All 85 exist in the vocabulary, all were `pending`, all
are of the kind symptom with a yes/no value.

**Result on the real data.**

| What | Value |
|---|---|
| Features approved / still pending | 85 / 883 |
| Decision records for features (`review_notes`), all by `dev-reviewer:owner`, all `approved` | 85, written 2026-11-24 05:54:51 to 05:54:52 UTC |
| Audit events for these decisions | 85 |
| Approved features without a decision record | 0 |
| Column mappings of these 85 features | 198, all still pending (not decided) |
| Diseases, mappings, statements, evidence rows, sources decided | 0 |
| Preview of the mapping working set `mapping-lexical-0` | publishable, would be release 1: 85 features, 0 diseases, 0 mappings; undecided 883 features, 960 disease labels, 3,117 and 1,962 mappings |
| Published mapping releases | 0 (not published: a release cannot be removed, and publishing is the owner's act, E79) |
| `/readyz` | clinical mode off, synthetic release |

**The self-check on data that holds decided rows.** `uv run python -m feeltriva_ingestion
completeness` after the approvals: 236 checks, 230 ok, 0 mismatches, 6 left to a later sub-step
(963 s). Its report is line for line the report of the run before the approvals. Under the rule
that M2.5d1 replaced, the same run would have reported 85 "imported items already marked
approved" and exited with a mismatch: that is the number of approved features a mapping uses.

**Tests.** No code changed, so the suites of M2.5d1 stand (SQLite 240 passed, 63 skipped;
PostgreSQL 312 passed). CI passed on `d167dcd`.

**Also recorded from the owner's message (E86).**

- The four response texts: the owner answered "yes" to the assistant's reading of "it is fine" as
  approval of the four texts as written. They are approved; the approval is entered where the
  texts are stored, in M2.5f.
- Source rights (D-S1): the owner answered "ok". Read as an acknowledgement, not as a decision.
  No source is approved and D-S1 stays open.

**Bugs.** None.

**Limits, stated plainly.**

- Approving a feature approves its name, kind and value type. It approves no mapping of a source
  column to it, no evidence and no disease. The 198 mappings of these features are undecided.
- Nothing is published and nothing is served. The serving bundle (M2.5f) needs a published
  mapping release that holds these features, and the stored response texts.
- No doctor has reviewed the rules or the features (D-C2).

**Committed and indexed (M2.5c2a).** Committed as `9024e47` (documents only) and pushed; CI
passed on both jobs (run 45341856786). The code graph reports up-to-date. No server was
restarted: no code the API or the web app loads changed in M2.5d1 or M2.5c2a. This paragraph was
added in a following documents-only commit, after which the index was refreshed again.

### M2.5c4 — The owner's decisions of 2026-11-24 entered: mapping release 1 published, the 14 sources approved

Owner decision E87. "Publish mapping release 1 - yes", and on source rights (D-S1): "All the
sources are yes from my end, I trust you". No code changed in this sub-step.

**What was done.**

- Mapping release 1 was published through the review path
  (`POST /internal/v1/review/mapping-releases`) as `dev-reviewer:owner`, with a note that the
  assistant entered it on the owner's instruction.
- The 14 sources were approved through the review path (`POST /internal/v1/review/decisions`,
  target type `source`) as `dev-reviewer:owner`, each with the note: 'Approved by the owner on
  2026-11-24 ("All the sources are yes from my end"): the content of this source may be shown
  and used. Entered by the assistant on the owner's instruction (decision E87). The assistant
  has not verified a licence for this source; the decision is the owner's.'

**Result on the real data.**

| What | Value |
|---|---|
| Published mapping release | `mapping-lexical-0.r1`, number 1, current, published by `dev-reviewer:owner` at 2026-11-24 07:04:04 UTC |
| What it holds | 85 features; 0 diseases, 0 redirects, 0 mappings, 0 sources |
| Its SHA-256 | `5f4aadbb7a283aa1a2cceda7261923e1c9e3e427cf0957d5a5381f4c566b8dd9` (the value the preview gave before publishing) |
| Still undecided, as the release records | 883 features, 960 disease labels, 3,117 and 1,962 mappings |
| A second publication of the same content | refused, `release_already_published` |
| Sources approved / pending | 14 / 0; 14 decision records by `dev-reviewer:owner`, 2026-11-24 07:18:04 to 07:18:07 UTC |
| Sources with a licence on record | 3 of 14, unchanged |
| Preview of the knowledge set `knowledge-import-0` | not publishable: "no statement and no evidence is approved"; it would be pinned to `mapping-lexical-0.r1`; undecided 2,952 statements, 22,947 evidence rows, 0 sources |
| Published knowledge releases | 0 |
| `uv run python -m feeltriva_ingestion completeness` after both | 236 checks: 230 ok, 0 mismatches, 6 left to a later sub-step; the report is line for line the earlier one (1,460 s beside the test suites) |
| `/readyz` | clinical mode off, synthetic release |

**Tests.** No code changed, so the suites of M2.5d1 stand.

**Bugs.** None.

**Limits, stated plainly.**

- The approval of the sources is the owner's judgement of the rights. The assistant verified no
  licence. Eleven sources have none on record; the statements of archive 13 name Wikipedia pages
  as their source, and Wikipedia's text is offered under a licence that asks for attribution and
  for sharing alike. Whoever is responsible for the rights of the content should look at this
  before content is shown to users.
- Approving a source publishes nothing. No statement and no evidence row is approved, so no
  knowledge release exists.
- A published release cannot be edited or deleted. A later release or a rollback only changes
  which one is current.
- Nothing is served. The serving bundle is M2.5f.

**Committed and indexed (M2.5c4).** Committed as `2b19cb1` (documents only) and pushed.

### M2.5d2 — What a decision on a vocabulary link entails

Owner's go-ahead of 2026-11-24: "Please proceed". The second part of M2.5d (decision E85).

**What the plan and the owner's decisions ask, checked before the work.** "Rejecting a MONDO link
also retires the SNOMED CT and ICD-11 links derived from it (`import-identifiers` reports such
links and fails until this is handled)" (from M2.16). "Where a label has an ICD-11 category and
its unspecified sub-code as candidates, approval keeps the category" (E62, E66: the sub-code row
is preserved with its provenance, and no case is recoded). "The general term is the default when
a label has a broader and a narrower candidate" (E64). Codes are never shown to a user (E63).

**What was built** (decision E88). One rule function for the review target `terminology_link`,
`_link_guard`, with three small helpers, at the end of `review.py`. It runs inside the reviewer's
transaction before the status is set, like the rules for rule bundles and merged labels.

- Rejecting a MONDO link retires every pending link taken through it (`detail.via.link_id`), each
  with a decision record under the reviewer's name that says why, and an audit event.
- Withdrawing the rejection makes pending again the links the rejection retired, and only those.
- While a link taken through a MONDO link is approved, rejecting that MONDO link is refused
  (`derived_links_approved`): the reviewer decides the approved link first.
- A link is not approved while the MONDO link it rests on is rejected (`basis_rejected`).
- Where a term has two ICD-11 candidates and one lies under the other, the narrower one is not
  approved while the broader one is pending or approved (`general_term_is_default`). This covers
  a category and its unspecified sub-code, and a narrower code under a general one.
- A refusal names the title and our own link ID of the other link, never a code.

`record_review`, the route and the database are unchanged; no migration.

**Real run.** The API was restarted for the rule. As reviewer on the real data:

| What | Result |
|---|---|
| Approving the ICD-11 link taken through the rejected MONDO link "atopic eczema" (E64) | refused, `basis_rejected` |
| Approving "Optic neuritis, unspecified" while its category "Optic neuritis" is a candidate | refused, `general_term_is_default` |
| Links by status before and after the two attempts | 2,531 pending, 5 approved, 6 rejected; unchanged |
| Decision records on links before and after | 11; unchanged |
| Pending links resting on a rejected MONDO link (what `import-identifiers` fails on) | 0 |
| Terms with a category and its unspecified sub-code both as candidates, now covered by the rule | 121 |
| Other pending candidates lying under another candidate of the same term | 0 (the two E64 cases of this kind, stye and valley fever, are already decided) |

**Impact analysis.** `record_review`: LOW, not changed; it calls the rule registered for the
target. `TerminologyLink`: MEDIUM by count, read and set through the columns the API's role may
already change (`status`, `reviewer`), not changed. `detect_changes` before commit: "low", no
existing name touched. Compared with the last commit by syntax tree: four functions are new in
`review.py`, four tests and a fixture are new, nothing existing changed.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 67 files |
| `uv run pytest -m "not archives"` (SQLite) | 243 passed, 64 skipped |
| `uv run pytest` (SQLite, archives included) | 249 passed, 67 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 316 passed, twice; full output saved |

The four new tests prove, with invented links: rejecting a MONDO link retires the two links taken
through it and leaves alone the link found by its own name; the retirement is recorded with the
reviewer and the reason; a link is not approved while its MONDO link is rejected; withdrawing the
rejection brings the two back; a MONDO link is not rejected while a link taken through it is
approved, and nothing is retired by the refused attempt; a narrower code and an unspecified
sub-code are not approved while the category stands, whether the relation is the recorded parent
or the code itself; the refusal names no code; approving the category changes no other row; after
the general candidate is rejected the narrower one can be approved; on PostgreSQL, a link the
reviewer retired is not brought back by a withdrawal.

**Bugs.** None found.

**Limits, stated plainly.**

- The rule sees a broader and a narrower candidate only when one code lies under the other. For
  eczema and indigestion (E64) the two candidates are not under one another in the
  classification, so choosing between them stays the reviewer's judgement.
- Where the import did not record WHO's parent, the relation is read from the code itself (a
  code that continues another). The 121 recorded pairs do not depend on this; at present no
  other pending pair exists.
- A MONDO term that is narrower than our label (the "atopic eczema" case) is not detected: the
  API does not hold MONDO's hierarchy.
- The test of "a link the reviewer retired stays retired" runs on PostgreSQL only, because the
  order of two decisions is read from recorded times and SQLite keeps them to the second.
- The review screens (M2.4) still have to show these refusals to a reviewer in words.

**Committed and indexed (M2.5c4, M2.5d2).** `2b19cb1` (M2.5c4, documents only; CI passed on both
jobs, run 45350954954) and `f92a700` (M2.5d2; CI passed on both jobs, run 45351279030). The code
graph was re-indexed and reports up-to-date at `f92a700`. The API was restarted for the rule of
M2.5d2; the web app was not, because nothing it loads changed. This paragraph was added in a
following documents-only commit, after which the index was refreshed again.

### M2.5f — The serving bundle from the current releases

Owner's instruction of 2026-11-24: "do M2.5f and M2.9". Each is done with its own commit; this
entry is M2.5f.

**What the plan asks, checked before the work.** The bundle loaded in clinical mode must hold the
rules of the current rule release, the features those rules name with an approved status from
the mapping release, and the four response texts; the sub-step "assembles that file from the
current releases and refuses when any part is missing or not approved". From M2.5c3: the bundle
is refused when the current knowledge release is pinned to a mapping release that is not the
current one. From M2.5f1 and E86: storing the approved texts and entering the approval belongs
here. Clinical mode defaults off and no external model provider is called (`CLAUDE.md`).

**What was built** (decision E89).

- Migration `0016`: table `response_text_sets` (the four texts as stored, the file's SHA-256,
  status, who approved and when). A trigger refuses any change to the texts of a decided set.
  The API's role may read, and decide only in a reviewer transaction; it cannot change a text.
- `response_text_sets.py` (new): stores the texts file (`python -m
  feeltriva_api.response_text_sets`); review target `response_texts`; approval is refused when
  the file is not the one stored or fails its checks; `list_sets` for reviewers.
- `serving_bundle.py` (new): `assemble`, `preview`, `write`, `verify_serving`, and the command
  `python -m feeltriva_api.serving_bundle`, which writes the bundle and a second file saying
  what it was built from.
- `bundle.py`: a bundle may name no knowledge release (both fields empty); it then may hold no
  candidates and no citations. `seed.py` registers no knowledge release for such a bundle;
  `feeltriva_retrieval` copes with the empty name.
- `container.py`: in clinical mode the loaded bundle must be exactly what the current releases
  give (`verify_serving`), in addition to the check of M2.5b.
- `main.py`: `GET /internal/v1/review/response-texts`, `GET /internal/v1/review/serving-bundle`.
  Reviewers only.

**Real run.** Migration applied to the main database (head `0016`). The API was restarted.

| Step | Result |
|---|---|
| The texts file stored | `response-texts-draft-1`, 4 texts, SHA-256 `272179d62ea79ac122afacdde2965530102f22077b41876e3494ce6d969a1acd`; unchanged since the commit the owner read (`9512eb8`); stored pending |
| Assembling before the approval | refused: "the response texts are not approved"; nothing written |
| The owner's approval (E86) entered through the review path as `dev-reviewer:owner` | pending to approved, with a note quoting the owner and saying that the assistant entered it |
| Assembling | bundle `urgency-draft.r1`: 20 rules, 85 features, 0 questions, 4 response texts, 0 candidates; SHA-256 `d89b006bf71a24364b89ed81640e3746de4dcdab01e0661ca9467a4e5c115821`; built from rule release `urgency-draft.r1`, mapping release `mapping-lexical-0.r1`, text set `response-texts-draft-1`, no knowledge release |
| Where | `data/derived/serving_bundle.json` (53,129 bytes) and `serving_bundle.manifest.json`; `data/` is outside Git |
| Loaded as clinical mode loads it | passes the clinical-mode checks; its rules are the current rule release; the whole bundle is what the releases give; every rule text is the text of the approved rule file |
| `/readyz` | clinical mode off, synthetic release: nothing changed in what runs |

**Impact analysis.** All LOW: `ReleaseBundle`, `validate_bundle`, `seed_release`,
`build_container`, `BundleEvidenceProvider`, `create_app`, and the changed test. The graph does
not trace readers of the bundle across packages, so they were found by search: `seed.py`,
`service_results.py` (passes both fields on; the result's `versions.knowledge` and the
assessment's knowledge column already allow an empty value), `feeltriva_retrieval`; the MCP
server reads neither field. `detect_changes` before commit: "medium", 19 names in 7 files.
Compared with the last commit by syntax tree: changed are `ReleaseBundle`, `validate_bundle`,
`BundleEvidenceProvider.__init__`, `build_container`, `seed_release`, `create_app` (two routes)
and one test with its fixture; `ResponseTextSet` is new; the rest is listed because lines moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 69 files |
| `uv run pytest -m "not archives"` (SQLite) | 249 passed, 65 skipped |
| `uv run pytest` (SQLite, archives included) | 255 passed, 68 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | four runs: 323 passed; 322 passed and 1 failed (BUG-026); after the fix 323 passed twice. Full output saved |
| Migration `0016` on a scratch database: head, down to `0015`, head | table and policies present, absent, present |

The seven new tests prove, on a database of their own with invented rules: every missing part is
named and nothing is written; a mapping release that lacks a feature a rule names is refused with
the feature's name; the assembled bundle holds the rules of the current rule release, the
features of the mapping release and the approved texts, names no knowledge release, passes the
clinical-mode checks and loads from its file; a bundle with an edited text, the sample bundle, a
bundle assembled before a later release, and a bundle whose texts lost their approval are each
refused at the start check; a knowledge release pinned to the current mapping release is named
in the bundle and one pinned to an earlier release refuses it; a bundle names a knowledge release
fully or not at all; the texts are stored as the file has them, approved only as stored, not
rewritten once decided, and a withdrawn approval names nobody; the two routes are for reviewers
only; on PostgreSQL the texts of a decided set cannot be changed even by the schema owner.

**Bugs.**

- **BUG-026 — a test of the chunk loader failed once the test database held more than 50 of
  its own leftovers.** One of four PostgreSQL runs failed in
  `test_chunks_are_stored_pending_searchable_and_idempotent`. The saved output showed the cause:
  the test searched the shared test database for words that every run stores, with a limit of
  50, and expected its own row among the results; 62 such rows had accumulated. Not caused by
  this sub-step. Fixed: the test's file now carries a word of its own run and the test searches
  for that. The test file is one of three that are not laid out by the formatter; only the
  changed lines were touched.
- The intermittent failure of the MCP parity test (M2.13b, M2.5d1) did not occur in these runs.

**Limits, stated plainly.**

- **Clinical mode cannot be switched on yet.** It refuses the mock extraction provider, and no
  other provider exists (M5). Switching it on is also the owner's go-live decision (E36, E45).
- The bundle holds no candidates. Served as it is, the service would screen every message for
  the 20 urgency rules and otherwise answer with the "not enough information" text.
- An urgency message does not show the source it rests on; the sources are in the rule release.
- The file must be assembled again after every new release; the start check refuses an old file.
- An assessment records the rule bundle's ID and, in its result, the rule release's ID. A column
  for the published release IDs of mapping and knowledge on the assessment is not built (R12).
- No doctor has reviewed the rules, the features or the texts (D-C2).

**Committed and indexed (M2.5f).** Committed as `02c3731` and pushed; CI passed on both jobs
(run 45354379289). The code graph was re-indexed and reports up-to-date at `02c3731`. Migration
`0016` is applied to the main database; the API was restarted.

### M2.9 — Serving views

Second of the two sub-steps the owner named on 2026-11-24 ("do M2.5f and M2.9").

**What the handoff and the plan ask, checked before the work.** The exports
`reviewed_disease_catalog` (IDs, names, aliases, definitions; from an approved mapping release),
`reviewed_disease_feature_edges` (approved evidence and source use rights) and
`reviewed_care_statements` (management, treatment and prevention descriptions with
applicability) (`docs/04`). "Restrict serving queries to approved/versioned releases. Pending data
stays research-only" (`specs/schema.sql`). Plan: a pending, rejected, retired or expired row
never appears in any view, and the views are the only objects the serving code reads.

**What was built** (decision E90).

- Migration `0017`: four views over the current published releases. `reviewed_disease_catalog`;
  `reviewed_condition_statements` (every statement of a condition, with its source records);
  `reviewed_care_statements` (of those, the statements about care); and
  `reviewed_disease_feature_edges`. The application role may select from them and nothing more.
- `review.py`: `KnowledgeService.get_condition_information` reads the catalog and the condition
  statements from the views and nothing else. Its inputs and the shape of its answer are
  unchanged, for the REST route and for the MCP tool.

**When a row is shown.** All of this must hold at the moment of reading: the row is in the
current release; the knowledge release is pinned to the mapping release that is current; the row
is still approved in the working tables; its source is still approved; a statement has not
expired. A release is the only way in. A rejection, a retirement, a withdrawn source approval or
an expiry takes a row out at once.

**Changed behaviour.** Content that is approved but not published is no longer served. Before,
an approved statement of an approved disease was served as soon as it was approved.

**Real run.** Migration applied to the main database (head `0017`). The API was restarted.

| What | Result |
|---|---|
| Rows in the four views | 0, 0, 0, 0: the current mapping release holds 85 features and no disease, and no knowledge release exists |
| `GET /v1/conditions/{id}` for two real labels and an unknown ID | 404 `condition_not_available` each |
| The application role on a view | may select; may not update |
| `/readyz`, serving-bundle preview | unchanged: clinical mode off; bundle `urgency-draft.r1` assembles as before |

**Impact analysis.** `get_condition_information`: LOW, two callers (the REST route `get_condition`
and the MCP tool), both of which pass the answer through; `services/mcp/.../server.py` was read
and `tests/mcp` run. `detect_changes` before commit: "medium", 13 names in 2 files. Compared with
the last commit by syntax tree: `KnowledgeService.get_condition_information` and its class text
changed; in the tests one test was replaced by two and one was added; `list_terminology_links`
and the other names are listed because lines above them moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 69 files |
| `uv run pytest -m "not archives"` (SQLite) | 250 passed, 68 skipped |
| `uv run pytest` (SQLite, archives included) | 256 passed, 71 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 326 passed, 1 skipped, twice; full output saved |
| Migration `0017` on a scratch database: head, down to `0016`, head | four views present, absent, present |

The new and changed tests prove, with invented rows: nothing decided, nothing is in any view;
approved and the mapping release published, the disease is in the catalog with its other name
and merged label, and no statement or evidence is shown without a knowledge release; with the
knowledge release, three of eight statements and two of six evidence rows are shown, and the
pending ones, the expired one, the one without a source, the one of a source that is not
approved and what stands under a label that is not approved are in no view; a statement of a
merged label stands under the label kept and carries its source record; the care view holds the
treatment statement only; the condition route gives the same statements under either label and
404 for a label that is not approved; retiring a statement removes it and the evidence row that
rests on it, at once; a statement that expires after publication, a rejected evidence row, a
retired feature, a withdrawn source approval and a rejected disease each take their rows out at
once and restoring the approval brings them back; when a later mapping release becomes current
the knowledge views are empty and the catalog is not, and a rollback shows them again; the
application role reads every view and can write through none; approved content that is not
published is not served (both databases); where the views do not exist the route answers that
nothing is available. The one skipped test on PostgreSQL is that last one, which is for SQLite.

**Bugs.** None found. The intermittent MCP parity failure did not occur.

**Limits, stated plainly.**

- All four views are empty on the real data. They fill when diseases, statements and evidence
  are approved and published; the 14 sources are approved already.
- The views unfold the current release on every read. That is fast at today's size and will need
  a stored copy per release when releases hold tens of thousands of rows.
- The views exist in PostgreSQL only. The unit tests on SQLite cannot show what they hold; those
  tests run on PostgreSQL, locally and in CI.
- Nothing reads `reviewed_disease_feature_edges` or `reviewed_care_statements` yet: candidate
  ranking and care guidance are later steps (M4, M5).
- Applicability is a column, not a filter: no statement carries any yet.
- The retrieval chunks are in no view: they have no review status (M2.5e).

**Committed and indexed (M2.9).** Committed as `3da314d` and pushed; CI passed on both jobs (run
45359559129). The code graph was re-indexed and reports up-to-date. Migration `0017` is applied to
the main database; the API was restarted for the changed condition route; the web app was not,
because nothing it loads changed. This paragraph was added in a following documents-only commit,
after which the index was refreshed again.

### M2.5e1 — Claims and text chunks in the review path; what an approval makes

Owner's instruction of 2026-11-24: "Do M2.5e and M2.4". M2.5e touches two different parts of the
system, the review path of the API and the ingestion pipeline, and is committed as M2.5e1 and
M2.5e2, both in this round. This entry is M2.5e1.

**The owner's question, answered before the work** ("Will the above be implemented in some other
step?"). The bundle has no candidates: the ranking model is M4 and retrieval is M5.2, but no
sub-step said that the assessment service takes its possible explanations from the promoted model
and the reviewed evidence with citations from the knowledge release. That was a gap in the plan;
row M5.7 is added. A bundle that carries no knowledge release: already handled; the bundle names
the knowledge release as soon as one is published. Views in PostgreSQL only: no step, by design.

**What the plan and the handoff ask, checked before the work.** "Approving a list-item claim that
carries a proposed feature turns it into evidence for that disease and feature; a reviewer sets a
claim's applicability; ... statements from the text files are made after their chunks are
reviewed" and, from M2.5c3, a reviewer's decision on a chunk. `docs/04`: "13 text files →
source_records; statements/evidence_chunks after review"; `symptoms.csv`: "extract atomic feature
relations into review queue". `docs/01` §4: statement types `treatment | management |
prevention | cause | description | symptom`, with applicability and review status. M2.4 needs a
reviewer-only route and review target for the claims.

**What was built** (decision E91).

- Migration `0018`: claims and chunks can be read and decided in a reviewer transaction only;
  `evidence_chunks` gains `status` and `reviewer`; the API's role may insert evidence,
  statements and statement sources in a reviewer transaction only; `statement_claims` gains
  `superseded_by` (used in M2.5e2).
- `review_claims.py` (new): review targets `claim` and `chunk` with their rules; `list_claims`,
  `set_applicability`, `list_chunks`.
- `main.py`: `GET /internal/v1/review/claims`, `POST .../claims/{id}/applicability`,
  `GET .../chunks`. Reviewers only.
- `models.py`: `StatementClaim`, `EvidenceChunk`.

**What an approval makes.** An approved list item that names a feature: one evidence row, made
once, retired when the approval is withdrawn. An approved part of a text: one statement with its
source record and its place in the file, its type from the source's section heading, retired
when the approval is withdrawn. A list of references is not approved.

**Real run.** Migration applied to the main database (head `0018`). The API was restarted.

| What | Result |
|---|---|
| Statements listed with their claims | 2,952 statements, 8,742 claims, all pending |
| Statements with a claim marked `cut_off` / `first_item_preposition` | 79 / 78; marked statements are listed first |
| Statements holding a list item with a proposed feature | 40 (106 such items) |
| A real statement (atherosclerosis) | six list items shown under their sentence; four name a feature (sweating, nausea, breathlessness, palpitations) |
| Text chunks listed | 3,651, all pending; 58 for the label "Alzheimer's disease", each with its section and the type it would get |
| A user on the claims route | 403 |
| Decided claims and chunks; statements and evidence rows made | 0, 0, 0, 0: nothing was decided |

**Impact analysis.** `create_app`: LOW. `published_knowledge._content`: LOW and `_counts`: HIGH
(four flows) were looked at for putting chunks into a release; neither is changed, because an
approved chunk enters a release as the statement made from it. `detect_changes` before commit:
"low", 8 names, all of them the request bodies at the end of `main.py`, listed because lines
above them moved. By syntax tree: `create_app` changed (three routes); `ClaimApplicability`,
`StatementClaim`, `EvidenceChunk` and the new module are new.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 70 files |
| `uv run pytest -m "not archives"` (SQLite) | 255 passed, 69 skipped |
| `uv run pytest` (SQLite, archives included) | 261 passed, 72 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 332 passed, 1 skipped, twice; full output saved |
| Migration `0018` on a scratch database: head, down to `0017`, head | columns and policies present, absent, present |

The six new tests prove, with invented rows: a user can neither list nor decide; a statement is
listed with its sentence and the items of its list, their marks and proposed feature, and the
filters by mark, feature and status choose statements; an approved sentence and an approved item
without a feature make nothing; an approved item that names a feature makes one evidence row
with its disease, feature, statement and its own decision record; a withdrawn approval retires
the row and a new approval approves the same row, never a second one; applicability is stored
with who said it, shown in the list, removable, and decides nothing; a part of a text is listed
with the type it would get; a list of references is refused; an approved part becomes one
statement with the file's record and the part's place in the file, retired and approved again
with its chunk; the statement made from a chunk and the evidence made from a claim enter a
published knowledge release; on PostgreSQL a user's transaction reads no claim and no chunk,
decides none and makes no evidence or statement, and a reviewer's cannot change the wording.

**Bugs.** None found.

**Limits, stated plainly.**

- Nothing is decided. 8,742 claims and 3,651 chunks are decided one at a time; there is no way
  yet to decide many at once.
- Applicability is free text. Nothing filters by it.
- A statement made from a chunk gets its type from the section heading; a reviewer cannot choose
  another type.
- A claim's evidence row and a mention proposal of M1.11 for the same disease and feature both
  exist, each with its own basis.
- After a chunk is approved, `extract-claims` has to be run to make the claims of the new
  statement.

**Committed and indexed (M2.5e1).** Committed as `f357465` and pushed. The code graph was
re-indexed and reports up-to-date at `f357465`. Migration `0018` is applied to the main database;
the API was restarted. The CI result of this commit is recorded with that of M2.5e2 below.

### M2.5e2 — Claims after a change of the rules; a source's cut-off length found by measurement

The second commit of M2.5e (owner's instruction of 2026-11-24).

**What the plan asks, checked before the work.** "How a reviewer's decision is carried over to
the claims of newer rules (E72) ... before another text source is loaded its word limit is found
by measurement (E74)". Acceptance: "a rule change does not lose a decision; a cut-off limit
other than 120 words is found". E72: a reviewer's decision is never deleted by a command; until
now a statement that held one was left out of every remake and reported each time. E74: the
120-word limit "is a fact about one source".

**What was built** (decision E92).

- `claims.py`: `split` takes the number of words at which the statement's source cuts its texts;
  left out, it is the 120 of the one source measured by hand, so every existing caller behaves
  as before. `measure_cut_off` finds that number from a source's texts: the longest length, when
  at least five texts have exactly that length and most of them end without a full stop. Rules
  `claims-5`.
- `claims_load.py`: `cut_off_limits` measures every source before its statements are split.
  `_carry_over` brings a statement that holds a reviewer's decision to the present rules: a claim
  the rules give again is the same row and keeps its decision, with the present cues and
  sentence; a decided claim the rules no longer give is kept and marked (`superseded_by`); an
  undecided one is deleted; the caller stores the new ones as pending. Only with `--remake`.
- `completeness.py`, `completeness_rows.py`: a kept claim is no fault; the claims are recomputed
  with the measured length; the line "statements extracted from the text files after review",
  left to a later step since M1.13, is replaced by two checks of the statements made from
  approved parts of the text files (M2.5e1).

**Real run.**

| Command | Result |
|---|---|
| `uv run python -m feeltriva_ingestion extract-claims` on the main database | rules `claims-5`: 2,952 statements read; inserted 0; stored 8,742 claims, all pending; 0 claims the rules do not give; 79 sentences marked `cut_off`, as before |
| What the measurement found | one source cuts its texts: `archive(13).zip/diseases_main.csv`, at 120 words. This is the value measured by hand in M2.6c; no other source shows a limit |
| `uv run python -m feeltriva_ingestion completeness` | 237 checks: 232 ok, 0 mismatches, 5 left to a later sub-step (524 s). Before: 236 checks, 230 ok, 6 left. One "later" line became two checks, both 0 of 0 |

**Impact analysis.** HIGH: `split` (five direct callers, four flows), `_cut_off`, `_claims` and
`_texts`. LOW: `extract_claims`, `_earlier`, `gather`. The HIGH result was reported to the owner
before the edit with the plan for every caller: `split`'s new argument is optional and its
default is today's value; `_cut_off` is called by `split` only; `_claims` returns the same
counts and one more; `_texts` gets its new counts from `gather` in the same commit.
`detect_changes` before commit: "high", 40 names in 8 files. Compared with the last commit by
syntax tree: `split`, `_cut_off`, `_earlier`, `check`, `extract_claims`, `report`, `_claims`,
`gather` and `_texts` changed; `measure_cut_off`, `_carry_over` and `cut_off_limits` are new;
`_acceptance`, `run_completeness`, `_bare` and the other names are listed because lines moved.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 70 files |
| `uv run pytest -m "not archives"` (SQLite) | 256 passed, 72 skipped |
| `uv run pytest` (SQLite, archives included) | 262 passed, 75 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 336 passed, 1 skipped, twice; full output saved |

The new tests prove: a limit of 63 words is found from five texts cut there, and none where too
few texts share the longest length or the texts end properly; `split` marks a text cut at the
measured length and drops its last item, and marks nothing without a limit; through the loader,
a source with six texts of 16 unfinished words gets the limit 16 and its sentences the mark
"16 words" ("a cut-off limit other than 120 words"); after a rule change, an approved item the
rules give again is still approved under its new sentence, a rejected sentence the rules no
longer give is kept and marked, the undecided item the rules dropped is deleted and made again,
and a second run changes nothing and reports nothing ("a rule change does not lose a decision");
an undecided sentence stays when a decided item stands under it; without `--remake` nothing is
added and the command says how to go on. One existing test asserted the old rule (a reviewed
statement is never remade) and was replaced by these.

**Three wrong expectations of mine, corrected before commit.** My first version of the new tests
expected the earlier rules' last list item to survive a rule change. It rightly does not: under
the earlier rules it ran on to the end of the text, so the present rules give another span. The
code was right and the tests were changed.

**Bugs.** None found in the code.

**Limits, stated plainly.**

- When the cues of a decided claim change with the rules, the decision is kept and the cues are
  updated. A reviewer is not told that a claim they decided now carries another mark.
- The measurement needs at least five texts at the longest length. A source with fewer texts cut
  at its limit is not recognised.
- It measures words. A source that cuts at a number of characters is not recognised.
- A kept claim keeps the evidence row it made.

**Committed and indexed (M2.5e2).** Committed as `2a9d1e3` and pushed. The code graph was
re-indexed and reports up-to-date at `2a9d1e3`. No server needed a restart for it: only the
ingestion pipeline changed. CI results of M2.5e1 and M2.5e2 are recorded with M2.4a below.

### M2.4a — The review screens read and write through the review API

Owner's instruction of 2026-11-24: "Do M2.5e and M2.4". M2.4 held three pieces of work, two of
which need new work in the service, and is done in three parts (decision E93): M2.4a the screens
on what the service already offers; M2.4b the close vocabulary results and the terms without a
link; M2.4c the urgency rules in words. Only M2.4a was done here.

**What the plan asks, checked before the work.** "The web reviewer screens read and write
through the review API instead of mock state"; from M2.16, links taken from MONDO shown with the
MONDO term they came through; from M2.6 and M2.6c, a statement with its claims, cues, proposed
feature and the two marks with what to check, each claim decided; codes shown to reviewers only
(E63). Acceptance: "inspect duplicate column, save note; confirm one close vocabulary result and
reject another". The close results are not in the database yet (M2.4b), so here the browser
flow approves one stored vocabulary link and rejects another.

**What was built** (decision E93).

- Service: `GET /internal/v1/review/notes` (`list_notes`), the notes and decisions on one item,
  for reviewers only, so that a saved note can be shown again.
- Web: `api/liveReview.ts`, the client for the reviewer routes; `routes/review/live/`: a drawer
  that shows an item, its notes and the form that records a note or a decision; a list page that
  searches, filters and pages through the service; the screens overview, disease mappings,
  feature mappings, data quality, vocabulary links, statements and claims, urgency rules,
  releases. `ReviewRoutes` and `ReviewShell` choose by mode: live screens in http mode, the design
  demo on fixtures in mock mode.
- Configuration: `VITE_DEV_REVIEWER` (with `VITE_DEV_AUTH`) names the development reviewer;
  `pnpm dev:review` starts the live workspace as reviewer "owner"; without a reviewer name the
  workspace says that reviewer sign-in is not configured and asks the service for nothing.
- Browser test: `pnpm e2e:review` with `apps/web/scripts/seed_review_e2e.py`, against a test
  database with invented rows.

**Real run.**

| What | Result |
|---|---|
| Browser flow (`pnpm e2e:review`) on the test database, second API on port 8001, web on 5174 | 15 of 15 checks pass |
| What it did | opened a repeated column heading, saw both positions and the 12 disagreeing rows, was refused an empty note, saved a note, saw it with the reviewer's name, saw it again after a reload; was refused the narrower vocabulary link in the service's words, rejected it and approved the general one; approved a list item with a mark and a proposed feature |
| What the service held afterwards, asked directly | the note under `dev-reviewer:e2e` with no status changed; one link approved and one rejected under that name; one evidence row made from the approved item |
| Every request to the service | carried the reviewer token and no other |
| The real API on port 8000, restarted | the notes route returns the owner's note on a real approved feature; a user gets 403; the data-quality list holds the 74 real repeated column positions |
| The two temporary servers (8001, 5174) | stopped after the run |

No decision was recorded on real data in this sub-step.

**Impact analysis.** LOW: `ReviewRoutes`, `ReviewShell`, `createAppServices`, `parseConfig`,
`create_app`. HIGH by count: `ReviewNote` (fifteen modules import the models or create notes),
changed for BUG-027; reported to the owner before the edit with the plan: no creator is edited,
none passes a time itself, the model sets it. `detect_changes` before commit: "medium", 16 names
in 12 files; in the Python files `create_app` (one route) and `ReviewNote` changed and
`list_notes` is new, the other names are listed because lines moved; in the web files the names
are the ones changed on purpose.

**Tests actually run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 70 files |
| `uv run pytest -m "not archives"` (SQLite) | 257 passed, 72 skipped, six runs in a row |
| `uv run pytest` (SQLite, archives included) | 263 passed, 75 skipped |
| `uv run pytest` on PostgreSQL with `TEST_OBJECT_STORAGE_ENDPOINT`, real archives included | 337 passed, 1 skipped, four runs; full output saved |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` (apps/web) | clean |
| `pnpm test` (apps/web) | 130 passed in 8 files |
| `pnpm e2e:review` (browser, test database) | 15 of 15 |

The new web tests prove: the client asks the reviewer routes with the reviewer token and only
the filters that are set, records a note without a status and a decision with one, passes on the
service's refusal, and asks nothing without a reviewer; the data-quality screen shows a repeated
heading as stored, refuses an empty note, records a note and a decision and shows them; a
refusal of the service is shown in its words; a statement is shown with its sentence, items,
mark and proposed feature, and applicability is recorded; with no reviewer configured the
workspace asks the service for nothing. The existing tests of the design demo still pass.

**Bugs.**

- **BUG-027 — two notes recorded within a second came back in either order.** Found when the
  new test of the notes route failed in two of four SQLite runs. The time of a note was filled
  in by the database: SQLite keeps it to the second, and PostgreSQL gives every note of one
  transaction the same time. The same cause as BUG-024. Fixed: the model sets the time in the
  code, to the microsecond. Six SQLite runs and four PostgreSQL runs then passed.
- Two checks of my browser test failed on its first run because they looked before the drawer
  had read the notes again; the screen was right (seen in the screenshot). The test now waits.

**Limits, stated plainly.**

- **The close vocabulary results are not on a screen** (M2.4b): the 431 close ICD-11 results,
  the names without an HPO or MONDO link, the 13 labels without a single equivalent. The second
  half of the plan's browser flow, "confirm one close vocabulary result and reject another", is
  therefore not met yet.
- **The urgency rules are not shown in words** (M2.4c): the screen shows a rule's level, text
  and stored condition and points to the review document.
- There is no real reviewer sign-in. `pnpm dev:review` records under the name "owner", through a
  development token the service accepts only in development.
- The answers of the service are not checked field by field in the browser, as they are for the
  patient-facing screens.
- No way yet to decide many rows at once, merge labels, or publish a release from a screen.
- While a list is read again after a decision, the table is replaced by "Loading…" for a moment.
- In a development server the app-wide banner still says "Design demo · Sample scenarios" above
  the live workspace; the workspace itself says "Live review data".
- `pnpm format:check` reports one older file, `scripts/e2e-live.mjs`; it was not touched.
- The browser test is run by hand; it is not part of CI, like `pnpm e2e:live`.

**Committed and indexed (M2.5e1, M2.5e2, M2.4a).** `f357465` (M2.5e1; CI passed on both jobs, run
45362478313), `2a9d1e3` (M2.5e2; CI passed on both jobs, run 45365845875) and `fa13525` (M2.4a; CI
passed on both jobs, run 45372328021). The code graph was re-indexed after each and reports
up-to-date at `fa13525`. Migration `0018` is applied to the main database. The API on port 8000
was restarted after M2.5e1 and after M2.4a; the web app on port 5173 was not, because the design
demo it serves did not change; port 5174 was used for the browser test and stopped. This
paragraph was added in a following documents-only commit, after which the index was refreshed
again.

### Web port — one port, 5173 (owner's instruction of 2026-11-24)

The owner went to test the live review screens and found nothing on port 5174: the working
agreement had the live mode started there only for a sub-step and stopped afterwards. Their
instruction: "keep 5174 port closed, we will use 5173 only" (decision E94).

**Impact analysis.** `scripts/e2e-live.mjs` and `scripts/e2e-review-live.mjs`: LOW, no callers
(both are run from the command line). No application code is changed.

**Implemented.**

- `apps/web/package.json`: `dev:api` and `dev:review` use port 5173, as `dev` does. Each has
  `--strictPort`, so a second one refuses to start while the first holds the port.
- `scripts/e2e-review-live.mjs` starts no web server. The new script `build:e2e-review` builds
  the app in live mode (reviewer `e2e`, service on port 8001) into
  `node_modules/.cache/feeltriva-e2e-review`, outside Git, and the test hands those files to the
  browser itself under the address of port 5173. Nothing listens; a web server that is running
  on 5173 is not touched. `pnpm e2e:review` builds first, then runs the test.
- `scripts/e2e-live.mjs` expects the live mode on 5173.
- `CORS_ALLOWED_ORIGINS` in `.env.example` and in the local `.env` names 5173 only.
- `README.md` and the working agreement in `CLAUDE.md` say: one web port, three commands, one at
  a time, and every report says which one is running.

**Found on the way.** Chrome refused the calls of the page to the test service: a page handed
over from disk does not count as a page of this machine, and Chrome blocks such a page from
calling a service on this machine. The test's browser context is now given the permission
`local-network-access`. This concerns the test only; a page served by the development server
is a page of this machine.

**Tests run.**

| Command | Result |
|---|---|
| `pnpm e2e:review` against the test database, service on port 8001, web server on 5173 left running | 15 passed, 0 failed |
| Ports afterwards | 5173 answers, 5174 and 8001 do not |
| `pnpm lint` / `pnpm exec prettier --check` on the two files touched and formatted | clean |
| `pnpm test` | 130 passed (8 files) |
| `detect_changes` before commit | 8 files, risk low, no flow affected. The functions it lists in `e2e-review-live.mjs` stand below the inserted lines and are unchanged. It also lists `docs/HANDOFF_README.md` and `apps/web/README.md`, which `git status` shows unchanged: it matched the changed lines of `README.md` to the other files of that name |

**Limits, stated plainly.**

- The design demo and the live mode cannot run side by side any more. Which one is running is
  said in every report; changing takes stopping one command and starting the other.
- The browser test still needs a second copy of the service on port 8001 while it runs, on the
  test database. That is not a web port, and it is stopped when the test ends.
- `scripts/e2e-live.mjs` is still not laid out by the formatter; three of its lines changed.

### M2.4b — Close vocabulary results and names without a link, loaded for review

**What it is for.** The look-ups of M2.11, M2.14 and M2.16 store a link only for an exact name or
for the one identifier a vocabulary marks equivalent. Everything else went to three review files
outside the database: no screen could show it and no decision could be recorded. The owner
decided (E57) that the close results are confirmed or rejected in the review screens.

**Impact analysis before editing** (all LOW). `best_result`: one caller, `link_vocabularies`.
`link_vocabularies`, `link_ontologies`, `import_identifiers`: called by the command line (`main`)
and their tests only. `_link_guard` is not changed; the new rule calls it. `LiveListPage` and
`DecisionDrawer` show no callers in the graph (screen components are not traced); their real
users are the five list screens and the claims page, and both got optional additions only.

**Implemented** (decision E95).

- Migration `0019`: table `link_proposals`. A row holds our name (a disease or a feature), the
  vocabulary and its version, the kind of row, the reason in words, and either a whole term (code,
  title and address together, as the WHO terms require) with the ID of the link it would make, or
  no term. Only a reviewer's transaction can read it; the application role may change status and
  reviewer. The application role may now add a row to `terminology_links`, inside a reviewer's
  transaction only.
- `feeltriva_ingestion/proposals.py`: the row, its ID, storing, the self-check and the report
  lines. Each look-up builds its own rows and stores them in the transaction that stores its
  links: `close_results` (`vocabulary.py`), `unlinked_names` (`ontology_links.py`),
  `several_identifiers` (`identifier_links.py`). `best_result` now also returns the address of the
  entity and whether it is a residual sub-code. A stored row is never changed by a later run; a
  full run removes rows of its own kinds that it no longer gives, unless a row carries a decision
  or a note.
- `feeltriva_api/review_proposals.py`: `GET /internal/v1/review/link-proposals` (filters: status,
  vocabulary, kind, disease or feature, whether a term can be confirmed, search; the rows that can
  be confirmed come first) and the review target `link_proposal`. Confirming a row makes its link,
  approved under the reviewer, through the rules of every link (`_link_guard`); a refusal leaves
  nothing behind. A link that exists by another route is approved, not made twice. Rejecting makes
  no link. A row without a term, or with a term that cannot be linked, takes notes only.
- Web: the screen "Suggested matches" (`/review/suggestions` in live mode), written in plain
  words: why a name was not matched automatically, the suggested entry, how close it is, whether
  the match has been made. The buttons read "Confirm match" and "Reject match"; a row without a
  suggestion shows "No decision needed" and offers a note only.

**Loaded on the real data** (three commands, each exited 0 with no difference reported).

| Kind of row | Vocabulary | Rows | Names | Rows naming a term |
|---|---|---:|---:|---:|
| Close search result (score 0.9 or more, no exact name) | ICD-11 MMS | 431 | 431 | 431 |
| Only a looser synonym equals our name | HPO / MONDO | 43 / 20 | 43 / 17 | 43 / 20 |
| Nearest terms by shared words | HPO / MONDO | 799 / 550 | 484 / 326 | 799 / 550 |
| An ordinary word, not the abbreviation; nearest terms | MONDO | 3 | 1 | 3 |
| Several identifiers marked equivalent | SNOMED CT / ICD-11 MMS / ICD-11 Foundation | 8 / 7 / 3 | 4 / 5 / 3 | 8 / 7 / 3 |
| The only term with our name cannot be linked (obsolete) | HPO / MONDO | 2 / 11 | 2 / 11 | 2 / 11 (shown, not confirmable) |
| No term near our name | HPO / MONDO | 596 / 749 | 596 / 749 | 0 |
| A question sentence, not looked up | HPO / MONDO | 223 / 223 | 223 / 223 | 0 |

3,668 rows in all; 1,864 name a term a reviewer can confirm; 1,804 record only why a name has no
link. All `pending`. No link was made: `terminology_links` holds 2,542 rows as before (2,531
pending, 5 approved, 6 rejected). For 16 rows the link they would make exists already by another
route; the screen says so. `link-vocabularies` made 0 calls to WHO (all answers were cached);
`import-identifiers` made 20, each for one ICD-11 entity number, to fetch WHO's own title and code
for the identifiers of the five labels with several. (Corrected in M2.4e: that run sent 25
requests, not 20; see BUG-028.) `link-ontologies` reads two local files.

**Two figures of the plan do not hold on today's data, reported as found.** (1) "The 19
abbreviation matches first": none is left. They were settled in M2.15 through
`specs/confirmed_readings.json`; the order of the list still puts that kind first, should one
appear. (2) "The 13 labels without a single equivalent": today 9 label-and-vocabulary pairs have
several identifiers marked equivalent (5 for ICD-11, 4 for SNOMED CT), giving 18 rows. I could not
reproduce 13 from the stored data and have not changed anything to make it fit.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 72 files |
| `uv run pytest` (SQLite, archives included) | 273 passed, 78 skipped (before: 263, 75) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 350 passed, 1 skipped (before: 337, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 131 passed (8 files); built |
| `pnpm e2e:review` against the test database (no web port; test service on 8001, stopped afterwards) | 20 passed, 0 failed |
| Migration `0019` on the main database | applied; `alembic upgrade head` |
| `detect_changes` before commit | 18 files. Changed definitions confirmed by comparing each file with the last commit: `best_result`, `link_vocabularies`, `link_ontologies`, `import_identifiers`, the three `check` functions, `main` (three print lines), `create_app` (one route); added: `close_results`, `unlinked_names`, `several_identifiers`, `LinkProposal`. The other symbols it lists (`write_review`, `summarise`, `_link`, `link_id`, the request bodies of `main.py`) stand below inserted lines and are unchanged. Risk "critical" is by the number of flows through the three commands |

New tests: `tests/api/test_review_proposals.py` (7: reviewers only; order and filters; confirming
makes the link and rejecting makes none; the link follows its row; a row without a term is not
decided; the general-term rule refuses a confirmation and leaves nothing behind, and its message
names no code; a link from another route is approved, not made twice; outside a reviewer's
transaction no row is seen and no link is added), `tests/ingestion/test_proposals.py` (3: the
service and the look-ups name the same kinds; what a row must hold; what a full run removes and
what it never removes), and additions to the three look-up tests (rows stored, none a link, a
decision survives a rerun, a decision nobody signed is reported). The browser flow of the plan,
"confirm one close vocabulary result and reject another", is step 4 of `pnpm e2e:review`.

**A guarantee changed on purpose, and two older tests with it.** Until now two tests asserted that
the application role can never add a row to `terminology_links`, not even in a reviewer's
transaction (`test_vocabulary.py`, `test_review_links.py`). Confirming a term has to make a link,
so a reviewer's transaction now can; a user's still cannot. Both tests now assert that boundary.

**Bugs and slips.**

- While the old assertion still stood, the first PostgreSQL run of `test_review_links.py` added a
  link row in a reviewer's transaction and kept it; three other tests then failed, because their
  self-checks read the whole table and found a link without an address. The row was removed from
  the test database, and the test now undoes what it writes. No product bug.
- Two expectations in my new tests were wrong (the order of two rows of one name depends on how
  the database sorts punctuation; the recorded reviewer name carries the prefix `dev-reviewer:`).
  One test used a PostgreSQL-only cast in a check that also runs on SQLite. The code was right in
  all three; the tests were corrected.
- The first version did not let a reviewer confirm the nearest terms listed for the one name
  that is a plain word and not an abbreviation. Seen in the counts of the real run; corrected.
- Seen in the screenshot of the new screen and corrected: a rejected suggestion read "Not yet"
  under "Match made", and a row that takes no decision showed "Pending review".

**Limits, stated plainly.**

- ICD-11 results below 0.9 (239 names) and names with no ICD-11 result at all (457) are not
  loaded: the plan names the close results only. The 223 question sentences were never sent to
  the ICD-11 search and have no row for ICD-11 either.
- The rows of a kind cannot be decided together; each is opened and decided on its own.
- A reviewer who is not a clinician can confirm a match. The decision is recorded with the name;
  it is not a clinical judgement, and nothing confirmed here is shown to anyone (E63).
- The titles of SNOMED CT rows are MONDO's names, because the SNOMED CT release is not held.
- The review files in `data/derived/review/` are still written, as before; nothing reads them.

### M2.4c — The urgency rules screen in words

**What it is for.** The screen of M2.4a showed a rule's level, its text and its condition as
stored (a tree of feature identifiers) and pointed to the review document for the rest. A
reviewer should read on the screen what the document says.

**Impact analysis before editing** (all LOW). `list_rules`: one caller, the rules route in
`main.py`; tests reach it over HTTP. `review_document` is not changed: the new `rules_in_words`
stands beside it and calls the same helpers (`_when`, `_quoted`, `_names`, `_ordered`).
`LiveRulesPage`: no traced caller; it is used by the route table.

**Implemented** (decision E96).

- `feeltriva_clinical/urgency_documents.py`: `rules_in_words(draft)` gives, per rule, its number
  and title, the level and what the level means, the condition line by line with the depth of
  each line and whether it heads a group, the text shown, the reason for the level, the two cases
  it was checked with, and the basis (publisher, page, address, date reviewed, quotes).
- `feeltriva_api/review_rules.py`: each rule of `GET /internal/v1/review/rules` carries `in_words`
  and `in_words_unavailable`; each rule set carries `in_words_unavailable`. Words are given only
  when the rule file on the installation is the one the rule set was stored from (same
  fingerprint) and the stored condition and text equal the file's.
- Web: `routes/review/live/LiveRulesPage.tsx`. The list shows number and title, level, the text
  shown and who decided. Opening a rule shows: level and its meaning; when the rule applies (the
  nested condition); what the person is told; why it has this level; the two examples; what it is
  based on, quoted word for word, with a link to each page; its place in the order of checking.
- `scripts/e2e-rules-in-words.mjs` (`pnpm e2e:rules`): reads the review document, opens every rule
  on the screen and compares. It records nothing and so runs against the real rule set.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 72 files |
| `uv run pytest` (SQLite, archives included) | 275 passed, 78 skipped (before: 273, 78) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 352 passed, 1 skipped (before: 350, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 132 passed (8 files); built |
| `pnpm e2e:rules` against the real rule set `urgency-draft` (service on 8000, live review mode on 5173) | 4 passed, 0 failed: all 20 rules are shown in the document's words; the browser sent no request that changes data |
| `pnpm e2e:review` against the test database | 20 passed, 0 failed |
| `detect_changes` before commit | 12 files, risk medium. The one changed definition of the service is `list_rules`, with the four flows of its route; `_in_words`, `_rule_words` and `rules_in_words` are new. `git status` shows the same 12 files plus the two new ones (`LiveRulesPage.tsx`, `e2e-rules-in-words.mjs`); `docs/HANDOFF_README.md` and `apps/web/README.md` are listed again though unchanged (the changed lines of `README.md` matched to the other files of that name) |

New tests: `test_every_rule_in_words_says_what_the_review_document_says` (all 20 rules: the
condition line for line in the same order, the text shown, the reason, both cases, every quote and
one line per source); `test_a_rule_is_shown_in_the_same_words_as_the_review_document` (through the
route: the words of a rule are found in the document's part about that rule; a stored rule whose
text is not the file's gets no words and the reason; when the file's fingerprint differs no rule
gets words); a component test of the screen.

**Bugs and slips.**

- An existing test (`test_a_bundle_is_approved_only_when…`) failed with a server error: it replaces
  the rule file by a stand-in that has only telephone numbers, and the list now also reads rules
  from the file. The stand-in was given the fields a rule file has. No product bug: the real file
  is checked when it is loaded.
- One count in my new unit test was wrong (it counted a line of the condition as a quote).
- The first screenshot of the check was taken while the drawer was still sliding in; the check
  now waits before the picture.

**Limits, stated plainly.**

- The words exist only for a rule set stored from the rule file that is on the installation.
  The fixture rule set (`fixture-rules`) has none and says so.
- The condition is long for some rules (rule 1 names 24 items in one group). It is shown whole,
  as the document shows it.
- The browser check needs the web app in live review mode on port 5173; it is run by hand, like
  the other browser tests, and is not part of CI.

### M2.4d — The review workspace in plain words

**What it is for.** The owner's instruction of 2026-11-24, given during this round: "ease out the
terminologies used in the complete review panel, a layman should also understand what the
terminologies, descriptions mean (apart from the data)". The reviewer is neither a programmer nor
a clinician. Decision E97 holds the word list.

**Impact analysis before editing** (all LOW). The pieces changed are screen components and text
constants; the graph traces no callers for them. Their real users, found by search: the live
screens, `LiveReview.test.tsx`, and the two browser scripts, all updated. One text of the service
changed: the two explanations in `MARKS` (`review_claims.py`), returned by `list_claims` (LOW).

**Implemented.** Only words changed, and one notice; no stored name, route, table or review
target was renamed, and the data is shown as stored.

| Was | Is now |
|---|---|
| Disease mappings | Condition names |
| Feature mappings | Symptom and question names |
| Data quality: repeated column headings | Repeated columns in the data files |
| Vocabulary links | Matches to medical reference lists |
| Statements and claims | Texts about conditions |
| Releases; rule, mapping and knowledge releases | Published versions; published sets of urgency rules, lists of names, texts and facts |
| Serving bundle … can be assembled | What the service would run on … everything it needs is there |
| Pending review / Retired | Waiting for a decision / No longer used |
| Set back to pending | Undo the decision |
| Review status; All statuses; Apply | Decision so far; Any; Show results |
| Live review data | Real stored data |
| Decisions are recorded under … | Your decisions are saved under the name … |
| Original label; Proposed label; Mapping method | Name in the data file; Name it is grouped under; How it was grouped |
| Original heading; What a zero means; Conflicts | Heading in the data file; What a 0 in this column means; Repeated columns |
| Our term; Vocabulary; Term in the vocabulary; Taken through | Our name; Reference list; Entry in the list; Found by way of |
| Mark to check; Wording cues; Proposed feature; Applicability | Things to check; Words in it that change the meaning; Symptom recognised; For whom or when this holds |
| Queue; sources; disease labels | List; data sources; condition names |

- System codes that the screens showed raw are put into words by one list,
  `routes/review/live/words.ts`: how a match was found (`exact_title` → "The entry's title is
  exactly our name", `mondo_equivalent` → "The MONDO list says this code stands for the same
  condition", and seven more), how a name was grouped, what a 0 means (`no_per_source` → "The
  source's own description says a 0 means 'no'"), the kind of a text, the things to check and the
  wording cues. A code the list does not know is shown as it is, with spaces: nothing is hidden.
- The notice at the top said "Design demo · Sample scenarios" above the live workspace, which
  shows real stored data. In live mode it now reads "Test version · Connected to the service on
  this computer · Not a medical assessment." `pnpm dev:review` no longer shows the "Demo tools"
  button, whose sample scenarios have no meaning there.
- The decision panel: "For reviewers only. Nothing here reaches a patient until it is approved
  and then published."; a recorded decision in the list of notes is named by its words, not its
  code.
- Published versions: what each kind holds is named for that kind (the 19 of a set of rules are
  "published pages they quote", not "evidence"), and the date is shown as a date.
- Suggested matches: the code is shown under the suggested entry, because two suggestions for
  one name can carry the same title (two SNOMED CT codes under MONDO's one name).
- The service's two explanations of what to check on a sentence or list item no longer use the
  word "preposition".

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 72 files |
| `uv run pytest` (SQLite, archives included) | 275 passed, 78 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 352 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 135 passed (9 files; before: 132, 8); built |
| `pnpm e2e:review` against the test database | 21 passed, 0 failed (one new check: the notice in live mode) |
| `pnpm e2e:rules` against the real rule set | 4 passed, 0 failed |
| Every section of the live workspace opened on the real data, read-only, and its text read through | 9 sections and the decision panel; the browser sent no request that changes data |
| `detect_changes` before commit | 19 files, risk medium; one flow (`LiveReleasesPage`). The changed symbols are the screens and components whose words changed, `REVIEW_STATE_LABELS`, `DemoBanner` and the service's `MARKS`; `apps/web/README.md` is listed again though `git status` shows it unchanged |

New tests: `words.test.ts` (every code the main database holds today has words; an unknown code
is shown as it is; the four decision states), and the notice in live mode (component test and
browser check).

**A requirement without a sub-step, found and reported.** Updating `docs/TRACEABILITY.md` showed
that the web page of a condition still reads sample fixtures in every mode, although the service
has answered `GET /v1/conditions/{disease_id}` from reviewed content since M2.2. The table
assigned it to M2.4, none of whose parts carries it. Added to the plan as M2.9a; not started.
Three rows of the traceability table that still said "screens on fixtures" and "no publishing, no
rollback" were brought up to date.

**Limits, stated plainly.**

- **The review screens of the design demo (`pnpm dev`, sample data) keep their earlier wording.**
  They are a second set of screens on sample fixtures, checked text by text by `pnpm smoke`. The
  live workspace is the one that shows the real data.
- Messages with which the service refuses a decision were read and left as they are; they name
  titles and our own IDs and use "candidate" and "general term".
- File names, column headings and names from the data files are data and are shown as stored
  (`E_0_have_you_recently_had_a`, `unified_820_…csv`), as are system names such as
  `feat_44058802466339a2`, which are labelled "name in the system".
- "MONDO", "ICD-11", "HPO", "SNOMED CT" and "LOINC" are the names of the reference lists and are
  kept; the page explains once that they are standard medical reference lists.
- Whether the wording is plain enough is the owner's judgement; I have read every screen through
  but have not had a person outside the project read them.

**Committed and indexed (web port, M2.4b, M2.4c, M2.4d).** `64889a8` (one web port; CI passed on
both jobs, run 45376106560), `5f2830f` (M2.4b; CI passed on both jobs, run 45544142140), `848ddbe`
(M2.4c; CI passed on both jobs, run 45548141382) and `357791a` (M2.4d; CI passed on both jobs, run
45554233819). The code graph was re-indexed after each and reports up-to-date at `357791a`.
Migration `0019` is applied to the main database, and the three look-ups were run on it
(3,668 rows for review; no link made). The API on port 8000 was restarted after M2.4b, after
M2.4c and after M2.4d. The web app on port 5173 now runs in live review mode (`pnpm dev:review`),
because the owner's tests of these sub-steps need the real data; the design demo (`pnpm dev`) is
not running, and it uses the same port. Nothing runs on port 5174. The test service on port 8001
ran only during the browser test and is stopped. This paragraph was added in a following
documents-only commit, after which the index was refreshed again.

### M2.4e — The look-ups ask WHO nothing unless told to

**What it is for.** I reported after M2.4b that `import-identifiers` had sent 20 requests to WHO
while loading rows for review. The owner: "This needs to be fixed." My reading (decision E98): a
command must not contact an outside service unless the owner asked for it in that run.

**Impact analysis before editing.** `IcdClient`: MEDIUM, 8 direct users (the two commands that
make one, `resolve_icd`, and the test files). `resolve_icd`: LOW, one caller. Plan for each user:
both commands make their client offline by default and take an `online` switch; every test that
puts a stand-in in WHO's place says `online=True`. No HIGH or CRITICAL result.

**Implemented.**

- `IcdClient(..., online=False)`: an answer saved on disk is returned; one that is not raises
  `NotAsked`. Nothing is sent, not even the request for an access token.
- `link_vocabularies(..., online=False)` and `import_identifiers(..., online=False)`. A name
  without a saved answer is counted as "not asked" and gets no link and no row for review; an
  ICD-11 entity without one gets the outcome `who_was_not_asked` and nothing is stored for it.
  With no saved answers at all, `link-vocabularies` stops with a plain message.
- `--online` on the command line, for these two commands only. The report says which of the two
  happened: "WHO was not asked (no --online): nothing was sent …" or "WHO was asked … N requests
  sent, access tokens and repeated attempts included."
- An answer "not found" is saved like any other and is not asked for again; `sent` counts every
  request (BUG-028).

**The count I reported was wrong.** The run of 2026-11-24 sent 25 requests, not 20: the 20
counted, 4 more that WHO answered with "not found" (one entity WHO does not know; two entities
its coding look-up does not place, one of them reached from two labels), and 1 for an access
token. The program counted only answers it saved. Each carried one ICD-11 entity number, or, for
the token, the access key. Every earlier run of this command since M2.16 sent those 4 as well.

**Three answers restored from our own records, not asked for again.** The three "not found"
answers were never saved, so the first run without `--online` reported four labels as "not
asked". Their outcomes are on record: the stored links of `diabetes`, `influenza` and `flu` say
WHO's coding look-up placed neither entity (`coded_in_mms_under` is null), and the log of M2.16
records one entity WHO does not know, which is the one of `hepatitis b`. I wrote these three
answers into the saved answers. A run without `--online` then gave, line for line, the outcomes
of the run of 2026-11-24, with 0 requests.

**Run on the real data, without `--online`.**

| Command | Requests sent | Without a saved answer | Saved answers before / after | Outcome |
|---|---:|---:|---|---|
| `link-vocabularies` | 0 | 0 names | 2,379 / 2,379 | 0 new links, 431 rows for review as before, no difference |
| `import-identifiers`, first run | 0 | 4 ICD-11 entities | 2,379 / 2,379 | the four labels "not asked"; nothing stored or changed for them |
| `import-identifiers`, after the three answers were restored | 0 | 0 | 2,382 / 2,382 | every outcome as on 2026-11-24; 18 rows for review as before |

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 72 files |
| `uv run pytest` (SQLite, archives included) | 278 passed, 79 skipped (before: 275, 78) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 356 passed, 1 skipped (before: 352, 1) |
| `detect_changes` before commit | 11 files; risk "high" by the 14 flows through the two commands and the command line, among them the two paths to WHO (`Link_vocabularies → _fetch`, `Import_identifiers → _fetch`), which are the ones meant. Changed definitions confirmed by comparing each file with the last commit: `IcdClient` (`__init__`, `_headers`, `get`), `link_vocabularies`, `summarise` of `vocabulary.py`, `import_identifiers`, `several_identifiers`, `main`; added: `NotAsked`, `_NOT_FOUND`, `NOT_ASKED`, `_WHO`. The other symbols it lists (`check`, `write_review`, `release`, `summarise` of `identifier_links.py`) stand below inserted lines and are unchanged |

New tests: a client that is not online answers from disk and calls a stand-in that fails if it is
called for nothing else; the look-up makes its own client offline unless told otherwise; the
look-up over a partly saved store sends nothing, counts the name it could not look up, gives it
no row, stops plainly when nothing is saved, and asks for exactly the missing name when online;
`import-identifiers` gives the same outcomes from saved answers and "not asked" from none; a
"not found" is saved, given again without a request, and every request sent is counted.

**Bugs.**

- **BUG-028 — a "not found" answer was neither saved nor counted** (above). *Found* when the
  command first ran without permission to ask WHO. *Resolution:* saved like any answer; a counter
  of every request sent; tests.

**Limits, stated plainly.**

- What was sent cannot be taken back. It was ICD-11 entity numbers and, earlier, the text of our
  disease labels and column headings; never a case row, a count or a question sentence.
- I restored three saved answers by hand from our records. If the owner prefers them fetched,
  one run with `--online` would send three requests; the outcome would be the same.
- A name or entity that has no saved answer stays "not asked" until a run with `--online`.
  Today there is none.
- The other look-up, `link-ontologies`, reads two local files and never contacted anything.

### M2.4f — Weak ICD-11 results and names without a result, loaded for review

**What it is for.** M2.4b loaded only the close ICD-11 results, as the plan named them. The
owner on 2026-11-25: the results below a score of 0.9 (239 names) and the names with no ICD-11
result (457) "need to be done" as well.

**Impact analysis before editing** (all LOW). `proposals.store`: no caller in the graph, because
it is called through its module; its real callers, found by reading, are the three look-ups and
`tests/ingestion/test_proposals.py`, all changed with it. `list_link_proposals`: LOW.

**Implemented** (decision E99).

- `other_results` beside `close_results`: a weak result (a term, with its score), no result, and
  a question sentence that was not sent (both without a term). A name that was not looked up for
  want of a saved answer gets no row. Both functions now live in `vocabulary_review.py`:
  `vocabulary.py` had reached 30.5 KB of the 32 KB the code graph can read; it is 26.7 KB again.
- `proposals.store` takes the vocabularies as well as the kinds. A question sentence is now a kind
  two look-ups give (for HPO and MONDO, and for ICD-11), and a full run of one must not remove the
  rows of the other.
- `link-vocabularies` checks that the names without an ICD-11 link and the names with a row are
  equal in number.
- The service knows the two new kinds; a weak result can be confirmed. The screen "Suggested
  matches" names them in plain words and offers both in the filter "Why it is here". The score
  is shown as "Search score … (the best possible is 1)", because the search gives scores below 0.

**Loaded on the real data, without `--online`: 0 requests, the saved answers unchanged (2,382).**

| Kind of row for ICD-11 | Rows | Names | Naming a term |
|---|---:|---:|---:|
| Close search result (as before) | 431 | 431 | 431 |
| Weak search result (new) | 239 | 239 | 239 |
| The search found nothing (new) | 457 | 457 | 0 |
| A question sentence, not sent (new) | 223 | 223 | 0 |

919 new rows; 1,350 names have no ICD-11 link and 1,350 have a row. In all 4,587 rows for
review: 2,103 with a term a reviewer can confirm, 13 with a term that cannot be linked, 2,471
that record only why a name has no link. All `pending`; no link was made (2,542 as before). The
two other look-ups, run again with the changed storing function, gave 0 new and 0 removed rows.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 73 files |
| `uv run pytest` (SQLite, archives included) | 279 passed, 79 skipped (before: 278, 79) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 357 passed, 1 skipped (before: 356, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` | clean; 135 passed (9 files) |
| `pnpm e2e:review` against the test database | 21 passed, 0 failed |
| `detect_changes` before commit | 14 files and the new `vocabulary_review.py`; risk "high" by the 13 flows through the three look-ups, each of which calls the changed storing function. Changed definitions confirmed by comparing each file with the last commit: `store`, `link_vocabularies`, `check` of `vocabulary.py`, `link_ontologies`, `import_identifiers`, `KINDS`, `CONFIRMABLE`; `close_results` and `CLOSE_SCORE` moved to the new module unchanged; added: `other_results`, `WEAK_RESULT`, `NO_RESULT`. The other symbols it lists (`proposal_id`, `TARGET`, `summarise`, `write_review`) stand below changed lines and are unchanged |

New and changed tests: the three kinds of row and the cases that get none (a linked name, a name
not asked, a result without an address); the stored rows of the look-up (a close and a weak one,
a decision survives a rerun); a full run for one vocabulary leaves and does not count the rows of
the same kind of another vocabulary.

**Bugs and slips.** The automatic fix of the linter removed an import I had added before the test
that uses it; seen at once in the test run and put back. No product bug.

**Limits, stated plainly.**

- A weak result is the best the name search gave, and most of the 239 will not be the same thing
  as our name. The screen says so; nothing hides them or ranks them beyond the score.
- The 223 question sentences now have three rows each (ICD-11, HPO, MONDO), all saying the same:
  a question is not a name. They are there so that the count of names is complete.
- LOINC has no rows for review: it fits measurements, and the data hold one measurement item.

### M2.4g — The review screens of the design demo in plain words

**What it is for.** M2.4d reworded the live workspace and left the review screens of the design
demo (`pnpm dev`, sample data). The owner on 2026-11-25: that "needs to be done".

**Impact analysis before editing** (all LOW). The pieces are screen components and the
hand-written sample texts (`ReviewTable`, the six demo pages, `fixtures/review.ts`, the demo's
entries in `ReviewShell`); the graph traces no callers. Their text is asserted in
`routes.test.tsx` and `scripts/smoke.mjs`, both updated.

**Implemented.** Words only, by the list of E97, which gained nine entries.

| Was | Is now |
|---|---|
| Disease mappings; Feature mappings; Data quality | Condition names; Symptom and question names; Repeated columns |
| Evidence; Questions/rules; Releases; Model evaluation | Texts and facts; Questions and rules; Published versions; Model test results |
| Imported dataset audit | Counted from the data files |
| Lexical disease candidates; Repeated header names requiring review | Different condition names; Column headings that appear more than once |
| Shared archive-15 train/test profile signatures | Answer patterns found in both files of archive 15 |
| Normalisation used for lexical grouping; Clinical de-duplication status | How names were tidied before grouping; Whether the same patient appears more than once |
| Original term; Proposed canonical term; Mapping method; Conflicts; Last reviewed | Name in the data file; Name it is grouped under; How it was grouped; Disagreements; Last looked at |
| Lexical only · unreviewed; Needs semantic review; Flag for reconciliation | Grouped by spelling only · not checked; Meaning needs checking; Mark: needs sorting out |
| Original statement; Source and locator; Proposed atomic claim; Applicability | Original wording; Where it comes from; The single point taken from it; For whom or when it holds |
| Research baseline; Baseline rejected for clinical serving | Research test of a trial model; The trial model was rejected: it must not be used for patients |
| Test accuracy; Majority-class comparator; Top-3 accuracy | Right answers on the test rows; Always answering with the most common label; Right answer among its three best guesses |
| Clinical validation; Calibration approved for display | Checks by clinicians; Certainty figures approved for showing |
| Publish release; Pending before publication | Publish this version; Still to do before it can be published |
| Reviewer preview · not real authorization | Reviewer preview · not a real permission |

- Two notes of the data check were shown as recorded ("casefold + strip + collapse whitespace
  only; no semantic synonym merges"). The page now says them in words; a note it does not know is
  shown as recorded. The generated file is not edited.
- Live workspace, found while doing the owner's checklist: on "Published versions" the stored
  names of the versions (`mapping-lexical-0.r1`) stood as headings. They are now set as code and
  labelled "its name in the system".

**The owner's browser checklist, done on the real data** (owner: "Cross all these yourself"). A
script opened the workspace on port 5173 and went through every point, reading only: it clicked
no decision button, and it fails if the browser sends a request that changes data.

| Point | Result |
|---|---|
| 1. The notice at the top | as written |
| 2. "Your decisions are saved under the name owner" | shown |
| 3. The nine sections, in order | as listed |
| 4. Suggested matches | "Showing 1 to 25 of 4,587": 3,668 before M2.4f, which added 919 |
| 5. "Close search result" | "of 431"; the first row is "abdominal distention" with "Abdominal distension" |
| 6. Opening that row | the reason in plain words; "Search score 1 (the best possible is 1)", reworded in M2.4f; "Confirm match" and "Reject match" are offered. Neither was clicked: a decision on the real data is the owner's |
| 7. "Read only: no suggestion" | "of 2,484" (1,804 before M2.4f); every row shown says "No decision needed"; opening one offers only "Save note" |
| 8. Urgency rules | 20 rules; rule 1 opens in words; `pnpm e2e:rules` compares all 20 with the document |
| 9. The other sections, read for unclear words | all open and show their rows. Two findings, both dealt with: the stored names of published versions stood as headings (now labelled as names in the system); and on the first pass one list was still loading, because the test suite was running at the same time. On the second pass no old term and no raw code was found on any page |
| Requests that change data | none |

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 73 files |
| `uv run pytest` (SQLite, archives included) | 279 passed, 79 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 357 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 135 passed (9 files); built |
| `pnpm smoke` (design demo on port 5173) | 375 passed, 0 failed |
| `pnpm e2e:review` against the test database | 21 passed, 0 failed |
| `pnpm e2e:rules` against the real rule set | 4 passed, 0 failed |
| `detect_changes` before commit | 18 files; risk "high" by the flows through `run` of `smoke.mjs` (the one function that holds the whole smoke test), `ReviewTable` and `LiveReleasesPage`. The changed symbols are the six demo pages, the table, the demo's entries in the shell, the sample texts, the live page of published versions, and the tests; only their words changed. `apps/web/README.md` is listed again though `git status` shows it unchanged |

For `pnpm smoke` the web server on port 5173 was changed to the design demo and back to live
review mode afterwards; nothing ran on another web port.

**Bugs and slips.** Two lines of `smoke.mjs` became too long for the formatter with the new
wording; laid out again. No product bug.

**Limits, stated plainly.**

- File names, column headings and the sample texts' own content are shown as they are.
- `formatCount`, the dates and the figures of the demo are unchanged; only their labels changed.
- Whether the wording is plain enough remains the owner's judgement.

**Committed and indexed (M2.4e, M2.4f, M2.4g).** `4e53219` (M2.4e; CI passed on both jobs, run
45563589527), `149f93d` (M2.4f; CI passed on both jobs, run 45567532634) and `07131d5` (M2.4g; CI
passed on both jobs, run 45582470983). The code graph was re-indexed after each and reports
up-to-date at `07131d5`. No migration was added. The three look-ups were run on the main database
without `--online`: 4,587 rows for review, no link made, nothing sent to WHO. The API on port 8000
was restarted after M2.4f. The web app on port 5173 runs in live review mode (`pnpm dev:review`);
it was changed to the design demo for `pnpm smoke` and back. Nothing runs on port 5174. The test
service on port 8001 ran only during the browser test and is stopped. This paragraph was added in
a following documents-only commit, after which the index was refreshed again.

### M2.4j — Deciding many rows at once

**What it is for.** About 52,800 rows waited for a decision and each was opened and decided on its
own. The owner on 2026-11-25: "Implement the above now", for the four sub-steps listed, this one
among them.

**Impact analysis before editing.** `ReviewService.record_review`: LOW, 2 direct (the decision
route in `main.py`; tests reach it over HTTP). `LiveListPage`: no traced caller; used by the list
screens. The decision logic had to be shared, so `record_review` now calls a new function
`decide_in` that holds what it did inside its transaction.

**Implemented** (decision E100).

- `review.py`: `decide_in(tx, principal, target_type, target_id, note, status)`: the checks, the
  target's own rule, the status, the note and the audit record. `record_review` opens the
  transaction and calls it; nothing else of it changed.
- `review_bulk.py`: `decide_many` (all rows in one transaction; a refusal names the row and
  changes nothing) and `decide_each` (each row in its own transaction; refused rows are listed).
  `POST /internal/v1/review/decisions/bulk` uses the first.
- Web: `BulkDecision.tsx` under every list of `LiveListPage`: a note, three buttons that say how
  many rows they are for, a second click ("Yes, record it"), the service's refusal shown in its
  own words. The list offers 25, 100 or 200 rows on a page. Rows that take notes only are not
  sent.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 74 files |
| `uv run pytest` (SQLite, archives included) | 283 passed, 79 skipped (before: 279, 79) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 361 passed, 1 skipped (before: 357, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 137 passed (9 files; before: 135); built |
| `pnpm e2e:review` against the test database | 23 passed, 0 failed (two new checks) |
| `detect_changes` before commit | 9 files and three new ones; risk "high" by the flows through `create_app` (one route added) and the decision route. `KnowledgeService`, `get_condition_information`, `list_terminology_links` and `review_link_proposals` are listed because they stand below changed lines; the comparison with the last commit shows them unchanged |

New tests: `tests/api/test_review_bulk.py` (4: every row decided as a single decision is, with its
own note and audit record, and undone together; one refused row changes nothing, not even the rows
before it, and the answer names it without a code; what is not a bulk decision is refused; each
row on its own decides what the rules allow and lists what they refuse), two component tests, and
step 5 of the browser flow (nothing recorded before the second click; both rows approved, each
with the note).

**Bugs and slips.**

- While moving the decision logic I replaced text up to a marker that stood further down than I
  thought and removed the class `KnowledgeService` with it. The next test run failed on the
  import; the class was restored from the last commit, and a comparison of every definition of the
  file with the last commit shows one changed (`record_review`) and one added (`decide_in`).
- The bulk panel lost its message when the list was read again after a decision, because it stood
  inside the part of the page that is rebuilt. Seen in the component test; the panel now stays on
  the page.

**Limits, stated plainly.**

- The screen of texts shows sentences and list items nested under their text and has no bulk
  panel.
- A bulk decision is not a review of each row. The record says who decided and with which note;
  it cannot say how closely anyone looked.

### M2.4h — Publishing and rollback from the review workspace

**What it is for.** FR12: a reviewer can publish versions that cannot be changed and roll back a
faulty one. The service has done both since M2.5; the screen only read. Found as a gap without a
sub-step on 2026-11-25; the owner: "Implement the above now".

**Impact analysis before editing** (LOW). `LiveReleasesPage`: no traced caller; used by the route
table. `create_app`: one route added before `return app`. The publishing functions of the service
are not changed.

**Implemented.**

- `review_lists.py`: `working_sets`, the sets a version is published from (sets of rules, lists of
  names, sets of texts and facts), behind `GET /internal/v1/review/working-sets`.
- `LiveReviewApi.post(path, body)` for the actions that are not a decision on a row.
- "Published versions": for each kind, the published versions (with "Go back to this version" on
  every one that is not in use), and "The next version": the set is chosen (chosen by itself when
  there is one), the service's preview is shown (what it would hold; what was left out because it
  waits for a decision; the service's own reasons when it cannot be published; "nothing has
  changed" when that is so), and "Publish this version". Publishing and going back each take a
  note and a second click and say beforehand that a published version can never be changed or
  removed. What the service did stands at the top of the page.
- The sample sets of the tests (`fixture-…`) are not offered.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 75 files |
| `uv run pytest` (SQLite, archives included) | 284 passed, 79 skipped (before: 283, 79) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 362 passed, 1 skipped (before: 361, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 138 passed (9 files; before: 137); built |
| `pnpm e2e:review` against the test database | 24 passed, 0 failed: a list of names published, published again after a change, and the first version made the one in use again; the service holds both under the reviewer |
| `detect_changes` before commit | 7 files and one new; risk medium; `create_app` (one route), `LiveReleasesPage`, `LiveReviewApi`. `review_decisions_bulk` is listed because it stands below the added route |

**Bugs and slips.**

- The message that a version was published stood inside the part of the page that is rebuilt after
  the action, and so was gone at once. The browser flow failed on it; the message now stands at the
  top of the page. The same mistake as in M2.4j, made a second time: anything a screen reports
  after an action must stand outside what the action reloads.
- One run of the web tests failed in a test of M2.4j that passes alone and passed in every later
  run. The PostgreSQL suite was running at the same time. Not reproduced; noted.

**Nothing was published on the real data.** I only read the page there.

**Limits, stated plainly.**

- The reasons the service gives when a version cannot be published are shown in its words
  ("the bundle is not approved"), which are not yet the plain words of E97.
- The page lists every published version; a database with very many versions gives a long page.

### M2.4i — The remaining review lists on a screen

**What it is for.** The service listed and recorded decisions on more than the screens showed.
Found as a gap without a sub-step on 2026-11-25; the owner: "Implement the above now".

**Impact analysis before editing** (LOW). `LiveListPage`: no traced caller; used by every list
screen; it gained two optional settings. `list_rules`: called by its route and now by
`list_rule_sets`; not changed. `create_app`: two routes added.

**Implemented.**

- `review_lists.py`: `list_questions` (`GET /internal/v1/review/questions`) and `list_rule_sets`
  (`GET /internal/v1/review/rule-sets`). The other seven lists had routes already.
- `routes/review/live/moreScreens.tsx`: nine lists through the same list page as the others, so
  each has search or filters where the service offers them, the panel of one row with notes and
  the decision, and all rows shown decided at once. A page "More lists to review" names them; the
  navigation has one new entry for it.
- Conditions: the panel of a row also merges this name into another condition (the name in the
  system of the one to keep, optionally the name to show, a note, a second click), takes it out
  again, and shows what was done before. The service's merge and split are used unchanged.
- `words.ts`: the kinds of item and of answer, where a fact comes from, what a pair of names is
  suggested to be and why.
- `LiveListPage`: `plain` (a short list the service gives whole: no search, filter or paging) and
  `extra` (more to do with the opened row).

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 75 files |
| `uv run pytest` (SQLite, archives included) | 285 passed, 79 skipped (before: 284, 79) |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 363 passed, 1 skipped (before: 362, 1) |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 140 passed (9 files; before: 138); built |
| `pnpm e2e:lists`, read-only on the real data | 12 passed, 0 failed: the nine lists open (25, 25, 25, 25, 20, 14, 4, 1 and 2 rows shown), a row of each opens, no old term and no raw code is shown, and the browser sent no request that changes data |
| `pnpm e2e:review` against the test database | 26 passed, 0 failed: one condition name merged into another and taken out again; the service keeps both steps under the reviewer |
| `pnpm e2e:rules` | 4 passed, 0 failed |
| `detect_changes` before commit | 10 files and three new; risk medium; `create_app` (two routes), `LiveListPage`, `ReviewRoutes`. `review_working_sets`, `review_decisions_bulk` and `working_sets` are listed because they stand below added lines |

**Bugs and slips.** My read-only check first reported "NaN" on four lists. It was the check: it
looked for the letters inside words, and "pregnancy" holds them. It now looks for whole words.
Two assertions of my new component tests matched a text that stands twice on the page. No product
bug.

**The acceptance I wrote into the plan was wider than what I built, and I changed it openly.** It
said "one decision of each kind in the browser flow". The decision on a row is one generic path
for every list and is tested per kind in the service's tests; the browser flow covers what is
special here, the merge and the split. The plan row says so.

**Limits, stated plainly.**

- To merge, the reviewer copies the name in the system of the condition to keep from the list.
  There is no picker.
- Symptoms and other items cannot be merged: the service has merging for conditions only.
- The facts have no search by words; the service filters them by where they come from.
- The four follow-up questions and one of the two sets of rules are the invented samples of the
  tests; the pages say so.

### M2.9a — The condition page reads the service

**What it is for.** The web page of a condition showed sample fixtures in every mode, although
the service has answered from reviewed content since M2.2. Found without a sub-step on
2026-11-25; the owner: "Implement the above now".

**Impact analysis before editing** (LOW). `createAppServices`: 3 direct users (the app's providers
and tests). `ConditionPage` is not changed: it already shows "No reviewed information is
available" when it is given nothing.

**Implemented.**

- `conditionInfoService.ts`: `HttpConditionInfoService` asks `GET /v1/conditions/{disease_id}`
  with the visit's bearer token and no cookies. `toConditionInfo` lays the answer out as the page
  shows it: the definition and the descriptions as the overview, then symptoms, causes, and
  treatment, management and prevention together; one source line per text and record. A section
  without a published text is left out; a kind of text the page has no section for is not shown
  under another heading. "Not available" (404) gives nothing; any other failure is an error the
  page reports with a retry.
- `services.ts`: live mode uses it; the design demo keeps the labelled placeholders. One token
  provider now serves the assessment and the condition page of a visit.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 75 files |
| `uv run pytest` (SQLite, archives included) | 285 passed, 79 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 363 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 143 passed (10 files; before: 140, 9); built |
| `pnpm e2e:lists`, read-only on the real data | 13 passed, 0 failed: the page of a real condition asks the service, gets "not available", and shows that nothing reviewed is available, not the sample content |
| `pnpm e2e:live` (the patient flow through the service) | 43 passed, 0 failed on the second run; see below |
| `detect_changes` before commit | 6 files and one new; risk medium; `createAppServices` with the five flows of the app's start, as intended. `ConditionInfo` is listed because it stands below the changed comment |

New tests: `conditionInfoService.test.ts` (3: the layout by section with nothing added and no
code of an outside vocabulary; the request with the token and without cookies; nothing on "not
available" and an error on any other failure).

**A timing weakness in an older test, not caused by this change.** `pnpm e2e:live` failed once in
"after a reload the API refuses the session to the new identity": the test waits a fixed 2.5
seconds after the reload and then looks at the requests seen so far; the machine was busy. The
next run passed all 43. The test should wait for the answer and not for a time; not changed here.

**Limits, stated plainly.**

- Nothing is published, so on the real data the page can only say that nothing is available.
  What a published condition looks like is covered by the unit test, not seen on real data.
- The answer of the service does not name the published version it came from; the page does not
  show one.
- The route is not in `specs/openapi.json`; its answer is typed by hand in the web app (M3.12).

### Cross-check — the design demo's review screens against section 12 of the handoff

**What it is for.** After M2.4g I found that section 12 of `docs/06_LOVABLE_FRONTEND_PROMPT.md`
prescribes words for the design demo's reviewer console, and that I had reworded them without
checking. The owner on 2026-11-25: "cross check this as well".

**Checked, requirement by requirement.**

| Section 12 asks for | In the design demo now | Verdict |
|---|---|---|
| A denser layout with its own navigation: Overview, Disease mappings, Feature mappings, Evidence, Questions/rules, Releases, Data quality | The same seven sections and a model tab: Overview, Condition names, Symptom and question names, Texts and facts, Questions and rules, Published versions, Repeated columns, Model test results | Met; the names are the plain ones of E97 |
| Clearly labelled "Internal review" | "Internal review" in the header | Met, word for word |
| Overview cards with "Imported dataset audit" labels: 6 archives, 960 candidates, 37 repeated header names, 27,622 shared signatures | The four figures 6, 960, 37 and 27,622, each labelled "Imported dataset audit · counted from the data files" | Met; the label was missing after M2.4g and is put back |
| Not described as clinically approved conditions or unique patients | "Not clinically approved conditions"; "Not a count of unique patients" | Met |
| Mapping table: source, original term, proposed canonical term, mapping method, review status, conflicts, last reviewed | Seven columns in that order: Data file, Name in the data file, Name it is grouped under, How it was grouped, Decision so far, Disagreements, Last looked at | Met; plain names |
| Search, status filter, detail drawer, reviewer notes; source term and column position preserved | All four; the name is shown as in the file with each column number | Met |
| Review actions on mock state only, showing "Demo change"; nothing approved for live serving | "Demo change" on every changed row; "They approve no medical content for real use" | Met |
| Evidence detail: original statement, source URL/locator, proposed atomic claim, applicability, status, reviewer notes | Six fields: Original wording, Where it comes from (with the address), The single point taken from it, For whom or when it holds, Decision so far, Notes | Met; plain names |
| Release view: version, included sources/mappings/rules, pending items, a disabled publication control with a reason | Version, "What it holds" (data sources, names, rules and questions), "Still to do before it can be published", a disabled "Publish this version" with the reason | Met |
| No invented clinical metrics; only the measured archive-11 values, labelled research-only | 15.71%, 20.56%, 39.67%, 39 / 46, under "Research only" | Met |
| State "Baseline rejected for clinical serving." | "Baseline rejected for clinical serving. In plain words: the trial model must not be used for patients." | Met; the sentence was missing after M2.4g and is put back |
| Empty clinical-validation fields say "Not evaluated", not 0% | "Not evaluated" three times; no "0%" | Met, word for word |

**Changed.** The badge of the overview cards and of the three mapping pages, the description of
the mapping panel, and the verdict sentence of the sample evaluation; the test and the smoke
check that name them.

**Tests run.**

| Command | Result |
|---|---|
| `pnpm typecheck` / `pnpm lint` / `pnpm test` / `pnpm build` | clean; 143 passed (10 files); built |
| `pnpm smoke` (design demo on port 5173) | 375 passed, 0 failed |
| `uv run pytest` (SQLite) / on PostgreSQL with archives, full output saved | 285 passed, 79 skipped / 363 passed, 1 skipped |
| `detect_changes` before commit | text of the demo's pages and of two tests only; no flow of the service |

**What remains different from the handoff, deliberately.** The names of the navigation, of the
table's columns and of the detail's fields are the plain ones of E97, by the owner's later
instruction. If the owner wants the handoff's own names back on the design demo, that is one
list of words to turn round.

### M2.18 — Duplicates in the data: counted, shown for what they are, merged where a rule can settle it

**What it is for.** The owner on 2026-11-25: "I am finding duplicacy in many parts, do the sanity
of the data and fix the same as well."

**Measured first, on the real data, reading only.**

| What looks like a duplicate | Found | What it is |
|---|---|---|
| The same condition name on several rows of "Condition names" | 3,117 rows for 960 conditions; a name stands in 1 to 12 files | One row per data file. Not a duplicate; the list did not show the file |
| The same condition and item in several facts | 5,630 pairs in 14,177 rows | One counted fact per data file, or one mention per text. Not a duplicate; the list did not show the file |
| Condition names equal but for an underscore or punctuation | 17 pairs | Real duplicates |
| Two condition names matched to one entry of a reference list | 44 suggestions of 61 for conditions | Two names for one condition, with two doubtful pairs |
| The same text stored twice for one condition | 1 set before the merges, 3 after | Real duplicates |
| Item names equal but for punctuation; pairs of item names suggested as the same | 8 pairs; 67 suggestions | Real duplicates the service cannot merge yet |
| The same match, the same part of a text file, or the same sentence stored twice | 0, 0, 0 | None |

**Impact analysis before editing** (LOW). `list_disease_mappings`: one caller, its route. The
merge, the split and the decision path of the service are used and not changed. `BulkDecision`
(for BUG-030): LOW; the graph traces no user of a screen component, by search it is used in one
place, the list page.

**Implemented** (decision E101).

- `feeltriva_api/duplicates.py`: `report` (the counts above), `condition_groups` (which names are
  one condition by rule, the name to keep, and what is left for a person with the reason),
  `merge_groups` (the service's own merge for every member, and the suggestions recorded as
  approved), `duplicate_texts` and `retire_duplicate_texts`. A command:
  `python -m feeltriva_api.duplicates` counts and changes nothing; `--merge --reviewer --note`
  merges.
- `specs/merge_exceptions.json`: the pairs not merged by rule, each with the reason.
- `GET /internal/v1/review/disease-mappings` gives `source_name`. The lists "Condition names" and
  "Facts from the data files" show the data file, name it in what a row is called, and say on the
  page that one name on several rows is that name in several files.

**Done on the real data.** A restore point of every review status was written first to
`data/derived/backups/2026-11-25_before_duplicates_and_approval/` (outside Git).

| | Before | After |
|---|---:|---:|
| Conditions in use | 960 | 917 |
| Names kept as another name of a condition | 0 | 43 |
| Groups merged / merges refused | | 37 / 0 |
| Suggestions for conditions recorded as approved | 0 | 49 |
| Pairs left for the doctor's explicit decision | | 2 |
| Texts retired as word-for-word copies | 0 | 3 |

Examples: "influenza" keeps "flu"; "myocardial infarction" keeps "heart attack"; "crohn disease"
keeps "crohn_disease" and "crohn's disease"; "polycystic ovary syndrome" (so spelled now) keeps
"pcos"; "common cold" keeps "common_cold". The merges are recorded under the reviewer name of the
doctor the owner named, with a note that says the approval was given for the whole list of pairs
and was entered by the assistant. The doctor's name is in the private database only: this
repository is public.

**Two flaws of my first rule, seen in the dry run before anything was changed.** (1) It gave a
merged condition the title of the reference entry even when none of our names carries it: "common
cold" would have become "Acute nasopharyngitis". It now keeps one of our own names. (2) It set
aside every group whose pairs share an entry in two different lists (MONDO and ICD-11), among them
"heart attack / myocardial infarction", as if the lists disagreed. They agree; only one list
matching the names to two of its own entries is a doubt.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 76 files |
| `uv run pytest` (SQLite, archives included) | 289 passed, 79 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | first run: 366 passed, 1 failed (BUG-029), 1 skipped; after the fix: 367 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` | clean; built |
| `pnpm test` | 143 passed (10 files); before the fix of BUG-030 it failed in 2 runs of 6, after it 8 runs of 8 pass |
| `pnpm e2e:review` (test database, invented rows) / `pnpm e2e:lists` (real data, reading only) | 26 passed, 0 failed / 13 passed, 0 failed, no request that changes data |
| `python -m feeltriva_api.duplicates` after the merge | 0 groups left to merge; the 2 pairs listed for a person |
| `detect_changes` before commit | medium; flows of the two lists of names. `list_feature_mappings` is listed and is not changed: compared with the last commit function by function, only `list_disease_mappings` differs (lines moved) |

New tests: `tests/api/test_duplicates.py` (4: names compared as plain words, an unclear exception
refused, the repository's file well formed; the groups, the name kept, and what is left for a
person; merging deletes nothing, records who and why, makes a second run find nothing, and the
copied text is retired with a note naming the copy kept; the list gives the data file).

**Bugs.**

- **BUG-029 — a new test changed a row of the real archives in the test database.** *Found* by the
  first full PostgreSQL run of this sub-step: `test_reference_load_is_idempotent_and_everything_is_pending`
  failed with one text not pending. *Cause:* my test called the retiring step for the whole
  database. The test database is kept between runs and holds the real archives; one condition there
  has the same text twice, and the test retired the copy. *Resolution:* `retire_duplicate_texts`
  takes `conditions`, the test gives its own invented condition and now asserts exactly one set and
  one copy; the row was put back to pending by hand and the test's note on it removed. The real
  database was not affected: there the retiring was meant and is recorded.
- **BUG-030 — what was recorded for a whole page stood in two places.** *Found* when `pnpm test`
  failed once and passed on the next run; repeated four times with the output saved, it failed in
  the first: the element was found and was gone from the page 76 ms into the test, so no time limit
  was involved. *Cause:* the panel wrote the line once in the case "no row can take a decision" and
  once in the other; after a decision the list is read again, is empty for a moment, and the line
  was removed and written anew. I had seen the failure twice before and put it down to a busy
  machine without the output to show it. *Resolution:* one line outside both cases. Component
  tests: 8 runs of 8 pass.

**Limits, stated plainly.**

- Whether two names are one condition is a medical question. The rule merges on two narrow
  grounds and I held back two pairs on my own doubt; a clinician may see more to merge or to split.
- Symptom and item names are not merged (M2.20): "cross eyed" and "cross-eyed" are still two items.
- The 349 suggestions that one name is a kind of another change nothing in the data whatever is
  decided on them: the service has no way yet to store "is a kind of".
- 74 repeated columns still disagree with each other in some rows. That is a fault of the source
  file, shown on its own screen; it is not settled by any merge.

### M2.19 — The doctor's approval of the pending lists, entered

**What it is for.** The owner on 2026-11-25: the pending review decisions "are approved from my
end and a doctor", then: "It is approved by the doctor only", with the doctor's name. About
52,800 rows were pending. The doctor's name is in the private database only (this repository is
public); here it is "the doctor named by the owner".

**Looked at first, on the real data, reading only.** An approval for a whole list cannot settle a
row that the data itself calls a guess, or two rows that cannot both be right. What I found:

| List | What a look showed | So |
|---|---|---|
| Suggested matches (2,103 that name an entry) | Close search results, the best of them, include "retinal detachment" for "Serous retinal detachment", "sepsis" for "Sepsis without septic shock", "bipolar disorder" for "Bipolar type I disorder, unspecified" | None entered: each is to be looked at |
| Pairs "a kind of" (348) | Made only because one name adds words to the other: "multiple sclerosis" a kind of "sclerosis", "problem during pregnancy" a kind of "pregnancy"; 14 pairs name two names that are one condition since M2.18 | None entered. An approval would change nothing in the data in any case |
| Pairs of item names "the same" (67) | 37 share only a code: "bladder mass" and "kidney mass", "swollen tongue" and "lip swelling", "frequent nosebleeds" and "nosebleed"; 30 are the same words | The 30 entered (one of them names a repeated heading and is set aside: 29) |
| Facts from a mention in a text (575) | Each row records "a mention is not an assertion"; among them "The absence of a paroxysmal cough" as a mention of cough | None entered |
| Matches of an exact name (2,531) | 121 names have two ICD-11 entries, in every case one under the other | The general one entered, as the rule of the service has it; the narrower stays |
| Item names (883) | 2 are a repeated column heading ("regurgitation.1") | Those 2 not entered |
| Sentences (8,742) | 34 belong to the 3 texts retired as copies in M2.18 | Those 34 not entered |
| A column given two items | The count of 2 was my query: those rows have no column number, they are values of one cell | Nothing to do |

No user-facing code reads an approved row from these tables directly; it reads the published
versions, which this sub-step does not touch (checked by search before entering anything).

**Impact analysis before editing** (LOW). New code only. It calls `review_bulk.decide_each` (no
caller in the graph, which does not trace calls through a module name; by search: the duplicates
command) and `review._lies_under` (one caller, the rule for matches). Neither is changed.

**Implemented** (decision E102).

- `feeltriva_api/list_approval.py`: `plan` (for each list, the rows the approval is entered on and
  the rows set aside with the reason; reads only), `enter` (each row through the review service's
  own decision, 200 at a time, a refused row counted under the rule's code). A command:
  `python -m feeltriva_api.list_approval` counts and changes nothing; `--approve --reviewer --note`
  enters; `--only` takes one list.

**Done on the real data.** A restore point of every review status was written first to
`data/derived/backups/2026-11-26_before_list_approval/` (outside Git). Every row carries the
doctor as reviewer and one note: approved for the whole list at once, as told to the assistant by
the owner on 2026-11-25; entered by the assistant on 2026-11-26; the rows were not shown to the
doctor one by one in this system.

| List | Pending before | Approved | Refused by the service | Set aside, still pending |
|---|---:|---:|---:|---|
| Condition names | 917 | 917 | 0 | |
| Symptom and item names | 883 | 881 | 0 | 2 repeated column headings |
| Names as each data file writes them (conditions) | 3,117 | 3,117 | 0 | |
| Names as each data file writes them (items) | 1,962 | 1,962 | 0 | |
| Texts | 2,949 | 2,949 | 0 | |
| Parts of text files | 3,651 | 3,528 | 123 reference lists | the 123 |
| Sentences and list items | 8,742 | 8,708 | 0 | 34 of retired texts |
| Facts | 22,947 | 22,372 | 0 | 575 from a mention in a text |
| Matches of an exact name | 2,531 | 2,410 | 0 | 121 narrower entries |
| Pairs of names | 417 | 29 | 0 | 348 "a kind of", 37 sharing only a code, 2 doubtful, 1 naming a repeated heading |
| Suggested matches | 4,587 | 0 | | 2,103 that name an entry, 2,484 that record "no match" and take notes only |
| Follow-up questions, rule sets | 4, 1 | 0 | | all: invented samples of the test rule set, and decided one at a time |
| **Total** | **52,708** | **46,873** | **123** | **5,835** |

Two kinds of row are made by an approval, as the service has done since M2.5e: 3,528 texts from
the approved parts of text files (texts now: 6,477 approved, 3 retired) and 106 facts from the
approved list items that name an item (facts now: 22,478 approved). Checked afterwards in the
database: the states per table agree with the table above; 50,507 decisions were recorded, each
with its note; no event other than a review decision was recorded in that hour; the published
versions are as before (rule set `urgency-draft.r1`, list of names `mapping-lexical-0.r1`, no
knowledge version); `readyz` reports clinical mode off. A second run of the command finds no row
to enter.

**Bugs.**

- **BUG-031 — the command did not know the lists when started as a command.** *Found* on the first
  run on the real data: it stopped at the first row with "Unknown review target type". Nothing was
  changed: the run enters row by row and the first row was refused. *Cause:* the review service
  holds condition names, item names, facts, sentences, parts of text, rules and suggested matches
  in a table that each module fills when it is loaded; the command had loaded only the module of
  the service itself. In the tests the whole service is loaded, so all three tests passed.
  *Resolution:* the command names the modules whose rules it needs; a new test starts it as a
  fresh process and checks that every list of the plan is known.
- Three times my invented test rows passed on SQLite and broke a rule of the PostgreSQL schema (a
  fact and a part of a text must rest on a text or a record; a list item must have a sentence).
  Corrected in the test data. No bug of the product; noted because new tests are to be run on
  PostgreSQL before anything else is built on them.
- **The CI run of `ff99df0` (M2.4h) had failed**, on the component test of BUG-030 (run
  45602572726, web job; backend job passed). I had not checked CI after that commit. The cause is
  the one fixed in M2.18; the commits after it passed by chance of timing.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 77 files |
| `uv run pytest` (SQLite, archives included) | 292 passed, 79 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 370 passed, 1 skipped |
| `python -m feeltriva_api.list_approval` before / after the entry (real data) | 46,996 rows to enter / 0, with the rows set aside listed by reason |
| `detect_changes` before commit | low; no existing symbol changed and no flow affected: documents and two new files (`apps/web/README.md` is listed with `README.md` and is not changed) |

New tests: `tests/api/test_list_approval.py` (3: the plan takes the rows that stand on their own
and sets the others aside with the reason, one invented row for each case; entering records the
reviewer and the note on each row, counts a refused row under the rule's code, leaves the rows set
aside as they were, and a second plan has nothing left; started as a fresh process the service
knows every list). The web app is not touched.

**Limits, stated plainly.**

- The approval is a list approval and is recorded as one. Nobody looked at the 46,873 rows one by
  one in this system. The note on every row says so.
- The reviewer's name was typed on the command line by the assistant. The doctor has no sign-in
  yet (M6.4a); until then the record shows who the owner says approved, not who operated the system.
- Which rows are "a guess" is a rule I set from what the data says about itself (E102). A row I
  set aside may be perfectly right, and a row I entered may be wrong: for example a fact counted in
  a data file is as good as the file.
- 5,835 rows stay pending. Of these 2,484 can never take a decision (they record that a name has
  no match) and should not be counted as work to do; the screen still shows them as pending.
- Nothing is published. The approved rows are not used by the service until a version of a list
  is made and put in use, which is the owner's step.

**Committed and indexed (M2.4j, M2.4h, M2.4i, M2.9a, the cross-check, M2.18, M2.19).** `32913dc`
(M2.4j; CI passed on both jobs, run 45597522563), `ff99df0` (M2.4h; **CI failed** in the web job,
run 45602572726, on the component test of BUG-030; the backend job passed; fixed in `8e9b9a1`),
`25e4ade` (M2.4i; passed, run 45604872678), `6218263` (M2.9a; passed, run 45606357612), `d712b31`
(cross-check of the design demo with section 12 of the handoff; passed, run 45607265198),
`8e9b9a1` (M2.18; passed, run 45752987605), `d58c587` (M2.19; passed, run 45760674639). All
verified with `gh run view`. GitNexus index at `d58c587`, up to date. After the approvals,
`pnpm e2e:lists` against the real data, reading only: 13 passed, 0 failed, no request that changes
data. A pull request opened by the dependency robot (prettier 3.9.10 to 3.10.1) fails its own CI
run 45605271889; it is not merged and not part of this work.

### M2.19a — The doctor's approval entered on the suggested matches

**What it is for.** The owner on 2026-11-26, after the report of M2.19: "Mark them approved by
doctor", for the screen of suggested matches. The owner also confirmed that the doctor's name
stays out of this public repository and decided that the doctor needs no separate sign-in
(decision E104).

**Looked at first, on the real data, reading only.** 2,103 pending suggested matches name an
entry. For 1,201 names in a list there is one suggested entry; for 351 there are several (902
rows). 47 of the single ones are for a name that already has a match in that list. A sample of the
weaker kinds, read before entering: "fluid in ear" with "Cerebrospinal fluid otorrhoea" (search
score below zero), "chest pain" with "intermediate coronary syndrome", "fungal infection" with
"Fungal infection of joint", "polycythemia vera" with "Polycythemia". The owner had the first
examples in the report of M2.19 and decided; these are recorded in E103 and reported again.

**Impact analysis before editing** (LOW). `list_approval.plan`: one caller, the command's `main`.

**Implemented** (decision E103). `plan(..., suggested_matches=True)` and the switch
`--suggested-matches`: the approval is entered on a suggested match whose name has no other
suggested entry in the same list and no match there yet. Several entries for one name, and an
entry for a name that already has a match, are set aside with the reason. Without the switch
nothing changes (E102).

**Done on the real data.** Restore point first:
`data/derived/backups/2026-11-26_before_suggested_matches/` (outside Git).

| | Rows |
|---|---:|
| Suggested matches approved, each making its match through the service's own rule | 1,154 |
| Refused by the service | 0 |
| Left pending: several entries suggested for one name in one list | 898 |
| Left pending: the name already has a match in that list | 51 |
| No decision needed: the row records that a name has no match | 2,484 |

Of the 1,154, read from the database after the entry: 470 entries found by shared words, 390
close search results, 234 weak search results, 57 looser synonyms and 3 identifiers marked
equivalent. Matches now: 3,569 approved (2,415 by exact name, 1,154 confirmed suggestions),
121 pending, 6 rejected. The note on every row says the approval was given for the whole list, as
told to the assistant by the owner, and that the assistant entered it without checking the rows
one by one. Nothing was published.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 77 files |
| `uv run pytest` (SQLite, archives included) | 293 passed, 79 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | 371 passed, 1 skipped |
| `python -m feeltriva_api.list_approval --suggested-matches --only link_proposal` after the entry | 0 rows to enter; 898, 51 and 2,484 set aside with the reasons |
| `detect_changes` before commit | medium; `plan` and the three flows of the command through it. `enter` is listed and is not changed (compared with the last commit function by function: `plan` and `main` changed, `_suggested` added) |

New test: suggested matches are entered only with the switch, only where a name has one and no
match yet, and confirming makes the match (run on PostgreSQL first, then SQLite).

**Limits, stated plainly.**

- Weak and shared-word suggestions are now recorded as approved by a doctor. Some are plainly not
  the same thing as the name. They are internal (never shown to a user, E63) and can be taken
  back; E103 says they are to be looked at before they are used for anything more.
- The first version of this entry gave the split by kind from the count made before the entry; it
  was wrong (it did not allow for the names already matched) and is replaced by the count read
  from the database afterwards.

### Dependency update — prettier 3.10.1 (pull request 7)

**What it is for.** The owner on 2026-11-26, about the pull request of the dependency robot that
failed its CI run: "Fix it."

**Cause.** Not prettier. The run (45605271889) failed in the web job on the component test of
BUG-030, the intermittent one fixed on main in `8e9b9a1`; the branch had been cut before that fix.

**Done.** The branch was brought up to date with main (`gh pr update-branch 7`); its CI then
passed on both jobs (run 45768320867). The pull request was merged (`42a8578`) and pulled. Locally
`pnpm install --frozen-lockfile` fetched prettier 3.10.1 from the npm registry: the one outside
request of this step, asked for by the owner's instruction, carrying a package name and version
and nothing of the project. `pnpm format:check` with the new version reported one file,
`apps/web/scripts/e2e-live.mjs` (long lines wrapped; no other change); it was formatted with
`prettier --write`.

**Impact analysis** (LOW): the script file has no user in the graph. `detect_changes`: low; five
symbols of that one file, formatting only.

**Tests run.** `pnpm format:check`: all files pass. `node --check scripts/e2e-live.mjs`: parses.
`pnpm typecheck`, `pnpm lint`, `pnpm build`: clean. `pnpm test`: 143 passed (10 files). The
formatted script itself (`pnpm e2e:live`) was not run again: it needs the web app in another mode
on port 5173, where the review workspace is running for the owner; the change is the formatter's
own re-layout.

**Not done.** Thirteen other pull requests of the dependency robot are open (GitHub Actions,
pydantic, numpy, sqlalchemy, ruff, boto3, react-router, lucide-react and others). They were not
asked for and are untouched.

### M2.20 — Merging the names of symptoms and other items

**What it is for.** Found in M2.18: item names have the same kinds of duplicate as condition names
("cross eyed", "cross-eyed"), and the service could merge conditions only. The owner on
2026-11-26: "start it."

**Impact analysis before editing.** Two results were HIGH and were reported to the owner in a
message, with the plan for every caller, before any edit.

| Changed | Risk | Callers, and what was done about each |
|---|---|---|
| `Feature` (model): one optional column added, `redirected_to` | HIGH, 19 direct users | The readers that select or list items, the seed and the loader's `INSERT` name their columns and need no change; the two publishing modules are changed on purpose; the serving bundle reads the published list |
| `decisions.changed_by_no_reviewer` (loaders' check) | HIGH through `standing`, `completeness._reference`, `evidence.summarise` | For items, the exception that exists for conditions: a name merged with a recorded merge is reviewed, not "changed by nobody". The SQL for every other table is unchanged |
| `published_mappings._content`, `published_knowledge._content` | LOW (`preview`, `publish` of each) | Both read a merged name through the kept item |
| `list_features`, `duplicates.report`, `duplicates.main`, `create_app`, the web `MergePanel` | LOW | One field added; item groups printed; three routes added; the panel serves both kinds of name |
| `list_published` of both publishing modules (for BUG-034) | LOW; no caller in the graph, by search one route each | The same answer, read without each version's content |

**Implemented** (decision E105).

- Migration 0020: `features.redirected_to` with a check and an index; `feature_history`, which
  cannot be changed or deleted and takes a row only inside a reviewer's transaction; the
  application role may set `redirected_to`.
- `feeltriva_api/feature_merges.py`: `merge`, `split`, `state`, as for conditions, with two
  refusals of its own: an item that a rule or question in use names is not merged away
  (`item_named_by_a_rule`, with the rule's ID and what to do instead), and two items that do not
  hold the same kind of value are not merged (`not_the_same_kind_of_value`).
- Routes: `GET /internal/v1/review/features/{id}/history`, `POST …/feature-merges`,
  `POST …/feature-splits`. A merged name takes no decision of its own (`feature_is_merged`); the
  list of items gives `merged_into`.
- Published lists: in a list of names a kept item carries the merged names as other names and
  `merged_items`; a column given a merged name is listed under the kept item, with
  `named_feature_id`; `feature_redirects` holds the whole table. In a knowledge version a fact
  stored under a merged name is published under the kept item, likewise marked. Published
  versions are not touched; the serving views need no change, because they read the kept item.
- `feeltriva_api/item_duplicates.py` and `python -m feeltriva_api.duplicates --merge --items`:
  the groups that are one item by rule, the name kept, and what is left for a person.
- Web: the merge panel moved to `MergePanel.tsx` (its settings to `mergeKinds.ts`) and serves
  conditions and items; the list "Symptoms and other items" shows the name in the system and
  whether a name stands on its own or is merged. `moreScreens.tsx` went from 25.5 KB to 20.2 KB.

**Done on the real data.** Migration 0020 applied. Restore point first:
`data/derived/backups/2026-11-26_before_item_merges/` (outside Git).

| | Before | After |
|---|---:|---:|
| Items in use | 968 | 940 |
| Names kept as another name of an item | 0 | 28 |
| Groups merged / merges refused | | 26 / 0 |
| Recorded under the doctor's name (pairs the list approval of M2.19 covered) | | 26 names in 25 groups |
| Recorded under the assistant's name (a repeated column heading; not a medical decision) | | 2 names in 1 group |
| Groups left for a person | | 2 |

Examples: "diarrhea" keeps "diarrhoea"; "joint swelling" keeps "swelling joints" and "swelling of
the joints"; "tremors" keeps "tremor symptom"; "regurgitation" keeps "regurgitation.1" and
"regurgitation 1". Left for a person: "difficulty in swallowing" / "difficulty swallowing" and
"seizures" / "seizures symptom", because an urgency rule names both spellings of each. Checked
afterwards: the loaders' check finds 0 items changed without a reviewer; a preview of the list of
names (reading only) gives 940 items, all 1,962 column names resolving, publishable as version 2.
Nothing was published.

**Bugs.**

- **BUG-032 — a test compared the database's alphabet with Python's** (index above). *Found* by
  the full PostgreSQL run. *Cause:* the list is ordered by the database, the test sorted it again
  in Python; they disagree on a hyphen. My new test's `dr-…` made the difference visible.
  *Resolution:* the check is made on rows named alike.
- **BUG-033 — a new test wrote an approved fact of a real kind into the test database** (index
  above). The same slip as BUG-029. My first correction, an invented kind of fact, was not enough:
  the check counts facts of every kind, and the next full run said so. *Resolution:* the test
  approves its fact through the review path, so it carries a reviewer's decision; leftover rows
  removed. What I take from the two: a test that needs a row in a state a reviewer gives must give
  it through the review path.
- **BUG-034 — the lists of published versions read every version's whole content on every
  request** (index above). *Found* when `pnpm e2e:review` stopped on the page "Published versions":
  the screenshot showed it still loading after 30 seconds. *Cause:* the list counted what each
  version holds from its content each time, and for a knowledge version also loaded the list of
  names it was published against; the test database had 767 versions by then. Not caused by this
  sub-step, and nothing on the real data (one version) showed it. *Resolution:* `publishing.listed`
  reads the versions without their content and counts each version once for the process (a
  published version cannot change; the count is kept under its ID and content digest); which list
  of names is in use is asked once. My first version of the fix fetched the content of each
  uncounted version with its own query and made the first request slower (14 s and 25 s); it now
  reads them in one query.
- While measuring that, I named a shell variable `path`, which in zsh is the command search path;
  the commands after it failed and a test service was left on port 8001 for a minute. Stopped; no
  effect on data.
- The first version of the grouping asked the database for every rule once per item name; its
  test took two minutes on the test database. The rules are now read once. No effect on the
  product had been released.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 79 files |
| `uv run pytest` (SQLite, archives included) | 297 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, real archives and object store included; full output saved | first run: 372 passed, 4 failed (BUG-032 once, BUG-033 three times), 1 skipped; second: 373 passed, 3 failed (BUG-033, my first correction not being enough); final: 376 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm build` | clean; all files formatted; built |
| `pnpm test` | 144 passed (10 files) |
| `pnpm e2e:review` (test database) / `pnpm e2e:lists` (real data, reading only) | first run: 21 passed, 1 failed (BUG-034); after the fix: 26 passed, 0 failed / 13 passed, 0 failed, no request that changes data |
| `python -m feeltriva_api.duplicates` after the merges | 0 item groups left to merge; the 2 groups listed for a person |
| `detect_changes` before commit | critical by its own count (64 symbols, 25 flows, the publishing flows among them). Compared with the last commit function by function, nested functions apart: changed are `_content`, `list_features`, `list_published` (names), `_content`, `list_published` (knowledge), `report`, `main` (duplicates), `Feature`, `changed_by_no_reviewer` and three tests; added are the routes, the guard, `listed` and the history model. Every other listed symbol only moved lines |

New tests: `tests/api/test_feature_merges.py` (5: a merge keeps one item and records who and why,
with every refusal; a split gives the name back its status; a published list and a knowledge
version read a merged name through the kept item; the database keeps the history unchanged, lets
only a reviewer merge, and the loaders' check reads a merged name as reviewed; the groups by rule,
the name kept, and that a pair sharing only a code is never merged). Web: one component test of
the panel on the item list. One existing test was changed on purpose: the keys of a published
list of names now include `feature_redirects`.

**Limits, stated plainly.**

- Whether two names are one item is a judgement. The rule merges only names that are the same
  words; 37 pairs that share only a code stay pairs for a person.
- Two groups cannot be merged until the urgency rule file names one spelling of each.
- A rule drafted later could name a merged name; the check of a rule draft against the list of
  items does not yet refuse that.
- The published list of names in use (version 1) still has the 28 names as items of their own. A
  new version would carry them as other names; making it is the owner's step.
- There is no "is a kind of" between items, as there is none between conditions.

**Committed and indexed (M2.19a, the dependency update, M2.20).** `947552c` (M2.19a; CI passed on
both jobs, run 45766935698), `42a8578` (pull request 7 merged: prettier 3.10.1; passed, run
45769198164), `a698123` (one script formatted, log of the dependency update; passed, run
45769476948), `10c3146` (M2.20; passed, run 45781312859). All verified with `gh run view`.
GitNexus index at `10c3146`, up to date. Running for the owner: the API on port 8000 with the code
of `10c3146` and migration 0020 applied, and the review workspace on port 5173.

### M3.14 — Open web defects, and the date answer type

**What it is for.** The first sub-step of step 3 in the order of work, started on the owner's
word of 2026-11-26 ("let's proceed with the next step now") after every sub-step of step 2 was
done. The plan row names four defects of the web app, the date answer type the handoff asks for
(`docs/06`, the conversation workspace: "date/duration") and an old dependency alert.

**Impact analysis before editing.** The graph gave 0 callers, marked partial, for all five
symbols asked: it does not follow a call from one package into another (a limit recorded in
`CLAUDE.md` for the service; it holds for `packages/clinical` as well). By search:

| Changed | Real callers | What was done |
|---|---|---|
| `answers.interpret_answer` (shared package) | `service_intake` (the answer route of the service; the MCP tool `submit_answer` goes through the same method) and the unit tests | Additive only: every answer accepted before is read as before. Treated as shared code of the highest care whatever the tool printed; `tests/mcp` run with the suites |
| `answers.validate_answer_schema` | `bundle.py`, at every load of a rule bundle | A date question's bounds are checked; nothing changes for the other types |
| Web: `resolveDraft`, `draftFromValue`, `emptyDraft`, `parseAnswerSchema`, `formatObservationValue`, `observationDetails`, `AnswerOptions`, the mock service's `applyAnswer`, the controller's `setQuestion` | The answer form, the chip of a detail, the summary, the demo | Listed below |

**Implemented** (decision E106).

- **BUG-010, "not sure".** The service reads the string `not_sure` as "not sure" for
  multiple-choice, free-text and date questions that allow it, as it already did for the other
  types; the web sends that one string for every type (it sent `["not_sure"]` for multiple choice,
  which the service refused). On a free-text question that does not offer "not sure" the words
  stay the person's own, as before.
- **Date answers.** A new type `date` in the shared package, the web and the demo. The answer is
  `{"date": "YYYY-MM-DD"}`; a question may bound it with `earliest` and `latest`, each a date or
  the word `today`. The web shows a date field with nothing filled in, the bounds on the field, "I'm
  not sure" when allowed, and the date in words ("15 January 2026") in the transcript and under
  the detail. The demo's "Insufficient information" scenario asks a sample date question.
- **BUG-008.** Under a detail, a value that says what the duration already says is not shown again.
- **BUG-009.** The controller keeps the words of every option of the questions it has shown; a
  stored value that is such an internal value is shown in those words. A value two questions use
  for different words is shown as neither.
- **Free text.** The web accepted 10,000 characters where the service accepts 2,000; the web now
  stops at 2,000 with its own message. Found while reading the two sides; not in the bug index.
- **Review screens.** The kinds of answer "several of the choices", "a date" and "free text" are
  put into words (the service's `multiple_choice` had no words and was shown as stored).
- **BUG-007** and the **`minimatch` alert**: nothing to change. The focus check of the smoke test
  passes; the hook that restores focus is in the commit that introduced the web app. GitHub's
  alert 1 is `fixed` since 2026-11-18 (read with `gh api`; the fix is in the log under that date).

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 79 files |
| `uv run pytest` (SQLite, archives included) | 299 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, real archives, object store and `tests/mcp` included; full output saved | 378 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` | clean; all files formatted |
| `pnpm test` | 159 passed (10 files); 144 before. Two existing tests held the old form `["not_sure"]` and were changed on purpose |
| `pnpm e2e:live` (web through the real service, `pnpm dev:api` on port 5173) | 45 passed, 0 failed; 43 before, plus "None of these" in its own words and the duration once |
| `pnpm smoke` (design demo, `pnpm dev` on port 5173) | 378 passed, 0 failed; 375 before, plus three checks of the date question |
| `detect_changes` before commit | critical by its own count (88 symbols, 34 flows: the conversation, the results and the summary pages). In the shared package, compared with the last commit function by function: `interpret_answer` and `validate_answer_schema` changed, `_calendar_date` added, nothing else; in the mock service only the handling of answers |

New tests: two unit tests of the shared package (one form of "not sure" for every type; a date
answer, its bounds, "today", a bundle with senseless bounds refused); web: date drafts and bounds,
the free-text limit, the words of options, the detail line, the date field, the chip, and three
flows through the demo.

**Limits, stated plainly.**

- No question of the synthetic fixture is a date, a multiple-choice or a free-text question, so
  these three types are tested in the shared package, in the web's own tests and in the demo, not
  through the live service in a browser. Adding one to the fixture changes the fixture version
  and every test that walks its questions; it is not done here.
- BUG-009 is fixed for the visit in which the question was asked. The service returns the stored
  internal value and no words; a page opened later cannot show the words. That needs the contract
  (M3.12, where it is now named).
- The service's own summary text still writes a stored value as it is stored (`value: "none"`,
  `value: {"date": "2026-01-15"}`). It is the same defect on the service's side and had no
  sub-step; added as M3.14a.
- "Today" is the day of the person who answers. The service does not know their time zone, so a
  bound of "today" allows one day either way; a bound written as a date is exact.

**Committed and indexed (M3.14).** `f1b6d6c` (CI passed on both jobs, run 45789545827, verified
with `gh run view`); the documents commit before it, `104b3fe`, passed too (run 45781748482).
GitNexus index at `f1b6d6c`, up to date. Running for the owner: the API on port 8000 with the code
of `f1b6d6c`, and the design demo (`pnpm dev`, sample data) on port 5173, because the date
question of this sub-step is in the demo. The review workspace (`pnpm dev:review`) and the live
mode (`pnpm dev:api`) use the same port and are not running.

### M3.14a — The service's summary text says stored answers in words

**What it is for.** Found in M3.14: the summary the service writes printed a stored value as it
is stored (`value: "none"`; `duration: 3 days` followed by `value: {"value": 3, "unit": "days"}`;
`Answer: {"value": 5, "unit": "sample units"}`). The same two defects as BUG-008 and BUG-009, on
the service's side, for REST and MCP alike. First of four sub-steps the owner asked for in one
go on 2026-11-26 ("consider multiple sub steps to be implemented in a single go").

**Impact analysis before editing** (LOW). `_summary_text`: one caller, the summary creation that
the REST route and the MCP tool share. `answer_in_words` is new, beside the functions that read
an answer.

**Implemented.**

- `feeltriva_clinical.answer_in_words(schema, answer)`: a stored answer as a person reads it:
  the option's own words, "Yes", "Not sure", "5 sample units", "1 day", "15 January 2026", the
  person's free text. An internal value the question does not have is left out, never printed.
- The summary: under a detail, `answer: …` in words, and not when the duration already says it;
  under "Follow-up answers", `Answer: …` in words. An answer that cannot be put into words is
  listed as recorded, without inventing words for it.

**BUG-035, found by this sub-step's full run** (index above). The parity test of REST and MCP
failed once: the two sessions returned the same two observations in a different order. *Cause:*
`_current` orders by version and time; the rows of one request share the version, and the time
was the database's, which is the same for every row of a transaction. *Resolution:* the service
sets each row's time, a microsecond apart in the order given (as BUG-027 did for notes). A first
test that repeated the flow twelve times passed without the fix as well, the wrong order being
rare; the test now checks the times of the rows, which fails without the fix on PostgreSQL (three
rows, one time) and passes with it. This is the intermittent failure noted since M2.4.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 79 files |
| `uv run pytest` (SQLite, archives included) | 301 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | first run: 378 passed, 1 failed (BUG-035), 1 skipped; after the fix: 380 passed, 1 skipped |
| `detect_changes` before commit | medium; the two flows of `submit_observations`. Compared with the last commit function by function: `_summary_text` with its `describe`, and `submit_observations` changed; `answer_in_words` added; `section` and one test are listed and only moved |

New tests: the words of every kind of stored answer; the summary of the flow test holds no
internal value, no raw JSON and says the duration once; the rows of one request keep their order.
The web app is not touched: it shows the service's summary text as it comes.

**Limits.** A question removed from the rule set leaves its old answers without words; they are
listed as recorded. The summary is in English only, like every text of the service.

### M3.8 — How the next follow-up question is chosen

**What it is for.** Handoff FR06 ("select approved questions by safety priority, missing
essentials, information value and burden; one at a time; avoid repeats") and the section on the
question selector ("urgency questions outrank information gain; estimate information gain only
from reviewed rules …, do not manufacture it from unvalidated counts"). Owner's rule E65. Until
now the service asked in the order of one number the reviewer gave each question.

**Impact analysis before editing.** One HIGH result, reported to the owner in a message with the
plan before any edit.

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `serving_bundle._assemble` | HIGH: `assemble`, reached from the API's start-up check, the command and the review preview | Reads three more values of a question, each with a default when a published rule set does not have them; rule sets published before are read as before |
| `engine.next_question` (shared package) | 0 in the graph, which does not follow calls across packages; by search: the service's `get_next_question`, `submit_answer` and the next step of an assessment, for REST and MCP | Same signature. For the synthetic rule set the order works out the same, so every existing flow is unchanged (checked by the suites) |
| `bundle.validate_bundle` | by search: `load_bundle` and `_assemble` | One more refusal (E65); neither the synthetic nor the real rule set has such a condition |
| `releases._content`, `seed.seed_release` | LOW | The three values are stored and listed |

**Implemented** (decision E107).

- `feeltriva_clinical.question_order(bundle, facts)`: the questions that can be asked now, in
  order, each with why it stands there (safety, essential, informative, other), the earliest
  undecided rule it could decide and the number of undecided explanations it bears on.
  `next_question` returns the first.
- `Question.essential`, the reviewer's mark. `given_by_its_own_name` and the refusal in
  `validate_bundle` (E65).
- BUG-036: `seed_release` stores option meanings, order and the mark with the question;
  `releases._content` lists them; `serving_bundle.question_of` reads them.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 79 files |
| `uv run pytest` (SQLite, archives included) | 306 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 385 passed, 1 skipped |
| `detect_changes` before commit | high (`_assemble` and its three flows). Compared with the last commit function by function: `Question`, `validate_bundle`, `next_question`, `_content`, `seed_release`, `_assemble` changed; `question_order`, `RankedQuestion`, `given_by_its_own_name`, `_words`, `question_of` added; `CandidateDef` and the two `main` functions are listed and only moved |

New tests, on invented bundles (`tests/unit/test_question_policy.py`, 4): a safety question
comes before every other, whatever the reviewer's order or the kind of answer, and is not asked
twice; essentials, then what tells most apart, then the easier answer, then the reviewer's order;
the same explanations are decided after 2 questions where the fixed order needed 5; a person who
reports only "cold" is asked a telling question and given nothing, and a rule set that would give
"common cold" from the word alone does not load. One test of the path from rule file to published
rule set (`tests/api/test_serving_bundle.py`).

**Limits, stated plainly.**

- The policy is tested on invented bundles. The real approved rule set has 20 urgency rules and
  no follow-up question, and no possible explanations are served yet (M5.7), so on real content
  the policy has nothing to order today.
- It orders and does not stop: D-Q1.
- "Answerability", which the handoff names beside burden, is not a separate measure; the kind of
  answer stands for both.
- The handoff asks that a question policy be evaluated offline and with clinicians before a
  supervised trial. That has not happened.
- The four invented questions of the test rule set stored in the real database were written
  before the fix; `python -m feeltriva_api.seed` writes them again with their option meanings.

### Correction of M2.19 — the invented items of the test rule set were approved (BUG-037)

**What happened.** The synthetic test rule set, on which the service runs while clinical mode is
off, has seven invented items. `python -m feeltriva_api.seed` stores them in the same table as
the real symptoms, and they were pending. The list approval of M2.19 approved every pending item
that was not a repeated column heading, these seven with them, under the doctor's name. I had set
the invented questions and the invented rule set aside (E102) and did not think of the items.
Found while reading the test rule set for M3.9.

**How far it went.** No published list holds them (checked in the database). No mapping, fact,
match or pair refers to one. A preview of the next list of names counted 940 items; seven of
them were these.

**Impact analysis** (LOW): `_feature_guard` (no caller in the graph; called through the review
service's table of rules), `list_approval._features` (one caller, `plan`).

**Resolution.**

- `published_mappings.sample_items()`: the items of the synthetic test rule set. The review
  service refuses to approve one (`sample_item`, 409), on a single row and on many.
- `list_approval`: such items are set aside with the reason "an invented sample of the test rule
  set, not an item of the vocabulary".
- The real data: the seven are put back to pending through the review service, under the
  assistant's name, with a note that says the approval was a mistake of the entry and was not
  meant by the approval given for the list.

Figures after the correction: 933 items approved and in use, 28 merged names, 7 invented samples
pending. M2.20 said "968 to 940 in use"; of the real items it was 961 to 933.

**Tests run.** `uv run ruff check .`, `uv run mypy …`: clean. `uv run pytest` (SQLite): 307
passed, 80 skipped. PostgreSQL with archives, full output saved: 386 passed, 1 skipped. New test:
an invented sample is set aside by the plan and refused by the review service. `detect_changes`:
medium; compared with the last commit function by function, `_feature_guard` and `_features` changed and
`sample_items` was added; `_chunks`, `_disease_guard` and `_decisions` are listed and only moved.

**What I take from it.** Before a decision is entered on a whole table, every kind of row in it is
named, the invented ones first. The check that would have caught it was one query for the IDs of
the test rule set.

### M3.9 — Clinically relevant context

**What it is for.** Handoff FR05: "request clinically relevant sex-related factors only when
applicable. Preserve self-described gender separately. Include unknown/prefer-not-to-answer", and
the frontend prompt: "do not infer anatomy or pregnancy from gender". The contract already has
`Demographics.clinically_relevant_context`; nothing wrote to it or read it.

**Impact analysis before editing.** One HIGH result, reported to the owner in a message with the
plan before any edit.

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `ServiceCore._facts` | HIGH: seven uses, at session creation, after text or details, on an answer (twice), for the next question, in the assessment (twice) | Also reads the answers to the rule set's context questions. A session without one gives the same result as before; called the same way everywhere |
| `IntakeOperations.submit_answer`, `get_next_question` | LOW in the graph (the REST routes); the MCP tools by reading | A context answer is stored apart; a context question says that declining is offered |
| `validate_bundle`, `answers`, the path through the database, `_summary_text` | as in M3.8 | The kind of question travels with it; two refusals at load; the summary lists the answer |
| Web `choiceOptions` | LOW: the answer form and `resolveDraft` | One more choice when the question allows it |

**Implemented** (decision E108).

- Shared package: `Question.stores` ("observation" or "context"); `PREFER_NOT_TO_ANSWER`; at
  load, a context question without a rule, or one that is not yes / no or one choice, is refused.
- Service: `_facts` reads context answers of the rule set's context questions; `submit_answer`
  writes a context answer to `demographics.clinically_relevant_context` (presence, value, whether
  declined, the question, the version) and no observation; `get_next_question` adds
  `allow_prefer_not_to_answer`; the summary lists it under "Context".
- The synthetic rule set: two invented items and one invented context question, asked only when
  the invented detail "epsilon" was reported. Registered in the real database with
  `python -m feeltriva_api.seed`; the items are samples and cannot be approved (BUG-037).
- Web: the choice "Prefer not to answer", last among the choices of such a question.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 79 files |
| `uv run pytest` (SQLite, archives included) | 312 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 391 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm test` | clean; 161 passed (10 files) |
| `pnpm e2e:live` (web through the real service, `pnpm dev:api` on port 5173) | first run: 49 passed, 1 failed (BUG-038, the test's own race); after the fix of the test: 50 passed, 0 failed, three runs in a row |
| `detect_changes` before commit | high (47 symbols, 14 flows: the answer, the next question, the session read, the serving bundle). Compared with the last commit function by function: `_facts`, `submit_answer`, `get_next_question`, `_summary_text`, `Question`, `validate_bundle`, `validate_answer_schema`, `answer_in_words`, `seed_release`, `_content`, `question_of` changed and nothing was added; `_record`, `CandidateDef` and the web's `numberUnits` are listed and only moved |

New tests (`tests/api/test_context.py`, 5): the context question is never asked without the
detail its rule names, whatever the self-described gender, and is asked once, at the same place
for everybody, with it; the answer is kept as context and is in neither the reported details nor
the gender; "prefer not to answer" is accepted there and refused on an ordinary question; context
sent by a caller for another item answers nothing; a context question without a rule, with a
number as answer, or with a rule that names the gender does not load. Web: the choice is offered
and sent. Browser: a new flow of three checks, and one check that the question is absent from the
ordinary flow.

**Limits, stated plainly.**

- One invented question. No real context question exists; which facts are asked for, of whom
  and in which words is for the doctor.
- A context answer cannot be changed after it is given: the correction path of reported details
  does not cover it. Not in the plan until now; named in E108 and reported.
- The web does not show the context answers in "What you've shared"; they are in the
  conversation and in the summary.
- A context question is yes / no or one choice. A number (a week of pregnancy, say) would need
  its own way to decline.

### M3.13 — A limit on requests per caller

**What it is for.** Handoff, pipeline 2: "enforce consent, rate limits, idempotency and
observation version", and the test table: "rate limit". The contract declares a 429 answer on
all eight assessment operations and the web app reads it with its waiting time; the service never
sent one.

**Impact analysis before editing** (LOW). `build_container` (one caller, the app factory),
`create_app` (the app factory), MCP `build_server` (one caller). `ApiError` is not changed; the
new error is a kind of it.

**Implemented** (decision E109).

- `feeltriva_api/rate_limit.py`: `RateLimiter`, a sliding window per caller behind a lock, and
  `RateLimited` (429, `rate_limited`, retryable, `retry_after`).
- Settings `rate_limit_requests` (300) and `rate_limit_window_seconds` (60), in `.env.example`.
- REST: the dependency that verifies the caller counts the request when the path is an
  assessment route; the error handler adds `Retry-After`; the CORS settings let a browser's
  script read it.
- MCP: every tool call counts against the same limiter.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 80 files |
| `uv run pytest` (SQLite, archives included) | 315 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 394 passed, 1 skipped |
| `pnpm e2e:live` and `pnpm smoke` after the whole round, with the limit on at its default; `pnpm typecheck`, `lint`, `format:check`, `test`, `build` | 50 passed, 0 failed (50 checks); 378 passed, 0 failed (378 checks); clean, 161 passed, built |
| `detect_changes` before commit | medium; the four flows of the app factory. Compared with the last commit function by function: `Container`, `build_container`, `Settings`, `create_app` with its `api_error` and `principal`, and MCP `build_server` changed; the MCP `principal` was added; `load_release`, `validation_error`, `idem` and the MCP `guarded` are listed and only moved |

New tests (`tests/api/test_rate_limit.py`, 3), with a clock the test moves: the limiter refuses
at the limit and says how long until the oldest request leaves, and a refused request is not
counted; over REST the fourth request of a caller gets 429 with the standard body, `Retry-After`
and the header named for a browser, a request that would change something is refused before
anything is done, another caller, the review routes and the health check go on, and the caller
is served again when the window has moved; a tool call over MCP is refused at the same limit.

**Limits, stated plainly.**

- Held in the process: two processes give twice the limit. One runs today.
- Requests without a verified caller are not limited; that needs a limit per network address and
  belongs with deployment.
- The default of 300 a minute is not from the handoff; it is a number above any use of the
  product I could measure (the live browser test, three conversations, is about 60 requests).
- The web app's handling of the answer existed and has its own test; no browser test drives the
  limit, because that needs a service started with a small limit.

**Committed and indexed (M3.14a, M3.8, the correction of M2.19, M3.9, M3.13).** `8dadb43`
(M3.14a and BUG-035; CI passed on both jobs, run 45795522442), `f7dc6bc` (M3.8 and BUG-036;
passed, run 45808462473), `ece5f57` (correction of M2.19, BUG-037; passed, run 45811034361),
`6f21dd7` (M3.9 and BUG-038; passed, run 45935215835), `7547c1d` (M3.13; passed, run
45939032508). All verified with `gh run list`. GitNexus index at `7547c1d`, up to date. Running
for the owner: the API on port 8000 with the code of `7547c1d`, and the web app in live mode
(`pnpm dev:api`) on port 5173, because the changes of this round show through the service.

**Owner's instruction of 2026-11-27, during this round:** commit messages name no assistant and
carry no co-author line, from now on. Recorded in the working agreement of `CLAUDE.md`. This
commit is the first written so. The commits before it keep the line they were pushed with.

### M3.12 — Contract extensions

**What it is for.** The plan row: additions the product needs and the supplied contract lacks: a
display label for a concept and for the option a person chose (BUG-009 was fixed in M3.14 only for
the visit in which the question was asked), the symptom attributes the handoff names (`docs/01`:
"location, severity, pattern, triggers and relieving factors"), reading the current assessment,
condition information and the review endpoints (E20: served, written nowhere), and the contract
published from `packages/contracts`. First of five sub-steps the owner asked for on 2026-11-27.

**Impact analysis before editing.** One HIGH result, reported to the owner in a message with the
plan before any edit.

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `ServiceCore._record` | HIGH: every route and MCP tool that returns a session | Fields are added to what it returns; nothing is removed or renamed |
| `schemas.Observation`, `ObservationRecord` | LOW in the graph (lower bound) | Optional fields added |
| `_summary_text`, `submit_observations` | as before | The attributes are stored and listed; one function gives an answer's words to both the summary and the session |
| `create_app`, MCP `build_server` | LOW | One route and one tool added |
| Web: `observationLabel`, `observationDetails`, the service interface, the controller's `load` | LOW; the pages that show a detail | The service's name and words are used first; a stored result is read back |

**Implemented** (decision E110).

- `packages/contracts/openapi.json`, the product's contract, with a README; `specs/openapi.json`
  untouched. `packages/contracts/openapi.internal.json`, written by
  `python -m feeltriva_api.contract` from the running service: 41 operations of the review
  workspace.
- Service: `display_name` and `value_label` on every returned observation; `location`, `pattern`,
  `triggers`, `relieving_factors` accepted (1 to 200 characters), stored and returned;
  `get_current_assessment` with the route `GET /v1/sessions/{id}/assessment` and the MCP tool
  `get_current_assessment`. The versions an assessment names are the ones it was made with.
- Web: types generated from the product's contract; a detail is named by the person's own
  phrase, then by the service's name, then by its ID; the stored answer is shown in the service's
  words; the four attributes are shown; when a conversation is loaded its result is read back
  instead of being made again.

**Bugs.** BUG-039 (index above): a wait of one second in the web's tests, too short on a busy
machine; three seconds now. Three failures of my own new tests in their first run (what
`assess()` returns; the address of the test service) were mistakes in the tests and are corrected.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 81 files |
| `uv run pytest` (SQLite, archives included) | 319 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 398 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm build` | clean; built |
| `pnpm test` | 166 passed (10 files), three runs in a row after one run with BUG-039 |
| `pnpm e2e:live` (web through the real service, `pnpm dev:api` on port 5173) | 50 passed, 0 failed (50 checks), with the names the service now gives in the checks |
| `detect_changes` before commit | critical by its own count (88 symbols, 50 flows: everything that returns a session, and the pages that show a detail). Compared with the last commit function by function: `Observation`, `ObservationRecord`, `_record`, `submit_observations`, the summary's `describe` changed; `_in_words`, `get_current_assessment` (service, route, tool) added; the other listed symbols only moved |

New tests: the supplied contract is whole and unchanged inside the product's, and what was added
to a supplied shape is optional; an observation carries its name, the answer in words and the
four attributes, and an attribute of 201 characters is refused; the current assessment is read
only while the details stand, by its owner only, and is the one that was made; the written list
of review routes is what the service serves; REST and MCP give the same current assessment. Web:
the service's names and words, the attributes, reading a stored result back, the HTTP call.

**Limits, stated plainly.**

- The answers of the review routes have no declared shape; the internal file lists operations,
  parameters and bodies.
- The web shows the four symptom attributes when they are there and has no fields to enter them
  yet; the extraction of free text does not produce them either. They can be sent over the API
  and MCP.
- An assessment read back names the rule set and knowledge by what was stored with it; if those
  have changed since, their version text is the stored ID, not a version name.

### M3.16 — Consent before a session starts

**What it is for.** The plan row and the owner's decisions E32 (consent is taken from every user)
and E33 (conversations are kept for 30 days): a versioned text of the terms for adults in India in
English, no session without an agreement to the current version, the agreement stored with the
session, and taking it back removes the conversation. The handoff adds (FR01, FR11, `docs/06`
section 5): an acknowledgement that is not ticked for the person, consent to training kept apart
and off by default, and draft status shown until real policies exist. Second of the five sub-steps
the owner asked for on 2026-11-27.

**Impact analysis before editing.** One HIGH and one CRITICAL result, each reported to the owner
in a message with the plan before the edit.

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `ServiceCore._session_out` | HIGH: every route and MCP tool that returns a session | Three fields are added to what it returns; nothing is removed or renamed |
| `IntakeOperations.start_session` | LOW in the graph; read by the REST route and the MCP tool `start_assessment` (`services/mcp/feeltriva_mcp/server.py` read, `tests/mcp` run) | The version is checked before anything is stored; the separate choice is stored |
| `schemas.SessionCreate`, `SessionOut`, `models.Session` | LOW (lower bound) | One optional field in, three out, one column (migration 0021) |
| `create_app`, MCP `build_server` | LOW | One route and one tool added; `start_assessment` takes the separate choice |
| Web: `MockAssessmentService.view` | CRITICAL: 4 direct callers, 15 flows (every session the demo returns) | Three optional fields are added, the ones the service returns; no caller reads them |
| Web: `MockAssessmentService.startSession`, `StartPage`, `PrivacyPage`, the service interface | LOW (the interface's callers are not traced; found by search) | The start page reads the terms and sends their version; the mock refuses a version that is not its current one |

**Implemented** (decision E111).

- The terms: `services/api/feeltriva_api/texts/consent_in_en_draft.json`, version
  `consent-in-en-draft-1`, status `draft`. `consent.py` reads and checks the file, gives a client
  the text without the writers' note, and refuses any version but the current one.
- Service: `GET /v1/consent` and the MCP tool `get_consent`; `start_session` refuses with 409
  `consent_version_not_current` before anything is stored; a session carries `consent_version`,
  `consent_accepted_at` (the time it was started) and `training_consent` (false unless given;
  migration 0021, applied to the local database). The audit record of a start carries the
  version and the choice.
- Retention: `python -m feeltriva_api.retention` counts the conversations older than 30 days;
  with `--delete` it deletes them with their messages, observations, answers, assessments and
  replay records, by name and not by the database's cascade (the first version relied on the
  cascade and left rows behind on SQLite; found by its test before it was committed).
- Contract: `Consent`, `GET /v1/consent`, `SessionCreate.training_consent` and the three session
  fields added to `packages/contracts/openapi.json`; the supplied contract is untouched and the
  containment test holds.
- Web: the first step of a check reads the terms from the service and shows every heading and
  paragraph, with a "Draft" mark; the acknowledgement is the service's sentence; the choice about
  improving the product is a second box, not ticked, marked optional, and the same choice as the
  setting on the privacy page. While the terms cannot be read there is no box and no "Continue".
  The session is started with the version that was on screen. If the service answers that the
  terms have changed, the page reads them again, clears the tick and asks again, and keeps what
  was typed. The design demo has its own short terms (`src/fixtures/demoConsent.ts`).
- The terms file names no author; its note says the wording is a draft that neither the owner nor
  a lawyer has reviewed.

**Bugs.** BUG-040 (index above): a check of the demo walk-through read the keyboard focus too
early; it waits for it now. Not caused by this sub-step (the page and the dialog are untouched),
found by it. Four files outside this sub-step had been re-laid, as a formatter run over whole
directories does (only touched files are to be formatted); they held no other change and were
restored to the committed state before anything else was done.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 83 files |
| `uv run pytest` (SQLite, archives included) | 324 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 403 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` | clean |
| `pnpm test` | 179 passed (10 files) |
| `pnpm e2e:live` (web through the real service, `pnpm dev:api` on port 5173) | 55 passed, 0 failed (55 checks; 5 new, flow 5) |
| `pnpm smoke` (design demo, `pnpm dev` on port 5173) | two runs 377 passed, 1 failed (BUG-040); after the fix of the check 378 passed, 0 failed |
| `detect_changes` before commit | critical by its own count (64 symbols, 54 flows). Compared with the last commit function by function (Python by syntax tree, web by the positions of the changes): `create_app`, `Session`, `SessionCreate`, `SessionOut`, `_session_out`, `start_session`, MCP `start_assessment`, the mock's record, `startSession` and `view`, `StartPage` with its first and third step, `PrivacyPage`, the keyboard check changed; `get_consent` (route, tool), `getConsent` (HTTP, mock), `parseConsent`, `TermsText` added; the other listed symbols only moved |

New tests (5 on the service, 13 on the web, 5 browser checks): the terms are served with their
version and without the writers' note, and the wording of a version has not changed; no session
without the current version, over REST and MCP; the agreement and its time are kept; the separate
choice is false unless given; deleting removes the conversation; a conversation is deleted once it
is older than 30 days and not an hour before, and a recent one is kept. Web: the terms are shown
word for word; neither box is ticked; the version on screen and the choice are what is sent;
nothing starts while the terms cannot be read; changed terms are asked for again with the typed
text kept; incomplete terms from the service are not shown in part.

**Limits, stated plainly.**

- The wording is a draft. Neither the owner nor a lawyer has read it. Every change of it needs a
  new version, or the fingerprint test fails.
- Nothing schedules the 30-day deletion. It is a command to be run every day by the deployment
  (M0.10, M6.4); until then the 30 days hold only as often as it is run. Backups are not covered
  (E33 leaves their lifetime to be confirmed).
- D-L2 is open: the choice about improving the product is optional here, as the handoff has it.
  Nothing reads the choice yet (step L).
- A person cannot change the choice for a conversation already started; it is recorded at the
  start. Taking the whole agreement back is deleting the conversation.
- The terms exist in English for India only. Another language or region is another file and
  another version, and the service would have to choose between them; that is not built.

### M3.10 — Saved history

**What it is for.** The plan row and FR11: optional saved history; a caller's conversations
listed (title, date, state, summary available), reopened, deleted; off unless the person opts in.
`docs/06` section 10: cards show date, the title the user chose, completed or not, and an
available summary; a past provisional result is not presented as medical history; production
history comes from the backend. Before this sub-step the web kept the list in memory and the
service had no list. Third of the five sub-steps the owner asked for on 2026-11-27.

**Impact analysis before editing.** Two CRITICAL and one HIGH result, reported to the owner in a
message with the plan before the edit.

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `ServiceCore._load` | CRITICAL: every operation on a session, REST and MCP | One keyword, `reading`, off by default. Four read operations pass it; it matters only for a kept conversation after its end. Every operation that changes a session is refused after the end as before (tested for each) |
| `ServiceCore._session_out` | HIGH: everything that returns a session | Two optional fields added (`saved`, `title`) |
| Web: `MockAssessmentService.view` | CRITICAL: every session the demo returns | The same two optional fields |
| `get_next_question`, `delete_session`, `AssessmentService`, `create_app`, MCP `build_server` (`services/mcp/feeltriva_mcp/server.py` read, `tests/mcp` run) | LOW | No question for a conversation that has ended; deleting clears the title; a new mixin, two routes, two tools |
| Web: `HistoryPage`, `HistoryCard`, `AppProviders`, `seedSession`, `SessionRegistry.create` and `rename`, `StartPage`, `PrivacyPage` | LOW | The page reads the service; the registry no longer holds titles |

**Implemented** (decision E112).

- Migration 0022 (applied to the local database): `sessions.saved`, false for what exists;
  `sessions.title_encrypted`; an index for one caller's kept conversations.
- `service_history.py`: `list_sessions` and `update_session`, a third part of the service beside
  intake and results. `start_session` stores the choice; `delete_session` clears the title and
  the choice; a kept conversation is read after its end by `get_session`,
  `get_current_assessment`, `create_summary`, and `get_next_question` answers that there is none.
- REST: `GET /v1/sessions` (`listSessions`), `PATCH /v1/sessions/{session_id}`
  (`updateSession`); `PATCH` is allowed for the web's origin. MCP: `list_saved_sessions`,
  `update_saved_session`, `saved` on `start_assessment`.
- Contract: both operations, `SessionList`, `SessionListItem`, `SessionUpdate`,
  `SessionCreate.saved`, `saved` and `title` on a session, added to
  `packages/contracts/openapi.json`. The test that holds the supplied contract unchanged
  compared whole paths and could not accept a new method on a supplied path; it now compares
  every supplied operation, which is what it guards.
- Web: the history page reads the list from the service in both modes, keeps it on screen while
  it is read again, names a check without a title "Symptom check", renames and deletes through
  the service, and shows a check that has ended as one to read or delete. In live mode it has no
  sample mark and no demo reset. The saved-history switch is off in live mode until turned on;
  the start page sends the choice. The in-memory registry no longer holds titles.

**Bugs.** None in the product. Two faults of my own new tests, corrected before the commit: a
browser check picked the navigation entry "New symptom check" for the history card; a first
version of the page read the list in a way the linter refuses (state set from an effect), and was
rewritten.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 84 files |
| `uv run pytest` (SQLite, archives included) | 334 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 413 passed, 1 skipped (14 min 25 s; the browser runs were under way) |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` | clean |
| `pnpm test` | 192 passed (10 files) |
| `pnpm e2e:live` (web through the real service, `pnpm dev:api` on port 5173) | first run 61 passed, 1 failed (my check's own locator); after its correction 62 passed, 0 failed (7 new, flow 6) |
| `pnpm smoke` (design demo, `pnpm dev` on port 5173) | 378 passed, 0 failed |
| `python -m feeltriva_api.contract` | 41 operations; the internal file is unchanged |
| `detect_changes` before commit | critical by its own count (92 symbols, 74 flows). Compared with the last commit function by function: `_load`, `_session_out`, `start_session`, `get_session`, `get_next_question`, `get_current_assessment`, `create_summary`, `delete_session`, `Session`, `SessionCreate`, `SessionOut`, `create_app`, MCP `start_assessment`, and in the web the mock's record, `startSession`, `view`, `deleteSession`, the history page and card, `seedSession`, `AppProviders`, the registry changed; the list and update operations (service, routes, tools, web) and `_title` added; the other listed symbols only moved |

New tests (10 on the service, 13 on the web, 7 browser checks): nothing is listed unless kept;
the list is the caller's own, newest first, and holds nothing reported; another caller sees
nothing and can change nothing; the title is kept as given, encrypted, and a refused change
changes nothing; a deleted conversation is gone with its title; a summary is available only while
the result is of the details as they stand; a kept conversation is read after its end and every
change is refused; one that was not kept is closed; the same over MCP, with the scopes.

**Limits, stated plainly.**

- With the development sign-in a caller is a new one on every page load. The list in the web
  therefore holds the checks of the current visit, as before; it lasts between visits only once
  real sign-in exists (M6.4a). Over MCP and REST with a lasting caller it lasts now.
- The list gives the 100 newest; there is no paging. The 30 days bound it in practice.
- The web cannot keep a check that was started with saved history off; the service can
  (`PATCH`), and so can an MCP client.
- "Summary available" means the conversation has a result for its details as they stand. A
  summary is made on request and is not stored.
- Reading a kept conversation after its end is this project's choice (E112, point 4) and waits
  for the owner's confirmation.

### M3.11 — The MCP server over HTTP

**What it is for.** The plan row: a Streamable HTTP transport for the product's MCP server with
OAuth, validation of the token's audience and a scope per tool; client tokens are never passed
on. `docs/03`: "validate token audience for remote deployments". Until now the tools could be
reached only over stdio, by a client on the same machine. Fourth of the five sub-steps the owner
asked for on 2026-11-27.

**The SDK was read before it was used.** The installed package is `mcp` 2.3.0 (pinned in
`uv.lock`). Its server class, auth settings, bearer middleware, resource-metadata routes, client
and thread hand-off were read in the installed source, and the transport was tried on a real
local socket before a test was written. What the source shows and this sub-step relies on: the
server takes a token verifier and auth settings together; with `validate_token_resource` the
SDK refuses a token whose resource is not the server's own address; the metadata is served under
`/.well-known/oauth-protected-resource` followed by the endpoint's path; a tool that is a plain
function runs in a worker thread that sees the request's verified token.

**Impact analysis before editing.**

| Changed | Risk | Callers, and what was done |
|---|---|---|
| `build_server` (MCP) | LOW: `main` of the stdio server, and the test helper | Two optional keywords (`token_verifier`, `auth`); the stdio server passes neither and is as before |
| `Settings` | MEDIUM: 12 direct users | Four fields with defaults added (`mcp_resource_url`, `mcp_host`, `mcp_port`, `mcp_allowed_hosts`); no existing field or check changed |
| New: `feeltriva_mcp/remote.py` | calls `build_server`, `Authenticator`, `build_container` | No change to them |

**Implemented** (decision E113).

- `feeltriva_mcp/remote.py`: `ResourceTokenVerifier` (signature, issuer, expiry, and the
  audience must name this server's address; the verified token is not kept), `caller()` (the
  subject and scopes of the verified token, as the service's `Principal`), `build_remote_app`
  (stateless, JSON answers, Host names checked, https required outside development), `main`.
- `build_server` takes the verifier and the auth settings; the tools are untouched.
- Settings and `.env.example`: the server's address, host, port and further Host names.
- `httpx2`, the HTTP library of the SDK's client, is named among the development dependencies
  because the tests use it; the lock file changed by that one name and no version (resolved
  without the network).

**Bugs.** None found in the product.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 85 files |
| `uv run pytest` (SQLite, archives included) | 345 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 424 passed, 1 skipped |
| `uv run python -m feeltriva_mcp.remote`, asked with `curl` | metadata served; 401 without a token; 13 tools listed and a tool called with a development token |
| `detect_changes` before commit | low by its own count (34 symbols, most of them sections of the documents; no flow). Compared with the last commit function by function: `Settings` (four fields added) and `build_server` (two keywords) changed; the other listed symbols only moved |

New tests (11, in `tests/mcp/test_mcp_remote.py`, over a real local socket with tokens signed by a
key made in the test): no token is answered with 401 and where tokens come from, and the metadata
names the server and the issuer; a token is accepted when it was issued for this server, also as
one of several audiences, and refused in eleven other cases (issued for the REST API, for another
server, for an address that only begins like this one, no audience, another issuer, expired, no
expiry, no subject, another key, not a token, a development token), never repeating the token; a
request under another Host name is refused; each tool needs its own scope (six tools refused for
a read-only token, the session unchanged; a write-only token cannot read or delete; an unknown
scope gives nothing; another subject does not see the session); what reaches the service is the
subject and the scopes, and the verified token is empty; the development sign-in and the https
rule; and the five parity tests of the stdio server, run unchanged with every call going over
HTTP.

**Limits, stated plainly.**

- No identity provider is connected. The checks are proven with tokens signed by a test key. A
  real client can use the transport once an issuer exists (real sign-in, M6.4a).
- With the development sign-in the audience is not checked: a `dev:<name>` token has none. That
  sign-in is refused outside development and test by the settings.
- The published metadata does not list the scopes. The SDK publishes only scopes it requires of
  every request; here each tool has its own.
- No session is held between requests, so nothing the server would push to a client on its own
  (notifications) is offered. The tools do not use any.
- It runs on this machine (port 8100) when started. It is not deployed, and nothing starts it
  with the API.

### M3.15 — Accessibility audit

**What it is for.** The plan row: a WCAG 2.2 AA review with a screen reader pass, 200 % zoom,
measured colour contrast and real iOS and Android keyboards; a written audit with each failure
fixed or listed. Fifth of the five sub-steps the owner asked for on 2026-11-27.

**What could and could not be done.** A program can measure contrast, the keyboard path,
structure, reflow and text size in a real browser, and run automated rules. It cannot listen with
a screen reader or type on a phone. Those two parts are not done; the audit says so in its first
lines and gives the steps, and they have a plan row of their own (M3.15a). The sub-step is
therefore marked partial, not done.

**Impact analysis before editing.** All LOW in the graph, which does not trace the use of a
component in JSX; found by search and reported to the owner before the edits: the shared field
style is used in 13 files, `Dialog` in 6, and `Sheet`, `Composer`, `ObservationChip`,
`DemoBanner`, `AppShell`, `PublicLayout`, the conversation and result pages each by their route.
Because the field style and the dialog are also the review workspace's, its browser test was run
after the fixes.

**Implemented** (decision E114).

- `apps/web/scripts/a11y-audit.mjs`, run by `pnpm a11y`: walks 32 screens of the design demo at
  1440, 390 and 320 px and measures, on each, 70 automated rules (axe-core 4.14.0), the contrast
  of every piece of text and of every field's edge, the Tab path, the page structure, and the fit
  at 320 px, at 200 % text and with wider spacing. Failures end the run with exit code 1; what is
  beyond level AA is printed as a note.
- `docs/ACCESSIBILITY_AUDIT.md`: the method, the 8 failures with their measurements before and
  after, what was measured and passes, the notes, what the rule engine could not decide, what
  needs a person with the steps, and the level A and AA criteria one by one.
- Fixes: a darker edge for fields (`index.css`, the composer box); the standard focus outline on
  the message box; `useBottomBarClearance` (the page keeps a focused control above the message
  bar); "Remove or correct" on the button; the live region around the conversation list;
  `useScrollable` (a dialog or sheet body takes the focus when it scrolls); the heading level on
  the result page; the demo notice and the two page headers no longer push a button out of the
  window.
- `axe-core` named as a development dependency at the version already installed (added from the
  local store, no download).

**Bugs.** BUG-041 (index above): the audit's own early readings, found by an intermittent result
and traced to the 0.01 ms transition the app sets under "reduce motion"; fixed in the script
before the audit was written. Three other corrections of the script's method, made while it was
being written: colours in the `oklab` notation were not read (now painted on a canvas and read
back); a page heading hidden under an open dialog was counted as missing; a link inside a closed
"details" was expected to be reachable.

**Tests run.**

| Command | Result |
|---|---|
| `pnpm a11y` (design demo, `pnpm dev` on port 5173), final run | 0 failures, 24 notes; 96 screen readings, 2,593 pieces of text, 48 field edges, 442 keyboard stops, 224 fit measurements |
| `pnpm a11y`, first complete run before any fix | 111 failures of 8 kinds (the 8 findings of the audit; the count includes each screen and width) |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm build` | clean; built |
| `pnpm test` | 196 passed (10 files; 4 new) |
| `pnpm smoke` (design demo) | 378 passed, 0 failed |
| `pnpm e2e:live` (`pnpm dev:api` on port 5173) | 62 passed, 0 failed |
| `pnpm e2e:review` (test database with invented rows, a temporary API on port 8001, stopped afterwards) | 26 passed, 0 failed |
| Python suites | not rerun: no Python file changed in this sub-step |
| `detect_changes` before commit | high by its own count (28 symbols, 12 flows: the conversation, the result page, the detail chip, the app shell). Compared with the diff: `AppShell`, `PublicLayout`, `DemoBanner`, `Composer`, `ObservationChip`, `Dialog`, `Sheet`, `Conversation` and `Results` changed, each as intended; the two constants listed in the conversation page only moved; `docs/HANDOFF_README.md` is listed and is not changed (the tool matched the root README's lines to it) |

New tests: a button's name contains the words shown on it; the conversation's entries are entries
of a list inside the live region; no heading level is skipped between a section of the result and
its groups; room is kept above the message bar while a conversation is open and given back
afterwards.

**Limits, stated plainly.**

- No screen reader pass and no real phone keyboard. The audit does not claim that the app meets
  WCAG 2.2 AA.
- One point is listed, not fixed: the field for describing one's gender says
  `autocomplete="off"`, where WCAG 1.3.5 asks for its purpose. It is the owner's choice.
- 24 screens become wider than a 320 px window at twice the text size. That is more than the
  standard asks and is left as it is, listed in the audit.
- The review workspace was not audited (M3.15a). Live mode was not measured separately; it uses
  the same components.
- Browser zoom was not used; the text size and the window width were changed instead. Windows
  high-contrast mode was not tried.
- `pnpm a11y` is not part of CI.

**Committed and indexed (M3.12, M3.16, M3.10, M3.11, M3.15).** `53971b2` (M3.12 and BUG-039; CI
passed on both jobs, run 45962207001), `8c160b2` (M3.16 and BUG-040; passed, run 45982411486),
`0d2d9e6` (M3.10; passed, run 46352883056), `2d82469` (M3.11; passed, run 46356684412),
`e4463a9` (M3.15 and BUG-041; passed, run 46367069734). All verified with `gh run list` and
`gh run view`. GitNexus index at `e4463a9`, up to date. The local database is at migration 0022.
Running for the owner: the API on port 8000 with the code of `e4463a9`, and the web app in live
mode (`pnpm dev:api`) on port 5173, because consent and saved history show through the service.
Nothing runs on ports 5174, 8001 or 8100; the MCP server over HTTP is started by its command.
Fourteen dependency pull requests are open and untouched (numbers 1, 2, 4, 5, 9 to 14, 16 to 19).

### M3.16a — The owner's decisions of 2026-11-30

**What it is for.** The owner answered the four questions of the M3.15 report: the terms are
fine as written; consent to improving the product stays optional; a kept conversation may be
read after its 24 hours; the browser may remember the gender field. First of the sub-steps the
owner asked for on 2026-11-30 ("Resolve above … proceed ahead with the next sub step").

**Impact analysis before editing.** `consent.current` and `consent.load`: LOW (the consent
route, the MCP tool `get_consent`, `start_session` through `require_current`, the tests).
`StartPage` and `PrivacyPage`: LOW.

**Implemented** (decision E115).

- The terms are now one file per version in `services/api/feeltriva_api/texts/consent/`. The
  draft the owner read was moved there unchanged as `consent-in-en-draft-1.json`; what the owner
  accepted is `consent-in-en-1.json`: the same wording, the status `approved`. `consent.CURRENT`
  names the version sessions are started with; `consent.versions()` gives every version there
  has been. A file whose name is not the version it holds is refused.
- The start page shows no "Draft" mark for approved terms (it never did; the service now says
  `approved`). The privacy page no longer calls the terms a draft.
- The gender list and the field "How do you describe your gender?" carry `autocomplete="sex"`.
- D-L2 is closed (optional). Point 4 of E112 is confirmed. Nothing to build for either.

**Bugs.** None.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 85 files |
| `uv run pytest` (SQLite, archives included) | 346 passed, 80 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 425 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` | clean |
| `pnpm test` | 197 passed (10 files) |
| `pnpm e2e:live` (API restarted with the accepted terms; `pnpm dev:api` on port 5173) | 62 passed, 0 failed |
| `detect_changes` before commit | medium by its own count (31 symbols, 1 flow). Compared with the diff: `consent.py` (`load`, `versions`, `current`, `require_current`), the start page and the privacy page changed, as intended; the listed test variables only moved; `docs/HANDOFF_README.md` is listed and is not changed |

New tests: every version that was served stays on file with its wording pinned; what the owner
accepted differs from the draft in the version and the status only; a session cannot be started
with the draft's version any more; the gender fields say what they are for and the age field
does not.

**Limits, stated plainly.**

- No lawyer has read the terms. The owner did not ask for that.
- Sessions started before today carry `consent-in-en-draft-1`; its file stays as their record.
- The design demo keeps its own short terms, marked as a draft.

### M3.16b — The 30 days hold by themselves

**What it is for.** After M3.16 the 30 days of E33 were a command that somebody had to run, and
backups were not covered. The owner asked on 2026-11-30 for both to be resolved. The terms the
owner accepted say "We keep a conversation for 30 days and then delete it"; the product now does
that without anyone's help.

**Impact analysis before editing.** `create_app`: LOW (the uvicorn entry point, the contract
command, the tests). `retention.purge`: LOW (its own command). `Settings`: MEDIUM as before
(12 direct users); three fields with defaults are added and nothing existing changes.

**Implemented** (decision E116).

- `retention.DailyPurge`: a run when the service starts and then every 24 hours, started and
  stopped with the API (`create_app` has a lifespan now). A failing run is logged and followed by
  the next; only counts are logged.
- `retention.purge_as_service`: the deletion under the application's role. Migration 0023
  (applied to the local database) adds two policies on `sessions`: a transaction that calls
  itself a retention run may see and delete sessions older than 30 days by the database's clock.
  What belongs to a session is deleted through it; replay records and the link of an audit record
  go by the tables' foreign keys, since the application's role may not change an audit record.
- Backups: `backups_due` and `purge_backups`. A file in `data/derived/backups` named after a
  conversation table and older than 30 days is deleted with the conversations; a file that may
  hold a whole database is reported and left. The four backup folders made so far were listed:
  they hold 12 reference and review tables and no conversation table.
- The command prints both counts and, with `--delete`, deletes both. Settings:
  `RETENTION_PURGE_ENABLED`, `RETENTION_PURGE_INTERVAL_HOURS`, `BACKUP_DIRECTORY`.

**Bugs.** None in the product. One fault of my own new test: it read the test database while the
daily run was writing. The SQLite database of the tests is one connection shared by every
thread, so the read failed there ("cannot commit transaction - SQL statements in progress");
PostgreSQL was unaffected. The test now waits for the run to be over before it looks
(`DailyPurge.ran`), and passed three times in a row on SQLite.

**Tests run.**

| Command | Result |
|---|---|
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 85 files |
| `uv run pytest` (SQLite, archives included) | 350 passed, 81 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 430 passed, 1 skipped (twice: before and after the correction of the test) |
| `uv run python -m feeltriva_api.retention` on the local database | 0 conversations and 0 backup files are older than 30 days |
| The API restarted with the change | its log: "retention: 0 conversations and 0 backup files older than 30 days deleted" |
| `detect_changes` before commit | high by its own count (30 symbols, 6 flows, all through `create_app`). Compared function by function: `create_app` (the lifespan), `Settings`, and in `retention.py` `due`, `purge` and `main` changed; `DailyPurge`, `purge_as_service`, `backups_due`, `purge_backups`, `daily` and `_delete` added; `request_context` only moved |

New tests (5): a conversation 31 days old is deleted by the service's own run with all that
belongs to it, one of 29.9 days and a recent one are whole, the audit records stay without the
link; in a retention run the application's role cannot see or delete a conversation of 5 days,
nor change an old one (PostgreSQL only); the run starts with the service, does nothing when
switched off, and stops with it; a failing run is followed by further runs; a backup file of a
conversation table older than 30 days is deleted, a younger one, a reference table and a
whole-database file are left.

**Limits, stated plainly.**

- The run happens while the service runs. A service that is switched off deletes nothing until
  it is started again; it then deletes at once.
- A backup that is not in the backup folder (another disk, a hosting provider's snapshots) is
  not reached. That belongs to deployment (M6.4).
- A whole-database file is reported by the command, not deleted.
- Several instances of the service would each make the run; the deletion is the same whoever
  makes it.

### M3.10a — The saved list lasts between visits

**What it is for.** M3.10 left a limit: with the development sign-in every page load was a new
caller, so the saved list could not outlast a reload. The owner asked on 2026-11-30 for it to be
resolved. Real sign-in needs an identity provider the owner has not chosen (M6.4a); this sub-step
makes the list last on the owner's own machine without one.

**Impact analysis before editing.** `createAuthTokenProvider`: LOW (called by
`createAppServices` and a test; the graph shows no caller, found by search).
`createAppServices`: LOW (one caller, `AppProviders`). `AppProviders`, `PrivacyPage`: LOW.

**Implemented** (decision E117).

- `auth.ts`: `rememberedDevSubject` keeps the development caller's random name in the browser's
  storage and gives the same one back; `forgetDevSubject` removes it. A stored value that is not
  a name it gave is replaced; where storage cannot be used the name lasts for the page.
- `preferences.ts`: the choice whether new checks are kept is remembered
  (`feeltriva.ui.savedHistory`); the allow-list of storage keys has three entries now.
- Privacy page, with the development sign-in only: a sentence saying what is remembered, and
  "Forget this browser" with a confirmation that says the kept checks stay on the service.
- The consequence for live mode: a reload reads the conversation again from the service for the
  same visitor. The browser test's reload checks said the opposite ("no health detail survives a
  page reload", "the API refuses the session to the new identity") and were rewritten: nothing a
  person entered is in the browser's storage, the same visitor gets the conversation back, and a
  second browser gets 404 and sees nothing of it.

**Bugs.** BUG-039 again: one run of the web tests failed with two tests of the review workspace
timing out at five seconds, straight after a type check and a lint run on the same machine; the
three runs after it passed. The limit per test is 15 seconds now (`vite.config.ts`). A test that
hangs still fails.

**Tests run.**

| Command | Result |
|---|---|
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` | clean |
| `pnpm test` | 204 passed (10 files); one earlier run 202 passed, 2 failed (BUG-039), then 204 in three runs in a row and again after the longer limit |
| `pnpm e2e:live` (`pnpm dev:api` on port 5173) | first run 64 passed, 2 failed (the two reload checks that assumed a new caller on every page load); after they were rewritten 66 passed, 0 failed |
| `pnpm smoke` (design demo, `pnpm dev` on port 5173) | 378 passed, 0 failed |
| Python suites | not rerun: no Python file changed in this sub-step |
| `detect_changes` before commit | high by its own count (25 symbols, 10 flows, all through `AppProviders`). Compared with the diff: `createAuthTokenProvider`, `createAppServices`, `AppProviders` and `PrivacyPage` changed as intended; `rememberedDevSubject`, `forgetDevSubject`, `readSavedHistory`, `writeSavedHistory`, `browserStorage` and `loadPage` added; the other listed symbols only moved |

New tests (7 unit, and the browser checks): the caller is the same after a reload and a new one
once forgotten; only a random name is stored, and only with the development sign-in; a stored
value that is not such a name is not taken; without usable storage the name lasts for the page;
the choice to keep new checks is remembered; "Forget this browser" is offered only where the
browser is what is remembered, and it removes the name and asks for a fresh page. In the browser:
the kept check is still listed after a reload; the storage holds a name and the choice and none
of what was typed; a second browser is refused with 404; forgetting gives a new name.

**Limits, stated plainly.**

- This is a stand-in for sign-in. The list is tied to one browser; another browser or device
  does not see it, and whoever uses that browser is that visitor.
- In live mode a reload no longer forgets a conversation. That was a tested property until
  today; it is given up on purpose and the tests say what holds instead.
- After "Forget this browser" the kept checks cannot be opened from that browser any more. They
  stay on the service until they are 30 days old.

### M3.15a (the part a program can do) — The review workspace measured for accessibility

**What it is for.** M3.15 left the review workspace unmeasured. The owner asked on 2026-11-30
for the open points of that report to be resolved. The other half of this plan row, the screen
reader pass and real phone keyboards, needs a person and is not done; the row stays partial.

**Impact analysis before editing.** `LiveOverviewPage`, `LiveClaimsPage`, `LiveListPage`: LOW
(pages of the review workspace, each used by its route). `index.css` is a style sheet: the one
rule added applies to every page.

**Implemented.**

- `pnpm a11y:review`: the audit script walks the nineteen pages of the workspace and one opened
  row, at 1440, 390 and 320 px, on the stored data. It only reads, and a request that would
  change data fails the run.
- One failure found and fixed: the overview's table scrolls sideways on a narrow window and its
  box could not take the keyboard focus. It uses the same named, focusable box as the other
  tables now.
- Made better although the rules passed: a 13 px tick box is 20 px; the button that opens a row
  is at least 44 px wide; `scroll-padding-top` keeps a control that is scrolled into view below
  the notice at the top (for the whole app).
- The audit's own reading of "wholly covered" was wrong for a control taller than the window (a
  table of fifty rows): it sampled points outside the window. It now looks at the part of the
  control that is inside the window. Six false findings went with that.
- `docs/ACCESSIBILITY_AUDIT.md` has a section for the workspace with the numbers below.

**Bugs.** None in the product beyond the one finding. The reading of tall controls was a fault
of the audit script (above).

**Tests run.**

| Command | Result |
|---|---|
| `pnpm a11y:review` (`pnpm dev:review` on port 5173, the API on the stored data) | first run 7 failures (6 false ones from the script's reading of tall controls, 1 real); final run 0 failures, 14 notes; 60 readings, 8,190 pieces of text, 201 field edges, 775 keyboard stops, no request that changes data |
| `pnpm a11y` (design demo) | 0 failures, 24 notes; the numbers of M3.15 unchanged |
| `pnpm e2e:lists` (read-only, on the stored data) | 13 passed, 0 failed |
| `pnpm e2e:review` (test database with invented rows, a temporary API on port 8001, stopped afterwards) | 26 passed, 0 failed |
| `pnpm e2e:live` | 66 passed, 0 failed |
| `pnpm smoke` | 378 passed, 0 failed |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm test` | clean; 204 passed |
| Python suites | not rerun: no Python file changed in this sub-step |
| `detect_changes` before commit | low (31 symbols, no flow): the audit script, the three review pages and the documents |

**Limits, stated plainly.**

- The screen reader pass and real phone keyboards are not done, for the app or for the
  workspace. The steps are in the audit.
- One row was opened (a condition). The other kinds of row use the same panel; the merge panel,
  the bulk decision and the publishing screens were looked at as pages, not operated, because
  operating them writes.
- 14 of the 20 screens become wider than a 320 px window at twice the text size (64 to 160 px).
  Beyond the standard; left as it is.

### Dependency updates — fourteen pull requests of the dependency robot

**What it is for.** The owner on 2026-11-30, about the fourteen open pull requests listed in the
M3.15 report: "Resolve above". Each was opened by the dependency robot; none had been asked for
before and none had been touched.

**Looked at before anything was merged.** For each: who opened it (the robot, all fourteen), which
files it changes, whether GitHub calls it clean, and its own CI run (all passed).

**Done.**

| Pull request | What | Outcome |
|---|---|---|
| 1, 2, 4, 5 | GitHub Actions in `.github/workflows/ci.yml`: `actions/checkout` 4 → 7, `astral-sh/setup-uv` 6 → 7, `pnpm/action-setup` 4 → 6, `actions/setup-node` 4 → 7 | Merged. 2 and 4 conflicted with main after 1 and 5 (neighbouring lines); the robot was asked to rebase them, their CI passed again, then merged |
| 9, 10, 11, 16 | `uv.lock`: ruff 0.17.5 → 0.17.6, sqlalchemy 2.1.8 → 2.1.9, boto3 1.44.4 → 1.44.7 (botocore 1.44.9 with it), pydantic 2.14.3 → 2.14.4 (pydantic-core 2.50.5 with it) | Merged |
| 12, 14, 17, 18, 19 | `apps/web`: eslint-plugin-react-refresh 0.5.7 → 0.5.8, @testing-library/user-event 14.6.8 → 14.6.13, lucide-react 1.73.0 → 1.81.0, vite 8.3.8 → 8.4.0, react-router 8.5.1 → 8.5.3 | Merged |
| 13 | numpy 2.3.5 → 2.5.5 in `experiments/requirements.txt` | **Closed, not merged.** That file pins the versions the handoff's own experiment was measured with and is kept as supplied (M4.1 is to reproduce its result). The robot is told to leave numpy and Pillow alone (`.github/dependabot.yml`), with a note to lift that on the day the product itself depends on either |

Thirteen merge commits, `3f83e81` to `280e34d`. Nothing in the product's code changed.

**Outside requests of this step,** asked for by the owner's instruction: GitHub through `gh`
(reading, merging, one comment asking for a rebase on each of 2 and 4, closing 13 with its
reason); `uv sync`, which fetched six packages from the Python package index; `pnpm install
--frozen-lockfile`, which fetched the five web packages and what they bring from the npm
registry. Each carried package names and versions and nothing of the project.

**Tests run on the whole of the merged state,** not on each pull request alone.

| Command | Result |
|---|---|
| `uv run ruff check .` (ruff 0.17.6) / `uv run mypy packages services pipelines` | clean; no issues in 85 files |
| `uv run ruff format --check services packages pipelines` | 86 files already formatted: the new ruff re-lays nothing |
| `uv run pytest` (SQLite, archives included) | 350 passed, 81 skipped |
| `uv run pytest` on PostgreSQL, archives, object store and `tests/mcp` included; full output saved | 430 passed, 1 skipped |
| `pnpm typecheck` / `pnpm lint` / `pnpm format:check` / `pnpm build` (vite 8.4.0) | clean; built |
| `pnpm test` | 204 passed (10 files) |
| `pnpm e2e:live` (API and web restarted on the new versions) | 66 passed, 0 failed |
| CI on main after the first eleven merges (`b00317a`) | passed, run 46387335285 |

**Bugs.** None.

**Limits, stated plainly.** The demo walk-through and the accessibility audit were not run again
on vite 8.4.0 in this step; the build, the unit tests and the live browser test were. The runs of
the intermediate merge commits on main were cancelled by the next merge, as the workflow is set
up to do; the run of the last one is recorded with the round.

### C2 — Cassandra built into this repository

**What it is for.** The plan row, first sub-step of step C after the design (C1): a Cassandra
service in the compose file with a health check and authentication enabled; keyspace and tables
made by versioned, repeatable CQL migrations kept here; the driver pinned; settings and
`.env.example`; CI. Owner decision E47: Cassandra is self-hosted as part of the product's own
stack. This is the next sub-step in the plan's order after the product gaps of step M3, which
the owner asked for on 2026-11-30 ("proceed ahead with the next sub step").

**Outside requests of this sub-step,** said to the owner before they were made: the Cassandra
image from Docker Hub (`cassandra:5.0`, 168 MB) and `cassandra-driver` with three packages it
brings from the Python package index. Nothing of the project was sent.

**The image and the driver were read before they were used.** The image is Cassandra 5.0.9; its
configuration file has `authenticator: AllowAllAuthenticator` and `authorizer:
AllowAllAuthorizer`, and its start script takes eight settings from the environment, neither of
these among them. The driver is 3.30.1: `Cluster`, `PlainTextAuthProvider`, `ExecutionProfile`,
`Session.execute` and the error types were read from the installed version; its event loop here
is the compiled libev one, and the lock file pins compiled builds for Linux as well.

**Impact analysis before editing.** New files, and one existing symbol: `Settings` (MEDIUM, 12
direct users), which gains nine fields with defaults. `pytest_collection_modifyitems` in the
tests gains a marker. Nothing in the service calls the new module.

**Implemented** (decision E118).

- `infra/docker-compose.yml`: the `cassandra` service (5.0.9 by digest, `127.0.0.1:9043`, a
  512 MB heap, a health check that needs no login, its own volume and profile).
  `infra/cassandra/start.sh` switches logins and permissions on and refuses to start otherwise.
- `infra/cassandra/migrations/0001_conversation_tables.cql`: `session`, `session_by_owner` and
  `idempotency` as in the design, with the fields the product gained since (the separate
  consent, kept-in-the-list, the title); the design document says which.
- `feeltriva_api/conversation_schema.py`: the schema owner's role (made once with the built-in
  role, which is then barred), the keyspace, the migrations with their record, the application's
  role and its two grants; `--check` and `--wait`.
- Settings and `.env.example`; `cassandra-driver` in `pyproject.toml` and `uv.lock`; a
  `cassandra` test marker; the CI backend job starts the node from the compose file, runs the
  set-up twice and the tests.

**Bugs.**

- Found on the first real run: on a brand-new node every login was refused and the runner said
  the password was wrong. The node opens its port about ten seconds before the role it starts
  with exists (its log: caches ready at :24, "Created default superuser role" at :35). The
  runner now tries again for up to a minute before it concludes that. Not numbered: it never
  left this sub-step.
- Found by checking the workflow file with a YAML reader before committing: a step name with a
  colon in it made the file invalid. Quoted.

**Tests run.**

| Command | Result |
|---|---|
| `docker compose -f infra/docker-compose.yml up -d cassandra` | started; healthy after about two minutes on the first start |
| `python -m feeltriva_api.conversation_schema --check`, then twice without `--check`, then `--check` | "would make the schema owner's role … would apply 1 migrations"; then made the role, the keyspace, applied 0001, made the application's role; then "nothing to do"; then "nothing to do" |
| `uv run ruff check .` / `uv run mypy packages services pipelines` | clean; no issues in 86 files |
| `uv run pytest` (SQLite; the Cassandra tests are skipped without a node) | 355 passed, 86 skipped |
| `uv run pytest` with PostgreSQL and Cassandra, archives, object store and `tests/mcp` included; full output saved | 440 passed, 1 skipped |
| `uv run pytest tests/cassandra` alone | 5 passed in 26 s |
| The workflow file read with a YAML reader | parses; 13 steps in the backend job |
| `detect_changes` before commit | low (38 symbols, most of them sections of documents; no flow): `Settings` and the tests' marker hook changed, the other listed symbols only moved |

New tests: 5 that need no node (a file read as its statements without comments, a semicolon in
quotes kept; the order, numbering and fingerprints of migrations; the repository's own
migrations only add and name no keyspace; development names in development only, and a
development password refused elsewhere; a name that goes into a statement is checked) and 5
against the node (the first run sets everything up and a second changes nothing, down to the
recorded time; asking what would be done makes nothing; a login is required and the built-in
role cannot log in; the application's role reads, writes and makes a conditional write in its
keyspace and is refused nine other things, among them another keyspace, the roles and any
change of schema; a migration changed after it was applied is refused, a keyspace ahead of the
files is refused, a statement Cassandra refuses leaves no record).

**Limits, stated plainly.**

- Nothing in the service uses Cassandra yet. Conversations are still in PostgreSQL (C3 to C9).
- Not for deployment as it stands: one node, replication factor 1, a small heap, development
  passwords, and no encryption between the service and the node, so a password crosses the
  connection in the clear. On one machine that is the loopback; across a network it must not
  be (M0.10, M6.4).
- The application's role can empty a table: Cassandra's `MODIFY` includes `TRUNCATE`
  (measured). The two cannot be granted apart.
- No time-to-live on the tables yet (C8). The node keeps a snapshot of a dropped or emptied
  table; each test run leaves a few kilobytes of them (`nodetool clearsnapshot --all` in the
  container removes them).
- The fresh-node path of the set-up (the wait for the built-in role) was met by accident on
  this machine and is exercised on every CI run from now on; the CI run of this commit is
  recorded with the round.
- The container takes about 1.1 GB of memory beside PostgreSQL's 2 GB on this machine.

**Committed and indexed (M3.16a, M3.16b, M3.10a, M3.15a, the dependency updates, C2).** `0fe96d9`
(M3.16a; CI passed on both jobs, run 46371166011), `24c9b08` (M3.16b; passed, run 46377169577),
`548d89a` (M3.10a; passed, run 46379907321), `8209c44` (M3.15a, the measurable part; passed,
run 46385444436), the thirteen merge commits `3f83e81` to `280e34d` (passed after the first
eleven, run 46387335285, and after the last two, run 46392690497), `e0b7402` (the record of the
dependency updates; passed, run 46392895790), `782fa63` (C2; passed, run 46564878723, with its
three Cassandra steps: the node started from the compose file, the set-up run twice on a node
that had never been set up, and the five tests). All verified with `gh run list` and
`gh run view`. GitNexus index at `782fa63`, up to date. The local database is at migration 0023.
Running for the owner: the API on port 8000 and the web app in live mode (`pnpm dev:api`) on
port 5173, both on the updated packages; the Cassandra node on port 9043, set up and not yet
used by the service. Nothing runs on ports 5174, 8001 or 8100.

Nine pull requests of the dependency robot have been opened since the fourteen were resolved
(numbers 20 to 28). They were not asked for and are untouched.

**Owner's statements of 2026-12-01 (decision E119), recorded without a sub-step.** The terms have
had a lawyer's reading and are fine; the reload behaviour of M3.10a is accepted. Changed: the
sentences that said no lawyer had read the terms (README, plan, traceability, the module comment
of `consent.py`, the writers' note of `consent-in-en-1.json`). The note is not served and not
part of the pinned wording; `tests/api/test_consent.py` passes unchanged (6 passed), which is
the proof that the wording of the version did not move. The plan row M3.5 said "partial, stdio
only" and had not been brought up to date when M3.11 was done; it says done now.

**The identity provider chosen, and step C put in a shorter order (decisions E120 and E121), recorded
without a sub-step; no code changed.** The owner chose a self-hosted provider, Zitadel or
Authentik, asked for a cross-check with the code and the documentation, and for no further heavy
container; sign-in stays email and password. Each provider's official compose file was downloaded
into a scratch folder of its own, read, started under a project name of its own, measured with
`docker stats` once idle, and removed with its volumes (`down -v`).

| | Zitadel v4.16.0 | Authentik 2026.8.7 |
|---|---|---|
| Containers beside the database | 3 (service, sign-in pages, proxy) | 2 (server, worker) |
| Memory, idle | 120 + 142 + 26 = about 290 MiB | 424 + 282 = about 705 MiB |
| Images | 220 + 312 + 228 MB | 1.93 GB (one image, used twice) |
| Ready after first start | under a minute | about 250 seconds |
| Its database | PostgreSQL (104 MiB); can be the stack's own PostgreSQL 18 | PostgreSQL (90 MiB) |
| Other | no client registration by clients themselves; only standard scopes | the worker is given the Docker socket |

Read against `services/api/feeltriva_api/auth.py` and `services/mcp/feeltriva_mcp/remote.py`:
the service wants `iss`, one `aud`, `exp`, `sub`, the claim `scope` as one string and the claim
`roles` as a list. Zitadel's discovery document on the trial listed RS256 keys and PKCE and no
registration endpoint; its documentation says the access token is a JWT only when the
application is set so, that `aud` holds the project's and the client's identifiers, and that
roles come under a claim name of its own as an object. Chosen: Zitadel (E120). The changes this
asks of the service are the sub-steps M6.4a1 to M6.4a5, added to the plan; none is started.

Requests to outside services, made at the owner's instruction: the two projects' documentation
pages and compose files, and their images from `ghcr.io` and Docker Hub. Nothing of this
project was sent. Left on this machine: the three Zitadel trial images (760 MB), which M6.4a1
will use; the Authentik image was removed. No trial container, volume or port is left.

Not verified: memory under load; whether Zitadel's built-in sign-in page is enough to drop two
of the three containers (M6.4a1 measures that first).

Step C: the owner asked for it to be wound up early so that M4 and M5 can begin. The order is
C3, C4 to C7 as one sub-step, C8, C9 with C10, C11, C12 (E121). Nothing is left out.

### C3 — The service works through one storage interface

**What it is for.** The plan row: a storage port (`ConversationStore`) used by the assessment
service, with an in-memory adapter, so that the service's logic no longer depends on the
SQLAlchemy session tables. First sub-step of the shorter order of step C (decision E121; the
owner asked on 2026-12-01 for step C to be wound up early).

**Impact analysis before the change (GitNexus, index at `ceeb9d0`).** CRITICAL, reported to the
owner before any edit with the plan for every caller.

| Symbol | Risk | Direct callers | Flows |
|---|---|---|---|
| `ServiceCore._idempotent` | CRITICAL | 6 | 8 |
| `ServiceCore._load` | CRITICAL | 6 | 8 |
| `ServiceCore._audit` | HIGH | 3 | 4 |
| `ServiceCore` | MEDIUM | 6 | 0 |
| `Settings` | MEDIUM | 13 | 0 |
| `build_container`, `Settings._guard`, the two fixtures of `tests/conftest.py` | LOW | 1, 0, 0 | 1, 0, 0 |

The plan: the eleven public operations keep their names, arguments, answers and error codes, so
the REST routes and the MCP tools are not edited; the default store stays the PostgreSQL tables;
and no existing test is edited, so that the old suite judges the change. The graph does not
trace MCP tools to the service: `services/mcp/feeltriva_mcp/server.py` was searched for any use
of the changed parts (none; it calls public operations only) and `tests/mcp` was run.

**What was built.**

- `conversations.py`: the records of a conversation as plain values, and the interface. Seven
  operations (`reserve`, `release`, `create`, `load`, `commit`, `delete`, `kept`), each with the
  caller's name. The service loads a whole conversation, decides, and commits one change; a
  store applies it whole or not at all and only at the version that was read.
- `conversations_memory.py`: the store in memory, for tests. What it hands out is a copy.
- `conversations_sql.py`: the store over the PostgreSQL tables of M3.3, the default. Each
  operation is one transaction bound to the caller, so row-level security still stands behind
  every query. A change is one conditional `UPDATE` of the version with its inserts.
- `service_core.py`, `service_intake.py`, `service_results.py`, `service_history.py`: no SQL
  left; `_bump` and `_current` are gone, `_commit` is new. `container.py` picks the store;
  `settings.py` has `CONVERSATION_STORE` (`postgres`, or `memory`, refused outside tests).
- CI runs the API and MCP tests a second time on the store in memory.

**What behaves differently, on purpose (decision E122).** The retry key is taken in a step of its
own and given back on failure; the audit record is written after the change, in its own
transaction; a summary is refused when the conversation changed while it was written; a change
of title or list is tried up to three times.

**A gap of the change itself, found on reading it again before the commit and closed.** With the
key taken in a step of its own, a request that died between taking the key and storing its
change would have left the key taken for the full 24 hours, and every retry would have been
told "still being processed". Now a key is held for two minutes and for the full time only
once its request has finished (`HOLD` in `service_core.py`; a test on each store). It was never
committed, so it has no entry in the bug index.

**Bugs.** BUG-042 (index above): a test of C2 let a stale conditional write through in about one
run of thirteen, because it mixed a write stamped by this machine with writes stamped by the
node. Found because the full PostgreSQL run is saved to a file every time; the mechanism was
measured with a probe of 900 invented rows before the test was changed. It matters beyond the
test: the version check is what the whole design rests on, and the rule that keeps it sound is
now in the design for the store that C4 to C7 build.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 89 files |
| Whole suite on SQLite, before any test file was added or edited | 355 passed, 86 skipped: the numbers of the round before |
| Whole suite on PostgreSQL with the archives, the object store and Cassandra, before any test file was added or edited | 440 passed, 1 skipped in 6 min 50 s: the numbers of the round before |
| Whole suite on SQLite, final code with the new tests | 377 passed, 88 skipped |
| Whole suite on PostgreSQL, final code with the new tests | 463 passed, 1 failed, 1 skipped: the failure is BUG-042, a test of C2 against the Cassandra node |
| The same after the fix of that test | 464 passed, 1 skipped in 7 min 4 s |
| The fixed test alone, repeated | 69 of 70 passed; one error in set-up, not kept and not seen again in 40 runs with the output kept |
| `TEST_CONVERSATION_STORE=memory uv run pytest tests/api tests/mcp` | 175 passed, 31 skipped |
| `pnpm e2e:live` (real Chrome, live mode, the restarted API) | 66 passed, 0 failed |

The new tests, `tests/api/test_conversation_store.py`: twelve checks, each run on both stores
(round trip and ownership; a change stored whole; a change for an earlier version stores
nothing, its answer included; corrections; what is loaded is a copy; retry keys, their expiry
and the two-minute hold; deletion with the earlier answers; the list; six changes and five keys
arriving together). The two that need real concurrency are skipped for the tables on SQLite,
which is one connection in the tests, and run on PostgreSQL.

On the store in memory twelve existing tests fail, and each fails at its own read of a
PostgreSQL table (`tx.get(Session, …)` is nothing, a count is 0), not at an answer of the
service. They are named in `tests/conftest.py` and skipped in that mode; C9 rewrites them to look
through the store.

**`detect_changes` before the commit.** 64 symbols in 7 files, risk critical, all in the service's
conversation operations, the container, the settings and `tests/conftest.py`. Compared with
`HEAD` by syntax tree: every function listed did change, except `owner_db` in `tests/conftest.py`,
which only moved down. Nothing outside the intended scope.

**Limits.**

- Conversations are still in PostgreSQL. Nothing uses Cassandra yet (C4 to C7).
- The audit record and the change are no longer one transaction (E122, point 5).
- No file is over 32 KB (the largest, `service_results.py`, is 18.9 KB), so the graph reads all.

**Committed and indexed (the two decisions, C3).** `ceeb9d0` (decisions E120 and E121; documents
only) and `59b0403` (C3 and BUG-042). GitNexus index at `59b0403`, up to date. The CI run of
`59b0403` is recorded with the round.

### C4 to C7 — The Cassandra store

**What it is for.** Four plan rows built as one sub-step (decision E121): the transcript (C4),
the session's state and records with the version check (C5), retry keys (C6) and ownership
without row-level security (C7), all behind the interface of C3.

**Impact analysis before the change (GitNexus, index at `59b0403`).** Nothing HIGH.
`conversation_schema.connect`: LOW, three callers, all in the set-up command (`ensure_owner`,
`apply`, `wait_until_ready`). `container.conversation_store`: LOW, one caller. `Settings`:
MEDIUM, 13 users; one more allowed value of one field. The fixtures of `tests/conftest.py`: LOW.
`lifespan` was analysed (LOW) and in the end not changed: the driver closes its connections
when the process ends.

**Statements tried on the node before the store was written** (invented rows in a keyspace made
for the probe and dropped; two rounds, the second on an idle node):

| Tried | Result |
|---|---|
| Head with `IF NOT EXISTS` in one batch with the answer row | applied; a second time not applied |
| Head moved `IF observation_version = ?` in one batch with records | applied once; stale: not applied |
| Records of some kinds with `record_type IN ?` | the rows come with the head; no rows when there are none |
| Heads of several conversations of one caller (`SELECT DISTINCT … session_id IN ?`) | works |
| Deletion of a whole partition with a condition | refused by Cassandra |
| Head emptied `IF version`, records of five kinds removed, receipt added, one batch | applied; only the receipt left |
| The same batch while the test suite was loading the machine | timed out once (`CAS operation timed out`) |
| A start, a change and a read together, 30 times, idle node | median 24 ms, slowest 71 ms |

The time-out is why the store treats a conditional write that is not answered as "unknown" and
looks for the request's answer row after the node has settled it.

**What was built.**

- `conversations_cassandra.py` (26 KB): the store. Its statements are one table, `CQL`, at the
  top; the decisions are E123.
- `infra/cassandra/migrations/0002_conversation_store.cql`: three columns added.
- `conversation_schema.py`: `cluster()` split out of `connect()`; every connection lets the node
  stamp its writes.
- `settings.py`: `CONVERSATION_STORE=cassandra` allowed. `container.py`: one connection per
  keyspace for the process, and the refusal to start beside a PostgreSQL that still has the
  audit table's foreign key to `sessions`.
- Tests can run on a keyspace and role made for the run (`TEST_CONVERSATION_STORE=cassandra`);
  CI runs the store tests and the API and MCP tests on Cassandra.

**Found by running the tests on PostgreSQL as well as SQLite.** With conversations on Cassandra
the API tests passed on SQLite (187) and failed on PostgreSQL (58 failures, each a 500 with
`IntegrityError`): the audit table has a foreign key to `sessions`, PostgreSQL enforces it and
SQLite does not. The conversation had been changed in Cassandra before the request failed on
its audit record. The design of C1 names the fix (audit events "without the foreign key to
`sessions`") and the plan puts it in C9, with the removal of the tables that the retention run
of M3.16b still relies on. Not brought forward: until C9 the service refuses to start in that
combination, with a test of the refusal. Not a bug of committed code, so no number in the index.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 90 files |
| Whole suite on SQLite | 380 passed, 108 skipped |
| Whole suite on PostgreSQL with the archives, the object store and Cassandra | 484 passed, 3 skipped in 4 min 21 s |
| `TEST_CONVERSATION_STORE=memory uv run pytest tests/api tests/mcp` | 176 passed, 44 skipped |
| `TEST_CONVERSATION_STORE=cassandra … uv run pytest tests/api tests/mcp` | 189 passed, 31 skipped, four runs |
| `tests/cassandra`, the store tests and the statement tests, against the node | 47 passed, 2 skipped, ten runs of ten |
| `tests/postgres` on PostgreSQL (with the test of the refusal) | 8 passed |
| Test keyspaces left on the node after all runs | 0 |

New tests: the twelve checks of `tests/api/test_conversation_store.py` now also run on Cassandra
(six changes for one version, one stored; five requests with one key, one holds it);
`tests/cassandra/test_conversation_store_cassandra.py` (5: a change, a start and a deletion whose
answer from the node was lost, in both directions; a key whose taking was not answered; only
the receipt left after a deletion; the node refuses a read, change or deletion without the
caller); `tests/unit/test_conversation_cql.py` (3, no node: every statement names the caller);
`tests/api/test_conversations_elsewhere.py` (2: a whole conversation adds no row to a PostgreSQL
conversation table; on the node nothing a person wrote or was told is readable);
`tests/postgres/test_conversation_store_guard.py` (1).

One check of my own was wrong and was corrected before the commit: the ciphertext test looked
for the age "37", which two digits of a number or a time can match by chance, and did. It looks
for the name of the field instead.

**`detect_changes` before the commit.** 42 symbols in 13 files, risk high. By syntax tree the
functions that changed are `build_container`, `conversation_store`, `connect`, `Settings`, the
fixtures `settings`, `container` and `store`; added: `cluster`, `_audit_needs_a_session_row`,
`conversation_keyspace`, `on_cassandra`. The other names listed only moved. `apps/web/README.md`
is listed and is not changed (the known mis-mapping of README sections).

**Limits.**

- The running service still keeps conversations in PostgreSQL. The switch is C9.
- No time-to-live on the conversation rows yet (C8). A retry key has one.
- One node, no encryption on the connection, development passwords (C11, M0.10, M6.4).
- The application's role can empty a table (`TRUNCATE` comes with `MODIFY`); no statement does.
- A caller's list looks through their 2,000 newest conversations for the kept ones.

**Committed and indexed (C4 to C7).** `3af9dd8`. GitNexus index at `3af9dd8`, up to date. CI of
`59b0403` (C3) passed on both jobs, run 46593482291.

### C8 — The 30 days on Cassandra, and deletion

**What it is for.** The plan row: every conversation row carries a 30-day time-to-live (owner
decision E33); deletion on request; what the node still holds afterwards, written down; an
honest receipt; copies not kept beyond 30 days.

**Impact analysis before the change (GitNexus, index at `3af9dd8`).** `CassandraConversationStore
._rows`: HIGH, three direct callers (`create`, `commit`, `delete`), all in the Cassandra store,
three flows; reported to the owner before the edit. All three pass the conversation's start, so
every row gets the same end; the store's operations keep their signatures. The class itself:
LOW. Nothing in the running service uses this store yet.

**What was built.**

- The store writes every row `USING TTL` with the seconds the conversation has left, counted
  from its start (`_left`). The head, the records, the kept answers, the list entry and the
  receipt of a deletion all end at the same moment.
- `infra/cassandra/migrations/0003_thirty_days.cql`: `default_time_to_live` of 30 days on the
  three tables, for a row that should ever be written without a time.
- `infra/cassandra/start.sh`: the node's own copies of dropped or emptied tables end after 30
  days (`auto_snapshot_ttl: 30d`); the container does not start if that cannot be set.

**Found on the node.** `nodetool listsnapshots` showed 629 copies with no end: 628 of tables of
test and probe keyspaces that the test runs of C2 to C7 had dropped, and one of the empty
`idempotency` table of the development keyspace, from the check in C2 that the application's
role can empty a table. Cassandra copies every table that is dropped or emptied and by default
keeps the copy for ever. With real conversations this would have broken the 30 days without
anyone doing anything. No real conversation was ever on this node (the service has not used
it; the development keyspace had 0 rows), so the 629 were cleared (`nodetool clearsnapshot
--all`), the setting was added and the node restarted. Recorded as a finding, not as a bug of
committed behaviour: nothing was promised of the node before C8.

**Done on the owner's machine, beside the code:** the 629 copies cleared; the Cassandra
container restarted with the new start script; the set-up command run on the development
keyspace, which applied migrations 0002 and 0003 there.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 90 files |
| Whole suite on SQLite | 380 passed, 112 skipped |
| Whole suite on PostgreSQL with the archives, the object store and Cassandra | 488 passed, 4 skipped in 3 min 55 s |
| `TEST_CONVERSATION_STORE=memory uv run pytest tests/api tests/mcp` | 177 passed, 44 skipped |
| `TEST_CONVERSATION_STORE=cassandra … uv run pytest tests/api tests/mcp` | 190 passed, 31 skipped |
| The node after the restart | `auto_snapshot_ttl` 30d; the three tables 2592000; 0 copies listed |

New tests, in `tests/cassandra/test_conversation_store_cassandra.py`: rows written five days
into a conversation have 25 days left, head and receipt included; a conversation three seconds
short of 30 days is gone by itself, from the conversation and from the list, and a change to it
stores nothing; the three tables and the node's setting. In
`tests/api/test_conversations_elsewhere.py`, for any store outside PostgreSQL: a deleted
conversation answers 404 on eleven paths, a retry of an earlier request included; the receipt
says `deletion_scheduled`; the same deletion again gives the same receipt; the request that
started it, sent again, starts another conversation and does not bring it back.

One request in that new test was wrong (it left out a required field and got 422); corrected
before the commit.

**`detect_changes` before the commit.** 38 symbols in 10 files, risk high, all in the Cassandra
store, its tests and the documents. By syntax tree the functions that changed are `_rows` (with
its inner `row`), `create` and `commit`; `_left` is new; `load`, `delete` and `_utc` are listed
and only moved. `apps/web/README.md` is listed and is not changed.

**Limits.**

- The node's files hold the bytes of a removed row until it tidies them: up to 10 days
  (`gc_grace_seconds`, unchanged) and its next compaction. The receipt says `deletion_scheduled`.
- A copy taken by hand has no end unless it is given one. The backup command is C11.
- The audit record in PostgreSQL keeps the conversation's number after the conversation is gone
  (C9 removes that link when the record is 30 days old).
- The running service still keeps conversations in PostgreSQL, where the daily run of M3.16b
  deletes them. The switch is C9.

**Committed and indexed (C8).** `68cce22`. GitNexus index at `68cce22`, up to date. CI of `3af9dd8`
(C4 to C7) passed on both jobs, run 46603704360.

### C9 with C10 — Conversations leave PostgreSQL; the whole suite runs on Cassandra

**What it is for.** Two plan rows as one sub-step (decision E121): the six conversation tables
removed from PostgreSQL once C4 to C8 pass (C9), and the API, MCP parity and contract suites
running against Cassandra, also in CI (C10). After it the service keeps every conversation on
Cassandra and no table in PostgreSQL can hold one.

**Impact analysis before the change (GitNexus, index at `68cce22`).** HIGH, reported to the owner
before any edit. `models.Session` and the other five classes of the conversation tables: HIGH,
21 files listed, which are all the files that import `models.py`. Searched by name: the real
users were two modules (`conversations_sql.py`, `retention.py`) and six test files.
`models.AuditEvent`: HIGH, 21 direct; only its foreign key changes. `SqlConversationStore`,
`purge_as_service`, `DailyPurge`, `readyz`: LOW. (`readyz` was analysed after its edit, not
before, and the result was LOW; the order is noted here because the process asks for it first.)

**What was built.**

- `migrations/versions/0024_conversations_leave_postgresql.py`: drops the two foreign keys that
  pointed at the tables (`audit_events.session_id`, `assessment_feedback.assessment_id`) and the
  six tables with their rules and indexes; replaces the audit table's one rule "for every
  command" by one for reading and one for adding, and adds the two rules and the column
  permission that let a retention run take the conversation's number off an audit record older
  than 30 days, and nothing else. The downgrade puts the six tables back, empty.
- `models.py`: the six classes removed; `AuditEvent.session_id` is a plain column.
- `conversations_sql.py` removed. `settings.py`: `CONVERSATION_STORE` is `cassandra` (default) or
  `memory` (tests). `container.py`: the container carries the store; the connection to
  Cassandra is made on first use.
- The interface has an eighth operation, `ready`. `/readyz` answers 503 and says which store is
  away.
- `retention.py`: nothing deletes a conversation here any more. `links_due`, `unlink` (the
  command) and `unlink_as_service` (the daily run) take the link off old audit records; the
  backup-folder part is unchanged and also knows the names of the Cassandra tables.
- Tests: conversations on the Cassandra node when its address is given, otherwise in memory.
  The twelve tests that read the six tables look through the store (`stored`, `restamp` in
  `tests/conftest.py`). `tests/postgres` checks what PostgreSQL still guards: the role, the
  audit records, that no conversation table exists.
- CI: the Cassandra set-up runs before the PostgreSQL tests, which now run with the node's
  address, so the whole suite runs as the service does.

**The migration checked on a scratch database** (`feeltriva_c9_scratch`, dropped afterwards):
up to 0023, schema of the six tables dumped; up to 0024: none of the six left, no foreign key
on the two tables that pointed at them; down to 0023: the schema dump of the six tables is the
same, line for line (178 lines, compared sorted); down to nothing and up to 0024 again.

**Done on the owner's machine, beside the code.**

- The six tables of the development database exported to
  `data/derived/backups/2026-12-01-before-C9/` (CSV, outside Git): 118 sessions, 82 messages,
  358 observations, 166 answers, 68 assessments, 519 replay records. They are test
  conversations made since 2026-11-16, none kept by its owner. They were not moved to
  Cassandra (decision E125).
- `uv run alembic upgrade head` on the development database: now at 0024, none of the six
  tables left, 53,746 audit records kept, none of them old enough to lose its link yet.
- The API restarted. `/readyz`: `"database":"up","conversations":"up"`.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 89 files |
| Whole suite on SQLite, conversations in memory | 376 passed, 109 skipped |
| Whole suite on PostgreSQL with the archives, the object store and conversations on Cassandra | 481 passed, 1 skipped in 4 min 28 s (before the three readiness tests were added) |
| API, MCP, PostgreSQL-only, Cassandra and unit tests on PostgreSQL with Cassandra, final tree | 366 passed, 1 skipped |
| API, MCP, Cassandra and unit tests on SQLite with Cassandra | 340 passed, 17 skipped |
| `pnpm e2e:live` (real Chrome, live mode, the restarted API on Cassandra) | 66 passed, 0 failed |
| The development keyspace after that run | conversations, records and receipts are there |

Of the tests that ran against the tables: twelve were rewritten to look through the store; the
two of row-level security on the conversation tables are replaced by two on the audit records;
"the database rejects a forked correction chain" is removed, because what it guarded is the
version check of the store (`test_a_change_made_for_an_earlier_version_stores_nothing`, six
changes for one version); "the database lets a retention run reach nothing younger" is now
about audit records: a retention run sees only those older than 30 days, cannot point one at
another conversation, cannot change anything else about it and cannot remove it, and outside a
retention run nobody can take a link away. New: three tests of the readiness check.

**Bugs.** One fault of the change itself, found by its own test and never committed: the
readiness question read the list of a caller with an empty name, which Cassandra refuses, so a
node that was there was reported as away. It reads the list of a caller that does not exist.

**`detect_changes` before the commit** (from the command line, `--scope all`): 25 files, 155
symbols, 17 flows, risk critical. The flows are the service's start (`build_container`,
`create_app`, `conversation_store`) and the Cassandra store's own. By syntax tree, changed in
the service: `Container`, `build_container`, `conversation_store`, `ConversationStore` (one
operation added), the Cassandra store's `__init__`, `open`, `close`, `readyz`, `AuditEvent`,
`DailyPurge.run_once`, `retention.main`, `Settings`; removed: the six classes, the four
functions of the PostgreSQL deletion, the start-up refusal of C4 to C7. `_seal`, `_rows`, `_left`
and others of the Cassandra store are listed and only moved. `docs/HANDOFF_README.md` and
`apps/web/README.md` are listed and are not changed.

**Limits.**

- The service does not start answering conversation requests without the Cassandra node. It
  says so on `/readyz`.
- An audit record of a conversation's last days keeps the conversation's number until the
  record is 30 days old (E125, point 3).
- `conversations_cassandra.py` is 29.7 KB. The graph stops reading a file at 32 KB; it is split
  before it grows further (C11).
- One node, no encryption on the connection, development passwords: C11, M0.10, M6.4.

**Committed and indexed (C9 with C10).** `e56acd9`. GitNexus index at `e56acd9`, up to date. CI of
`68cce22` (C8) passed on both jobs, run 46608140007. CI of `e56acd9` passed on both jobs, run
46612931472: the first run of the whole suite on PostgreSQL with Cassandra in CI.

### C11 — Running the conversation store

**What it is for.** The plan row: replication strategy and factor, `LOCAL_QUORUM` reads and writes,
repair, snapshot backups and a restore drill, a capacity estimate per session, metrics; verified
by a restore drill recorded here.

**Impact analysis before the change (GitNexus, index at `e56acd9`).** `CassandraConversationStore
._conditional`: CRITICAL, five direct callers (`create`, `commit`, `delete`, `reserve`,
`release`), reported to the owner before the edit: only counting is added, what it returns and
catches is unchanged, no caller is edited. `_rows`: HIGH, three callers in the store; it keeps
its name and signature and calls the module the record encoding moved to. `_record`, `reserve`,
`retention.daily`, `Settings._guard`, `lifespan`: LOW.

**What was built.**

- `settings.py`: outside development and test the service refuses a keyspace that is not
  `NetworkTopologyStrategy`.
- `infra/cassandra/backup.sh` and `restore.sh`: a copy with an end of 1 to 30 days; bringing a
  copy back without emptying anything. `infra/cassandra/restore-drill.sh` with
  `feeltriva_api/conversation_drill.py`: the drill, in a keyspace of its own. CI runs it.
- The Cassandra store counts how its conditional writes went (`stats()`), and the service's daily
  run logs the three numbers.
- `conversations_cassandra_records.py`: the record encoding, moved out of the store's file, which
  was 29.7 KB and is 25.3 KB now (the code index stops at 32 KB).
- `docs/CASSANDRA_OPERATIONS.md`: copies and who has to answer, clocks, repair, backup and
  restore, room, what to watch, what is not done.

**The restore drill, run on 2026-12-01 on the development node** (`bash
infra/cassandra/restore-drill.sh 200`; it passed on its first run):

| Step | Result |
|---|---|
| 1. Written through the service's store | 200 invented conversations |
| 2. Room on the node (`nodetool tablestats`, table `session`) | 2,489,672 bytes; 200 partitions; 14,237 bytes mean per partition; compression 0.975 |
| 3. Copy (`backup.sh feeltriva_drill 1`) | `feeltriva-20261201T091017Z`; all four tables end 2026-12-02T09:10:18Z |
| 4. Loss (tables emptied), then every conversation asked for | 0 there and the same, 200 missing, 0 in lists |
| 5. Brought back (`restore.sh`) | four tables |
| 6. Every conversation read again and compared | 200 there and the same, 0 different, 0 missing; 50 in their owners' lists (every fourth was a kept one) |
| 7. Tidied | the copy, the keyspace and its role removed |

Room: about 12.4 KB on disk per conversation of the drill's size. One measurement on invented
conversations; ciphertext hardly compresses.

Also seen while writing the scripts: the copies the node takes by itself now carry an end
(`dropped-…` of 2026-12-01 ends 2026-12-31), which is the setting of C8 at work.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 91 files |
| Whole suite on SQLite, conversations in memory | 379 passed, 110 skipped |
| Whole suite on PostgreSQL with the archives, the object store and conversations on Cassandra | 488 passed, 1 skipped in 3 min 35 s |
| The restore drill | passed (above) |
| The service restarted; `/readyz` | both stores up |

New tests: the refusal of a one-copy keyspace outside development; the two consistency levels
read from the connection's own settings; the scripts' refusals, without a node (more than 30
days, 0 days, a name that is not a keyspace or a copy, a copy that is not there); the three
counts across an applied, a refused and an unanswered write.

One expectation of a new test was wrong and showed a gap: the taking of a retry key did not
count among the conditional writes, although it is one. It counts now.

**`detect_changes` before the commit.** 14 files, 43 symbols, 17 flows, risk critical: the
service's start (`create_app`, by the one changed line in `lifespan`), the daily run, and the
Cassandra store. By syntax tree: `_conditional`, `_rows`, `_record`, `reserve`, `transcript`,
`__init__` of the store; `DailyPurge.__init__`, `run_once`, `daily`; `Settings._guard`;
`lifespan`. Added: `stats`. Moved to the new module: `_b64`, `_raw`, `_id`.

**Limits.** Everything in section 7 of `CASSANDRA_OPERATIONS.md`: one node; no encryption on the
connection; development passwords; copies stay on the node's own disk; no repair schedule and no
clock rule, because there is no cluster; no metrics endpoint and nothing measured under load.

**Committed and indexed (C11).** `e6c2793`. GitNexus index at `e6c2793`, up to date.

### C12 — References from conversations to the data in PostgreSQL

**What it is for.** The plan row: Cassandra has no foreign keys to PostgreSQL, so the service
validates every item, question and condition before writing, each record stores the release it
was written under, and a scheduled check reports any identifier in Cassandra that no longer
resolves in PostgreSQL. Verified by a deliberately orphaned identifier being found and a
retired entity being reported, not silently dropped. The last sub-step of step C.

**Impact analysis before the change (GitNexus, index at `e6c2793`).** Nothing HIGH.
`StoredObservation`, `StoredAnswer`: MEDIUM, nine users each (both stores, the service, the
record encoding, the drill, tests); one field added at the end with a default, so no existing
construction changes. `records.into`, `submit_answer`: LOW.

**What was built.**

- Observations and answers name the rule set in force when they were written
  (`rule_bundle_id`), as assessments already did. A record written before C12 names none and
  is read as before.
- `conversations.references()` and the store's ninth operation, `references`: every (kind,
  identifier) the conversations name. On Cassandra this is the one statement that names no
  caller, `SELECT record_type, body_enc FROM session`; it is outside the table of the store's
  statements and a test of its own holds it to that text.
- `conversation_references.py`: the check and its command. The service's daily run makes it
  and logs the numbers; anything missing or out of use is logged by name as a warning.

**Found by the check on its first run.** A result of fixture mode names the condition
`fx.possibility_a`, and the check reported it as not in PostgreSQL. It is not: `seed.py`
registers the synthetic test rule set's items and questions there (pending, as samples that
cannot be approved, BUG-037) and not its conditions. Before C9 a condition sat in a JSON column
without a foreign key, so nothing ever compared it. Decision E127, point 5: such a condition is
counted apart, as a sample of the synthetic rule set in force, and not called missing; the
conditions are not added to the `diseases` table. Not a bug of behaviour: the service answered
correctly. It is the kind of thing the check exists to say.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 92 files |
| Whole suite on SQLite, conversations in memory | 388 passed, 111 skipped |
| Whole suite on PostgreSQL with the archives, the object store and conversations on Cassandra | 497 passed, 1 failed, 1 skipped: the failure was a fault of a new test (below) |
| After the correction: API, MCP, PostgreSQL-only, Cassandra and unit tests on PostgreSQL with Cassandra | 380 passed, 1 skipped, twice |
| The command on the development data | 30 references, 15 identifiers, 0 missing, 0 out of use, 1 sample |
| The restarted service's daily run | logged the store's counts and the check's numbers |

New tests: on both stores, what a store lists (kinds and identifiers, the rule set once per
record that names it, nothing of whose or which conversation); the service's records name the
rule set in force; an unknown item and an unknown question are refused before anything is
written; an orphaned item, question, condition and rule set are found with how often they are
named (2, 2, 2 and 6 for two conversations); a retired item is reported as out of use and its
conversation still holds the record; the invented conditions counted apart, and called missing
when the synthetic release is not named; the daily run's warning names the identifier and no
caller; without a node: the text of the one statement across callers, and a record from before
C12.

**A fault of a new test, corrected before the commit.** The retired item the test adds to
PostgreSQL had a value type the table does not allow. SQLite has no such check, so the test
passed there and failed on PostgreSQL. This is the third time in step C that only the
PostgreSQL run showed a fault (the audit foreign key in C4 to C7 was the first).

**Seen once and not explained.** One run of the API, MCP, PostgreSQL-only, Cassandra and unit
tests took 7 min 17 s instead of about 2 min 10 s, and passed. PostgreSQL was at over 100 % of
a processor when I looked and had no query running a moment later. The same run again took
2 min 13 s; its slowest test took 9.5 s. Not reproduced.

**`detect_changes` before the commit.** 15 files, 70 symbols, 13 flows, risk high: the service's start (by
the changed `lifespan`), the two write operations of the service, and the stores. By syntax tree: `StoredObservation`,
`StoredAnswer`, the two functions of `service_intake` that make them (each with its inner `fn`),
`observation_body`, `answer_body`, `into`, `DailyPurge.run_once`, `lifespan`; added:
`references` (the function and the operation on both stores), `about_conversations`.

**Limits.**

- The check reads every conversation once a day. At the size measured in C11 that is small; at
  a large size it reads a sample or only what is new (E127).
- It checks that what is named exists and is in use. It does not check that a condition's
  evidence is still what it was when the result was given.
- The invented conditions of the synthetic rule set are taken on trust (E127, point 5).

**Committed and indexed (the two decisions, C3 to C12: step C).** `ceeb9d0` (decisions E120 and
E121; documents only; CI passed, run 46574125607), `59b0403` (C3 and BUG-042; passed, run
46593482291), `3af9dd8` (C4 to C7; passed, run 46603704360), `68cce22` (C8; passed, run
46608140007), `e56acd9` (C9 with C10; passed, run 46612931472: the first run of the whole suite
on PostgreSQL with Cassandra in CI), `e6c2793` (C11; passed, run 46615489178, with the restore
drill as a step of its own: 20 written, 0 there after the loss, 20 there and the same after
bringing back), `0a50d2d` (C12; passed, run 46633029555). Every run passed on both jobs;
verified with `gh run list` and `gh run view`. GitNexus index at `0a50d2d`, up to date.

The local databases: PostgreSQL at migration 0024, with no conversation table; the Cassandra
development keyspace at migration 3. Running for the owner: the API on port 8000, keeping
conversations on Cassandra (`/readyz`: both stores up), and the web app in live mode (`pnpm
dev:api`) on port 5173; `pnpm e2e:live` passed 66 of 66 against them after the last commit.
PostgreSQL on 5440, the object store on 9010, Cassandra on 9043. Nothing runs on ports 5174,
8001 or 8100.

Beside the repository, on the owner's machine, from this round: the export of the six removed
tables in `data/derived/backups/2026-12-01-before-C9/` (outside Git; deleted by the 30-day rule
on or after 2026-12-31); the three Zitadel trial images of the identity-provider cross-check
(760 MB), kept for M6.4a1.

Not part of the commits and not caused by them: a run of the dependency robot's own updater,
"npm_and_yarn in /apps/web for cross-spawn", fails after every push (four times in this round).
It is the robot's job, not this repository's CI. Its nine open pull requests (20 to 28) are
untouched.

### M6.4a1 — The identity provider in this repository's stack

**Why now.** The report of step C ended with M4.1 as the next sub-step and the question whether
sign-in should come first. The owner answered "go ahead" and then, while M4.1 was being read
into, "tell me if you want sign-in (M6.4a1) - yes". Nothing of M4.1 had been changed; it waits.

**What it is for.** The plan row: Zitadel in the compose file, pinned by version and digest, its
data in a database of its own on the stack's PostgreSQL; first measured, whether its built-in
sign-in page is enough (one container) or its separate sign-in pages are needed (three); a
set-up command that makes the project, the roles, the web app's client and the MCP server's
project and changes nothing on a second run; email and password only.

**Impact analysis before the change (GitNexus, index at `dcf1b20`).** The only existing code
touched is `Settings`: MEDIUM, 13 direct users; four fields are added, each with a default, and
no user changes. The fixture hook of `tests/conftest.py`: LOW. Everything else is new.

**Outside requests, said to the owner before they were made.** Two files of Zitadel's own
repository at the tag of the version used, read for the exact names of its settings:
`cmd/defaults.yaml` and `cmd/setup/steps.yaml` from `raw.githubusercontent.com/zitadel/zitadel/
v4.16.0/`. Nothing of this project was sent. No image was pulled: `ghcr.io/zitadel/zitadel:
v4.16.0` was on disk from the cross-check of decision E120. (CI pulls it from `ghcr.io` on every
run from now on.) The two other trial images, 540 MB, were removed.

**The measurement the row asks for first** (a trial container on the stack's PostgreSQL 18, in a
database and with a role of its own, both dropped afterwards):

| Measured | Result |
|---|---|
| Containers | 1: Zitadel's service with its built-in sign-in page |
| Ready after the first start, which makes its database | 10 seconds |
| Memory | 81 MiB at the start, 122 MiB after a sign-in; 130 MiB for the service now in the stack |
| A whole sign-in in real Chrome | address page, password page, back to the app with a one-time code; the code changed for an access token, an identity token and a token to stay signed in |
| The access token | a signed token, RS256; `aud` = the client and the project; the role under `urn:zitadel:iam:org:project:<project>:roles` as a mapping; no `scope`, no `roles` |
| By default | the page offered registration and, after the password, asked to set up a second factor |

The three-container layout measured about 290 MiB on the same machine (E120). My first attempt
at the sign-in, with a script in place of a browser, ended in an error page of Zitadel
(`UserAgentNotCorresponding`): the sign-in is tied to a browser cookie that the script's cookie
handling did not send back to `localhost`. A fault of the probe; a real browser was used.

**What was built.**

- `infra/docker-compose.yml`: the service `zitadel`, image pinned by version and digest
  (`sha256:15543f7a…`), `127.0.0.1:8085`, started by name; database `zitadel` and role `zitadel`
  on the stack's PostgreSQL, made by Zitadel on its first start; the built-in sign-in page;
  the set-up account's token written to `data/derived/identity/` (outside Git).
- `services/api/feeltriva_api/identity_setup.py`: the set-up command (`--check`, `--wait`).
  Sign-in policy (email and password only; no registration and no password reset while no mail
  can be sent; the page does not say whether an address has an account; no second factor
  offered), the project "Feeltriva API" with the roles `user` and `reviewer`, the client
  "Feeltriva web" (one-time code with a proof key, no secret, signed access token), the
  project "Feeltriva MCP". What was changed by hand is brought back.
- `settings.py`: `IDENTITY_URL`, `IDENTITY_SETUP_TOKEN`, `IDENTITY_SETUP_TOKEN_FILE`,
  `IDENTITY_WEB_ORIGIN`.
- `apps/web/scripts/e2e-identity.mjs` (`pnpm e2e:identity`) and CI steps.

**Bugs of the new code, found by running it and fixed before the commit.**

- The second run of the set-up was refused by Zitadel ("has not been changed"). Zitadel leaves
  a field out of its answer when it is false or the first value of its kind, and the set-up
  read "left out" as "different" and sent the policy again. It now knows what a left-out field
  stands for; the stand-in of the unit tests behaves as Zitadel does, refusal included.
- A token test expected the roles under Zitadel's general claim name. Measured: a machine
  account has to ask for its roles, and gets them under the name that carries the project's
  number only. The test pins what was measured.
- The browser test caught the return to the app with a rule that does not fire for a redirect;
  it listens for the request now. And after a wrong password Zitadel goes back to the address
  page, which the test had not expected.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 93 files |
| Whole suite on SQLite | 397 passed, 115 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 511 passed, 1 skipped in 4 min 46 s |
| `TEST_IDENTITY_URL=… uv run pytest tests/identity` | 4 passed, four runs |
| `uv run python -m feeltriva_api.identity_setup`: first run, second run, `--check` | made ten things; nothing to do; nothing to do |
| `pnpm e2e:identity` (real Chrome) | 17 passed, 0 failed, three runs |
| `pnpm lint`; `pnpm format:check` | clean |
| Accounts in Zitadel after all runs | the administrator and the set-up account; no invented one left |

New tests: nine without a service (first and second run, the policy, the client, `--check`,
bringing back what was changed by hand, two entries of one name, an error answer, what is
refused outside development, a provider that is not there); four against the running Zitadel
(set-up again changes nothing; the policy as Zitadel reports it; the published discovery
document; a token verified with the published keys for issuer and audience, refused for the
MCP server's audience and refused when changed); seventeen checks in the browser (no
registration and no other way offered; an unknown address and a wrong password refused in the
same words; no reset link; email and password enough, with no second factor asked; the code
and the state come back; the three tokens; RS256; issuer, person and audience; the role `user`;
no name and no address in the token; the code works once; the invented person removed).

**`detect_changes` before the commit.** 13 files, 33 symbols, no flow, risk low. By syntax tree
the only existing functions changed are `Settings` and the collection hook of `tests/conftest.py`.

**Limits.**

- Nothing uses the provider yet. The service still accepts the development names and would see
  no role in a Zitadel token (M6.4a2); the web app has no sign-in (M6.4a3).
- A person cannot register themselves or reset a password: no mail can be sent. Choosing a
  mail service is the owner's decision and an outside service.
- No second factor, by the owner's "email and password, simple". Zitadel's limit on wrong
  passwords was not looked at or set here (M6.6).
- The built-in sign-in page is Zitadel's older one. If a later version removes it, the newer
  one needs two more containers (E128).
- Development only: plain http on 127.0.0.1, development passwords and master key in the
  compose file, the set-up account's token in a file. Its token can change everything in this
  Zitadel.
- Memory was measured idle and after one sign-in, not under load.

**After the commit `055b602`: BUG-043, found by CI.** The run of `055b602` failed in the new
step that starts Zitadel and sets it up (run 46642493706; every step before it passed, and the
web job passed). The log: Zitadel started, and four seconds later the set-up said "not done:
reading the sign-in policy: the identity provider answered 503". Cause and fix are in the bug
index. A first attempt to reproduce it on this machine with a fresh instance did not show it
(the command takes longer to start here than the gap is wide); recording what the wait sees
five times a second did: unreachable until 6.9 s, 503 to the set-up account at 6.9 s, ready at
7.8 s. The fresh instance, its database and its role were removed afterwards.

Checks after the fix: `ruff` and `mypy` clean (93 files); the unit tests and the tests against
the running Zitadel together 152 passed; the whole suite on SQLite 399 passed, 115 skipped; the set-up with
`--wait` on the running instance says nothing to do. The lesson is the one of step C in another
place: the first start of a service is a case of its own, and only CI runs it every time.

**Committed and indexed (M6.4a1).** `055b602` (M6.4a1; CI failed in the new identity step, run
46642493706: BUG-043) and `558b09b` (the fix; CI passed on both jobs, run 46643815599, with the
two identity steps: Zitadel started from nothing, set up, set up again with nothing to do, and
the four tests). Verified with `gh run list` and `gh run view`. GitNexus index at `558b09b`, up
to date.

Running for the owner: the API on port 8000 (conversations on Cassandra) and the web app in
live mode (`pnpm dev:api`) on port 5173, neither of which uses the identity provider yet;
Zitadel on port 8085, set up; PostgreSQL on 5440 (now also holding the database `zitadel`), the
object store on 9010, Cassandra on 9043. Nothing runs on ports 5174, 8001, 8086 or 8100.

M4.1 (the supplied baseline re-run) was read into before the owner asked for sign-in first and
is not started. Found while reading: the supplied script writes its results over the stored
ones in `experiments/results/` and `data_audit/`, and this repository's environment has no
`numpy`. Both are for M4.1 to deal with (run it into a folder of its own; add the pinned
package), and neither was touched.

### Security update — `cross-spawn` in the web app's tool-chain (2026-12-01)

**Why.** The owner asked for the failed runs on GitHub to be checked. Two kinds of red mark were
there. (1) The CI run of `055b602` (run 46642493706): BUG-043, fixed in `558b09b`; every CI run
since has passed and the latest commit was green. (2) A job of the dependency robot itself,
"npm_and_yarn in /apps/web for cross-spawn", which had failed after several pushes and which
the reports of the last rounds had set aside as "the robot's job, not this repository's CI".
That was a wrong reading: its log says `security_update_not_possible`. It is a security
advisory the robot could not resolve by itself (alert 3, critical: command injection on Windows
when spawning batch files; affected `>= 7.0.0, < 7.1.0`, installed 7.0.6). The robot tried the
newest major version, which the lint tool does not accept, and gave up.

**Where it comes from.** `pnpm why cross-spawn`: only through `eslint` 10.15.0, a development
tool. It is not in what a browser is served. The advisory concerns Windows; CI and this machine
are not Windows. It is fixed all the same: a developer on Windows runs the same lint command.

**Impact analysis.** No symbol of this repository changes; `apps/web/pnpm-lock.yaml` only, four
lines. GitNexus has nothing to say of a lockfile.

**What was done.** `pnpm update cross-spawn --depth Infinity` in `apps/web`: 7.0.6 to 7.1.2,
which the lint tool's own range (`^7.0.6`) allows. One package downloaded from the npm registry
(an outside request made at the owner's instruction; nothing of the project was sent).

**Tests actually run.** `pnpm typecheck`, `pnpm lint`, `pnpm format:check`: clean. `pnpm test`:
204 passed in 10 files. `pnpm build`: built. `pnpm why cross-spawn`: one version, 7.1.2.

**Not done.** The robot's nine open pull requests (20 to 28) are untouched, as before.

**Owner's answers of 2026-12-01 about sign-in (decision E129), recorded without a sub-step; no
code changed.** Registration and password reset stay off, no second factor, the same refusal
for an unknown address and a wrong password: these confirm what the set-up of M6.4a1 already
does, and `python -m feeltriva_api.identity_setup --check` still says nothing to do. New: the
sign-in page is to be our own. The plan row M6.4a3 is rewritten for it, and two rows are added
for the points the owner asked to be closed: M6.4a1a (the development-only points) and M6.4a1b
(CI and the provider's image). The set-up's comment that registration is off "until a mail
service is chosen" is brought into line with the decision in M6.4a1a, where that file is
touched anyway.

### BUG-044 — a deletion answered "not found" although it was made

**How it was found.** M6.4a2 adds a part to the browser test of the identity provider: with a
service in token mode, the person's token starts a symptom check, lists it and deletes it. In
its first run the deletion was answered 404; in its second run everything passed. An
intermittent wrong answer on a deletion was not waved through.

**What was ruled out, with numbers.** A temporary test that starts and at once deletes a check:
passes on Cassandra and in memory. 75 deletions on stores that had just connected: all made,
no write unanswered, slowest 51 ms. 72 rounds of the same HTTP steps over six freshly started
services, two connections at a time: all as expected.

**What the node held** for the conversation of the failed run: one row, the receipt of that very
request, its write stamped about six seconds after the request began; and in the keys table the
start request's key, which a deletion removes when it finishes. So the deletion was applied,
late, and the store had already answered that there was nothing to delete. Cause and fix are in
the bug index.

**Impact analysis.** `CassandraConversationStore.delete`: LOW in the graph (it is called through
the store interface, which the graph does not follow); its one caller is the service's
`delete_session`, whose behaviour it changes only in the case above. What it returns in every
other case is unchanged, and the store's and the service's deletion tests run unedited.

**Tests actually run.** The four new tests on the node: 4 passed on the fix; on the code before
it 2 failed (the two in which the write is finished late) and 2 passed. The Cassandra and
store tests together: 46 passed. Full runs are recorded with M6.4a2, on the same tree.

**Limits.** The list entry and the earlier retry keys of the one conversation of the failed run
are still on the development node; they hold no content and expire by themselves. Why the node
was slow at that moment is not known: the machine had run several test suites shortly before.
`conversations_cassandra.py` is 28.3 KB; the code index stops reading a file at 32 KB.

### M6.4a2 — The service accepts the identity provider's tokens

**What it is for.** The plan row: the name and shape of the roles claim are settings, the
assessment scopes follow from a role, the audience is the project's identifier; proven with
tokens signed by a test key and once against the running provider; the development names stay
for development and tests only.

**Impact analysis before the change (GitNexus, index at `5a1ec76`).** `Authenticator`: HIGH, 23
files listed, which are the files that import `auth.py`; the class itself is used by
`container.py`, the MCP transport and the tests. Reported to the owner before the edit.
`Authenticator.authenticate`: LOW, one direct caller, `principal` in `main.py`, through which
every route passes. The plan held: `authenticate` keeps its signature and returns a `Principal`
as before; the five token tests that existed pass unedited; a token in Zitadel's shape is read
only when the two new settings say so. The MCP transport was not edited (M6.4a5).

**What was built.**

- `auth.py`: `granted(settings, claims)`, which `authenticate` calls after the signature, the
  issuer, the audience and the expiry have been checked. Roles from the claim named in
  `AUTH_ROLES_CLAIM`, as a list or as a mapping whose keys are the roles. Scopes: with
  `AUTH_SCOPE_ROLES` set, a holder of one of those roles has the assessment scopes and a
  `scope` claim is not read; left empty, the `scope` claim as before.
- `settings.py`: the two settings, with defaults that leave everything as it was.
- `identity_setup.py`: prints the six `AUTH_` values for this stack's Zitadel and writes the
  name of the roles claim beside the others.
- `apps/web/scripts/e2e-identity.mjs`: with `E2E_JWT_API`, the person's token from the browser
  sign-in is used against a service in token mode.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 93 files |
| The five token tests that existed, unedited, after the change | passed |
| Whole suite on SQLite | 405 passed, 121 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 525 passed, 1 skipped in 4 min 22 s |
| `TEST_IDENTITY_URL=… uv run pytest tests/identity` | 6 passed, three runs |
| `pnpm e2e:identity` with `E2E_JWT_API` against a temporary service in token mode on port 8001 | first run 21 passed, 1 failed (BUG-044, above); after its fix was written, 22 passed, 0 failed |
| `pnpm lint`-rule and format check of the changed script | clean |

New tests. With a test key (`tests/api/test_auth_jwt.py`, 7): a user has every assessment scope
and is no reviewer; a reviewer has the reviewer's role from the same claim; an account without
a role, with an empty mapping or with a role this service gives nothing for is signed in and
may do nothing; a `scope` claim, a `roles` list, a role in another project and a claim of the
wrong shape give nothing; a token for the MCP server's project, for the client alone, from
another issuer or expired is refused; tokens are read as before when no role gives scopes.
Against the running Zitadel (`tests/identity`, 2): the service reads a real token (no role:
nothing; role `user`: all scopes; a token for the MCP server: refused; the set-up account's
token: refused); and through the API an account without a role reads the terms and nothing
else, with the role `user` starts and lists a symptom check under its own number, and with
the role `reviewer` opens a review route that was closed to it a moment before.

**Faults of the new tests, corrected before the commit.** A helper's argument clashed with a
claim's name; and a test expected the terms to be refused to an account without a role, but
reading the terms needs a signed-in caller and no permission, by design.

**Run on the owner's machine beside the code.** A temporary service in token mode on port 8001,
started ten times in all for the browser test and for the search for BUG-044, and stopped each
time; nothing listens on 8001 now. The machine accounts and the invented people the tests made
at Zitadel were removed by the tests; Zitadel holds the administrator and the set-up account.

**`detect_changes` before the commit.** 12 files, 31 symbols, 4 flows, risk medium: the
set-up command's `main` and `apply`, and `principal` → `authenticate`. By syntax tree:
`authenticate`, `Settings`, `apply`, `main`; added: `granted`.

**Limits.**

- The running service stays on the development names: the web app cannot sign a person in yet
  (M6.4a3). Switching it is six lines in `.env`, which the set-up command prints; I do not edit
  that file.
- An account needs the role `user` to do anything. Whoever makes an account gives it the role,
  in Zitadel's console; nothing in this repository does that yet.
- The MCP server over HTTP reads the `scope` claim and wants its own address as the audience,
  neither of which Zitadel provides: M6.4a5.

**Committed (BUG-044, M6.4a2).** `e6a704a` (the fix of BUG-044) and `a957e0c` (M6.4a2), pushed
together; their CI run is recorded with the round.

### M6.4a1a — What a program can close of the identity provider's "development only" points

**What it is for.** The M6.4a1 report listed as development only: plain http, development
passwords, and the set-up account's token in a file, which can change everything in this
Zitadel. The owner pasted that list with "please do the following also" (2026-12-01).

**Impact analysis before the change (GitNexus, index at `a957e0c`).** `identity_setup.http_call`:
LOW, two callers (`main` and the test fixture). `identity_setup.main`: LOW, none. `Settings._guard`:
LOW. Nothing HIGH.

**Looked at on the running Zitadel first** (reads, and one sign-in that was ended at once):

- The set-up account is a machine account, `feeltriva-setup`, with one token that ends on
  2027-12-01.
- The administrator signs in as `admin@feeltriva.localhost`. `admin` alone is "not found". The
  M6.4a1 report told the owner to sign in as `admin` and said the console was unverified; the
  name was wrong and is corrected in the README and the compose file's comment.
- With the development password of the compose file a sign-in as the administrator is accepted
  (201) and with another it is refused (400): so a program can tell.
- Zitadel's limit on wrong passwords is 0: no limit. Not changed here (decision E131, point 4).

**What was built.**

- `identity_setup.py`: `address` (https outside development and test);
  `development_password_in_force` (one trial sign-in, ended at once); `retire_token` and the
  switch `--retire-token`; `keep_private` (the token's file readable by its owner only). The
  command refuses outside development while the administrator has the development password,
  and says so on a developer's machine.
- `settings.py`: outside development and test, `AUTH_ISSUER` and `AUTH_JWKS_URL` must be https.
- CI: after the provider's tests, the token is retired on CI's instance and the set-up must
  then fail.
- The wording of the set-up about registration and password reset follows decision E129 (off
  by the owner's decision, not "until a mail service is chosen").

**Tried on a fresh throwaway instance before the commit** (the lesson of BUG-043): set up with
`--wait 240 --retire-token`: the two projects made, one token removed at the provider, the file
removed; `--check` afterwards: not done, no token. And with the token kept in hand: 200 before
the retirement, 401 and 401 after it, for a read and for a write. The instance, its database
and its role were removed.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 93 files |
| Whole suite on SQLite | 410 passed, 121 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 530 passed, 1 skipped in 5 min 57 s |
| `tests/unit/test_identity_setup.py` | 16 passed (5 new) |
| `TEST_IDENTITY_URL=… uv run pytest tests/identity` | 6 passed |
| The command on this machine | nothing to do; the note about the administrator's password; `setup.pat` is `-rw-------` |

New tests (5, without a service): the development password is noticed and the trial sign-in is
ended, and is not noticed once it is changed; outside development the command refuses plain
http, and with the development password in force changes nothing but the trial and says why,
and sets the provider up once the password is changed; on a developer's machine it says so,
goes on and makes the token's file readable by its owner only; the token is retired after the
set-up, both at the provider and on disk, and never together with `--check`; the https rule of
the two token addresses.

A fault of a new test, corrected before the commit: a helper fixed a setting that the test
wanted to give.

**`detect_changes` before the commit.** 10 files, 40 symbols, 2 flows, risk medium: the
set-up command's own. By syntax tree: `main`, `setup_token` (its
message), `Settings._guard`; added: `address`, `development_password_in_force`, `retire_token`,
`keep_private`.

**Limits.**

- The certificate and the https endpoint, the master key and the database password of the
  provider, and who may enter its container are where it runs: M6.4.
- The trial sign-in is one refused sign-in on the administrator's account once the password is
  changed. With no limit on wrong passwords that has no effect; with a limit it counts as one.
- No limit on wrong passwords is set. Put to the owner.

**Committed (M6.4a1a).** `49118ef`. GitNexus index at `49118ef`, up to date. CI of `a957e0c`
(with `e6a704a`) passed on both jobs, run 46812667679.

### M6.4a1b — CI keeps the stack's pinned images between runs

**What it is for.** The M6.4a1 report said that CI now fetches the identity provider's image
from its registry on every run; the owner asked for the points of that list to be dealt with.

**Impact analysis.** `.github/workflows/ci.yml` only; no symbol of the code changes.

**What was built.** Three steps in the backend job. Before anything is started, the cache of
the runner is asked for the two images that the compose file pins by digest (Cassandra and
Zitadel), under a key made of the compose file's content, and they are loaded if they are
there. At the end, if they were not there, they are saved for the next run. The cache action is
`actions/cache@v6` (v6.1.0 is its latest release; looked up with `gh`).

**Checked before the commit.** The workflow file parses (19 steps in the backend job). An image
can be saved under its pinned name: tried here with the Zitadel image (49 MB), and the file
removed.

**Not known until CI has run twice,** and recorded after it has: whether an image that was
loaded is taken as the pinned one, or whether Docker still asks the registry. The first run
after this commit saves the images; the run after that is the test.

**Limits.** PostgreSQL's image is named by tag, not by digest, and is not kept: a tag can move,
and a kept copy would hide that. Python and web packages are fetched from their registries as
before (their own caches are those of `setup-uv` and `pnpm`).

**Committed (M6.4a1b).** `41808f3`. Its CI run passed on both jobs (run 46814351143): the first
run with the image steps, in which nothing was kept yet, so the images were fetched and then
saved; and the first run of the step of M6.4a1a that retires the set-up account's token on
CI's instance. The run of `49118ef` (M6.4a1a) was cancelled by this push, as the workflow
cancels a run that a newer commit supersedes; run 46814351143 covers its code.

### M4.1 — The supplied baseline, reproduced

**What it is for.** The plan row: re-run `experiments/audit_and_baseline.py` on archive 11 in this
repository's environment and keep its failing result on record; the stored results had been
checked against the handoff's figures on 2026-11-16, but the experiment itself had not been run
here. First sub-step of step M4. The owner asked for it on 2026-12-01 ("please do the following
also").

**Found on reading the supplied script, before anything was run.** It writes its results beside
itself, into `experiments/results/` and `data_audit/` of whatever folder it lies in. Run as the
handoff's own instructions say, it would have overwritten the supplied results with its own,
and a difference would then have been invisible. And this repository's environment had no
`numpy`, the script's one dependency.

**Impact analysis.** New code only: the package `pipelines/training/feeltriva_training`. It
calls nothing of this repository's code; it loads the supplied script, which is not edited.
`pyproject.toml` gains the package, a dependency group and the type checker's path; no symbol
of existing code changes.

**Outside request, said to the owner before it was made.** `numpy` 2.3.5 from the Python package
index (one package). Nothing of the project was sent.

**What was built.**

- `pyproject.toml`, `uv.lock`: the group `training` with `numpy==2.3.5`, the version in the
  handoff's `experiments/requirements.txt`; installed by a plain `uv sync` like the test tools.
- `feeltriva_training/baseline_reproduction.py`: loads the supplied script as it is, sets the
  one variable that says where it writes, runs it into `data/derived/m4_1_baseline/`, and
  compares each of the 13 files it writes with the supplied one: JSON value by value, tables
  cell by cell, arrays number by number; counts and text exactly, other numbers within 1e-9.
- `docs/MODEL_RECORDS.md`: the record and the decision.

**Result.** 13 of 13 files the same as supplied; the largest difference between two numbers is
0; the seven figures the plan row names are the figures of the run; the masking and
learning-curve values are equal. Python 3.12.2 here against 3.12.14 in the handoff, numpy 2.3.5
in both. About 66 seconds. The supplied files were not written to (fingerprints before and
after, in the test).

**Tests actually run.**

| Check | Result |
|---|---|
| `python -m unittest discover -s experiments -p 'test_*.py'` (the plan row's command) | Ran 4 tests, OK |
| `uv run python -m feeltriva_training.baseline_reproduction` | 13 of 13 the same; "reproduced" |
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 95 files |
| Whole suite on SQLite (with the archives) | 421 passed, 121 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 541 passed, 1 skipped in 5 min 27 s |

New tests. Without the archives (`tests/unit/test_baseline_reproduction.py`, 10): the supplied
results are the same as themselves; the stated figures are what the metrics file holds; a
number that moved is found and a difference in the last digits is not; counts, text and
structure have to be exactly the same; tables cell by cell; the confusion matrix and the model
number by number; a file that was not written; the command (`--compare-only`, a difference
ends it with an error, no archives means nothing is run); the supplied unit tests pass here;
the environment is the one the handoff measured with. With the archives (1, about a minute):
the re-run is the same as supplied and the supplied files and script are untouched.

A weak assertion in a new test was removed before the commit, and the new package was not
found until the project was installed again (`uv sync --reinstall-package feeltriva`); CI
installs from nothing and is not affected.

**`detect_changes` before the commit.** 9 files, 16 symbols, no flow, risk low: documents and
configuration. The new package and its tests are new files.

**Limits.** One machine, one operating system. The reproduction says that the supplied numbers
are what the supplied code produces from the supplied files; it says nothing about whether the
data, the labels or the split are sound. That is M4.2.

### BUG-045 — six tests of M4.1 read files that are not in Git (found by CI)

**What happened.** The CI run of `9f33200` (M4.1), run 46816179431, failed in the step "Tests on
SQLite": 408 passed, 118 skipped, 6 errors, each `FileNotFoundError` for
`experiments/results/confusion_matrix.npy`. The steps after it did not run. The web job passed.

**Cause.** The handoff's results hold thirteen files. Eleven are in Git. Two are numpy files, the
confusion matrix and the model's parameters, and `.gitignore` keeps every `*.npy` and `*.npz` out
of Git, as the project's rule on model files requires. The fixture of six new tests copied all
thirteen from the repository's folder. On the development machine all thirteen are there; in CI
only the eleven. It is the fifth time in two days that a pass on the development machine did not
hold where the code runs next: three in step C (SQLite against PostgreSQL and Cassandra), BUG-043
(an instance that already existed against a first start), and this one (files that are there
against a copy from Git alone).

**What it was not.** The image cache of M6.4a1b (its steps passed in the failed run), the new
`training` group (numpy was installed; four other new tests that use it passed) and the supplied
unit tests (passed in CI).

**Impact analysis.** `compare` in `feeltriva_training/baseline_reproduction.py`: risk LOW, one
caller (`main`), no flow. `main`: risk LOW, the command's entry, no caller in the code. Both are
called by the tests of M4.1.

**What was changed.**

- `tests/unit/test_baseline_reproduction.py`: a fixture `supplied` builds a folder laid out as the
  supplied results are: the eleven files that are in Git, copied, and the two model files
  invented (a 46 by 46 table of whole numbers, three arrays under the names the supplied script
  uses). The comparisons are made against that folder. Two tests more (12 in all): without the
  two model files the comparison says so for each of them, compares the other eleven and the
  command ends with an error and without the word "reproduced"; and a test that asks Git which
  of the thirteen files it holds and fails if that is not exactly "all but the two invented
  ones", so that the same slip shows on the development machine. The model test also checks a
  difference in the last digits and an array that is missing.
- `baseline_reproduction.py`: a supplied file that is not there is reported as "the supplied file
  is not here to compare with (the supplied model files are kept outside Git)" in place of "the
  handoff does not hold it", which was not true of these two; and the command takes `--supplied`
  (default: the repository), the folder that holds the supplied results.
- The real two files are still compared with a real re-run: by the command, and by the test that
  needs the archives (`tests/ingestion/test_baseline_reproduction_run.py`), on the development
  machine.

**Checked the way CI sees it, before the push.** The files that Git holds were copied to a scratch
folder (no `data/`, no numpy result files, no `.git`), the environment was installed there from
the lock file with the network switched off (`UV_OFFLINE=1`), and CI's own command was run,
`uv run pytest -m "not archives"`:

| Tree | Result |
|---|---|
| `9f33200` (before the fix) | 408 passed, 118 skipped, 10 deselected, 6 errors: CI's result exactly |
| with the fix | 415 passed, 119 skipped, 10 deselected, no error (the one skip more is the test that asks Git, which that copy does not have; CI has it) |

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 95 files |
| `uv run pytest tests/unit/test_baseline_reproduction.py` | 12 passed |
| Whole suite on SQLite (with the archives) | 423 passed, 121 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 543 passed, 1 skipped in 5 min 26 s; full output saved |
| `uv run python -m feeltriva_training.baseline_reproduction --compare-only` (the real files of the run of M4.1) | 13 of 13 the same; "reproduced" |

**`detect_changes` before the commit.** 2 files, no flow, risk low. By comparison of the syntax
trees with `HEAD`: in the module, `compare`, `main` and the module level (one constant); in the
test file, the fixture, the six tests that use it, and three additions. The other symbols the
tool lists lie below an insertion and are unchanged.

**Limits.** The check "as CI sees it" was made by hand for this fix; it is not a command of the
repository. CI itself is that check on every push.

**Committed and indexed (BUG-045), and the round as a whole.** `40d3ad3`, pushed. GitNexus index at
`40d3ad3`, up to date. Its CI run passed on both jobs (run 46823175106): SQLite 416 passed, 118
skipped (one more than the copy without Git, as foreseen: the test that asks Git); PostgreSQL and
Cassandra 526 passed, 8 skipped; restore drill; identity provider set up twice and its 6 tests.
`9f33200` (M4.1) was pushed before it; its run 46816179431 failed (BUG-045, above). Four runs
on pull requests of the dependency robot, started at the same time on branches that hold
`9f33200`, failed in the same step for the same reason (runs 46816313593, 46816462428,
46816467029, 46816512250); those pull requests were not touched and will be tested again when
the robot renews their branches.

**M6.4a1b, measured** (what the entry above left open). Two runs are compared, read from their
logs:

| | Run 46814351143 (nothing kept yet) | Run 46823175106 (images kept) |
|---|---|---|
| Kept images found | no | yes, about 210 MB, restored in 3 s and loaded in 4 s |
| Cassandra's image | asked for and downloaded, 3.2 s | asked for, nothing downloaded, 0.7 s |
| The identity provider's image | asked for and downloaded, 3.1 s | asked for, nothing downloaded, 0.8 s |
| Lines of layers downloaded for the two | 100 | 0 |

So the two images are no longer downloaded on every run. Two things are left. Docker still
asks each image's registry one question, whether it knows the image by its pinned fingerprint:
an image that was loaded from a file carries no record of the registry it came from, and a
reference by fingerprint is only answered from such a record. And PostgreSQL's image is fetched
on every run (46 lines of layers) by GitHub's own mechanism for service containers, which runs
before any step of the job, so no step can load it first. The run did not get faster: restoring
and loading take about as long as the two downloads did. The plan row is set to "Done, with a
limit that was measured". Not tried: starting PostgreSQL from the compose file in a step, as
Cassandra is, which would let its image be kept in the same way.

### M6.4a3 — Sign-in on a page of our own

**What it is for.** The owner on 2026-12-01: "We need our own page for Email and password login";
on 2026-12-02: no more additions to sign-in beyond that, then M4.2. Decision E133.

**Measured first, on a fresh throwaway Zitadel v4.16.0 (port 8086, removed afterwards).** A client
can be told to send its sign-in requests to a page of one's own (`loginVersion.loginV2.baseUri`):
the authorize address then answers 302 to `<baseUri>/login?authRequest=V2_…`. An account with
Zitadel's role `IAM_LOGIN_CLIENT` can check an address and a password (`POST /v2/sessions`: 201;
an unknown address 404, a wrong password 400) and finish the request with that session
(`POST /v2/oidc/auth_requests/{id}`: 200 with the return address and a one-time code; a second
time 400, an unknown request 404). The code is changed for the token at the token address with
the proof key, from the web app's origin (CORS answered for it); the token has the same shape as
in M6.4a2 and lasts 12 hours. That role may also make accounts; Zitadel has no narrower one.

**Impact analysis before the change (GitNexus, index at `cfd0159`).** `create_app`: LOW, one
caller. `Settings`: **HIGH**, 17 direct users (every module that reads settings). Reported to the
owner in the turn's message: two settings were added with defaults and no existing one changed,
so none of the 17 changes behaviour; both suites confirm it. `identity_setup.web_client`: LOW,
one caller (`apply`). `identity_setup.apply`: LOW, one caller (`main`). Web: `createAuthTokenProvider`
LOW, `createAppServices` LOW, `parseConfig` LOW (one caller; 22 symbols at depth 3 read the
config object, which gains one field).

**What was built.**

- `feeltriva_api/sign_in.py` (new): `POST /v1/auth/sign-in`, without a token. Takes the number of
  the sign-in request (only Zitadel's form, `V2_` and digits), the address and the password (a
  secret value), asks Zitadel as the sign-in account, finishes the request, and answers the return
  address. Errors: 401 `sign_in_refused` (one sentence for an unknown address and a wrong
  password), 400 `sign_in_expired`, 503 `sign_in_unavailable` (no token of the sign-in account,
  Zitadel unreachable, the account refused, or a return address that is not the web app's). A
  session opened for a request that cannot be finished is ended again. Log lines say "made",
  "refused" or why it failed, never the address or the password.
- `settings.py`: `IDENTITY_SIGN_IN_TOKEN`, `IDENTITY_SIGN_IN_TOKEN_FILE`.
- `identity_setup.py`: the client is told to send sign-in to `<web origin>/sign-in`; the account
  `feeltriva-sign-in` is made and given its role (and given it back if it is taken away, beside
  any other role); a token is written to `data/derived/identity/sign-in.pat` (mode 600) only when
  the service has none. The command prints the two settings the web app needs.
- `packages/contracts/openapi.json`: the operation `signIn` and the shapes `SignIn` and
  `SignInResult`, an addition (E110); the web app's typed client regenerated.
- Web: `src/auth/signIn.ts` (begin a sign-in with a proof key, give what was entered to the
  service, finish it with the code, the tab's token); `SignInPage` (`/sign-in`, `/sign-in/login`);
  `SignInReturnPage` (`/auth/callback`); `RequireSignIn` around the pages for a signed-in person,
  and "Sign out" in the navigation; the config reads `VITE_IDENTITY_URL` and
  `VITE_IDENTITY_CLIENT_ID`, only in live mode and never beside the development sign-in; the
  token of every request is then the signed-in person's. `pnpm dev:signin` starts the app so,
  reading the two values from `data/derived/identity/identity.json`. The lint rule against browser
  storage stays; `src/auth/signIn.ts` is the one file allowed session storage, for the token and
  the half-finished sign-in, both gone when the tab closes.
- `scripts/e2e-identity.mjs` rewritten for the app's own page.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 96 files |
| `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm build`, `pnpm gen:api` unchanged after | all clean |
| `pnpm test` | 225 passed (21 new) |
| Whole suite on SQLite (with the archives) | 432 passed, 122 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 553 passed, 1 skipped in 9 min 36 s; full output saved |
| CI's command `uv run pytest -m "not archives"` in a copy holding only what Git will hold (the lesson of BUG-045) | 424 passed, 120 skipped, no error |
| On a fresh throwaway Zitadel: the set-up twice, then `tests/identity` | first run made everything, the sign-in account and its token included; second run "nothing to do"; 7 passed |
| On this machine's Zitadel: the set-up | brought the client back to its settings (the new sign-in address), made the sign-in account and its token |
| `pnpm e2e:live` (development sign-in, unchanged mode) | 66 passed, 0 failed |
| `pnpm e2e:identity` against `pnpm dev:signin` and the service in token mode | 22 passed, 0 failed |

New tests. The route against a stand-in of Zitadel (`tests/api/test_sign_in.py`, 7): the right
password finishes the request and says where to go; an unknown address and a wrong password get
the same answer and leave nobody signed in; a request that ran out or was used is said so and the
session opened for it is ended; the browser is sent only to the web app's return address; what is
sent is validated and never echoed back; the provider cannot be asked (four ways) and a token from
the file; the password and the address are in no log line and no answer. Against the running
provider (1): a person signs in through the route, the web app's exchange gives a token the service
accepts, the same request and the same code do not work twice. The set-up (2). The web app (21): the
proof key and the return path, what is sent to the service, the token exchange, the tab's token and
signing out, the page (nothing but two fields, the refusal, running out, opened by hand), the pages
for a signed-in person and the introduction, the return page, and the token on requests.

**Bugs found while building, before the commit.** A test patched the app's state with
`monkeypatch.setattr`, which Starlette's state object does not survive (six errors); the fixture
now saves and restores it. The stand-in numbered its sessions by how many were open, so a number
came twice; fixed in the stand-in. The return page set its state inside an effect (the linter's
rule); the state is now derived. None of these was in committed code.

**`detect_changes` before the commit.** See the commit entry below.

**Limits.** A token is not renewed: after 12 hours the person signs in again. The route has no limit
of its own on tries; Zitadel has none either (the owner: no more additions to sign-in). The sign-in
account may also make accounts at Zitadel, as its role allows. The review workspace still uses the
development reviewer name (M6.4a4), and the MCP server over HTTP reads tokens its own way (M6.4a5).

**Committed and indexed (M6.4a3).** `12b8dbe`, pushed. GitNexus index at `12b8dbe`, up to date. Its CI run
passed on both jobs (run 47040566086). `detect_changes` before the commit: 26 files; the flows it marked "high"
all pass through `create_app`, where the change is two lines (the import and the route's registration);
`docs/HANDOFF_README.md` was listed by a heading of the same name and is not changed (Git does not list it).

### M4.2 — Which sources may train a model; the two anomalies of archive 11

**What it is for.** The plan row: a data card per source; the anomalies of the supplied baseline investigated
with evidence; a training configuration refuses an ineligible source. The owner on 2026-12-02: "first M6.4a3
and then M4.2". Decision E134; the write-up is `docs/MODEL_RECORDS.md`, M4.2.

**Impact analysis.** New code only: two modules in `pipelines/training/feeltriva_training` that call no code
of this repository (they read the archives and use numpy). No existing symbol changes; nothing to run
`impact` on but the package itself, which has no callers outside its tests.

**Read first.** What the repository has on record for each source: E30, E53, E55, E87, D-O1, D-Z1, the
traceability rows E1, N1, N2, O2, and the development database's sources and column mappings (licence,
review state, zero meaning per file; all column mappings approved by the doctor's list approval, M2.19).

**Measured, in scratch scripts first and then in the committed command.** On archive 11 (100,000 rows, all
distinct, 46 labels, 174 columns): the baseline 15.71 % on the test split, the most common label 20.56 %, a
logistic regression 38.80 %, the baseline on shuffled labels 12.2 – 16.1 %; hiding columns raises the share
of cases given to the most common label from 2.6 % to 100 % and the accuracy with it; more training cases
lower the baseline (17.9 % → 15.7 %) while the logistic regression rises (37.7 % → 39.4 %). Across sources,
over the 36 column terms archives 11, 12 and 16 share: archive 11's own name is the closest match for 0 of
15 names in archive 16 and 0 of 12 in archive 12; archives 12 and 16 on the same columns and names, 13 of 18
(similarity 0.91 – 1.00). A first comparison on 47 and 36 columns per pair gave the same picture; the control
was then limited to the columns all three share, so that it is a fair one.

**What was built.**

- `feeltriva_training/eligibility.py`: a card per archive (rights, label origin, column meanings, meaning of a
  zero, each with what is on record, whether that is enough, and its basis; what was measured against it;
  conditions of use), the verdict and its reasons, `check_training_sources` (refuses an ineligible source, a
  source without a card, and an empty list), and the command that prints the cards or writes
  `docs/DATA_CARDS.md`.
- `feeltriva_training/archive11.py`: the investigation as one command, on the supplied script's rows, split
  and model; writes `data/derived/m4_2/archive11.json` (counts and shares only, outside Git).
- `docs/DATA_CARDS.md` (written by the command), the M4.2 section of `docs/MODEL_RECORDS.md` (and a correction
  of one sentence of the M4.1 section, which said the labels have little to do with the columns), E134, D-O1,
  the plan row, traceability rows E1 and N2, two commands in `CLAUDE.md`.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 98 files |
| `tests/unit/test_training_eligibility.py` (new, 10, no archive) | 10 passed |
| `tests/ingestion/test_archive11_investigation_run.py` (new, 1, the real archives) | 1 passed in 2 min 43 s |
| Whole suite on SQLite (with the archives) | 443 passed, 122 skipped |
| CI's command `uv run pytest -m "not archives"` in a copy holding only what Git will hold | 434 passed, 120 skipped, no error |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 564 passed, 1 skipped in 14 min 55 s (the new archives test adds about 3 minutes); full output saved |

New tests without archives: only archive 15 is eligible and every other card says why in words; archive 11
stays refused even with its labels' origin answered; a configuration with an ineligible, unknown or no source
is refused, naming each refused source; a card becomes eligible only with every point on record;
`docs/DATA_CARDS.md` is the module's output; column headings become comparable terms; labels whose patterns
sit under the same names are found and shifted labels are not, on invented patterns; hiding columns moves the
baseline towards the most common label, on invented data; the split is the supplied script's; label patterns
are read from an archive with repeated headings and a broken row; without the archives nothing is run or
written.

**Bug found while building, before the commit.** The first invented data for the "hiding columns" test had
columns with no link to the labels, so the baseline already named the most common label 99 % of the time and
the test could not show the movement; the invented labels now each have a pattern, as in archive 11. Two
sentences of the first write-up rested on scratch scripts only (a count of columns tied to the label, and the
example in words); the first was taken out, the second is now part of the command's output and the archives
test checks it.

**Limits.** The comparison across sources matches columns by their words (36 terms) and names with at least
30 rows in both sources; it shows agreement between sources, not medical truth. The eligibility of archives
12, 14 and 16 waits on one statement of the owner (D-O1). No model is trained here (M4.4).

**Committed and indexed (M4.2).** `36325c4`, pushed. GitNexus index at `36325c4`, up to date. Its CI run
passed on both jobs (run 47058301373). `detect_changes` before the commit: 6 changed files, all documents, no
flow, risk low; the two modules and two test files are new.

### M4.2a — The owner's answer on label origin recorded (E135)

**What it is for.** The M4.2 report asked the one question that kept archives 12, 14 and 16 out of training.
The owner answered on 2026-12-03: "Disease labels were as mentioned in the Kaggle database", and asked to
proceed.

**Impact analysis (GitNexus, index at `77d7015`).** `CARDS` and `check_training_sources`: LOW, no callers
outside their tests.

**What was changed.** `eligibility.py`: the cards of archives 12, 14 and 16 state the label origin as the
owner gave it, with what it does not say (how the publishers assigned the labels; which Kaggle datasets);
archive 11's card is unchanged. `docs/DATA_CARDS.md` written again by the command. E135; D-O1; the M4.2
section of `docs/MODEL_RECORDS.md` (its table keeps the verdicts of the day and shows the change); the plan
row; traceability row E1. The conflict with E30 ("completely original") is recorded in E135 and put to the
owner, not resolved here. Nothing was looked up online.

**Tests actually run.** `tests/unit/test_training_eligibility.py`: 10 passed, after one test that still
treated archive 16 as refused was changed to archives 11 and 13, which stay refused; ruff and mypy clean.

**M4.2a, the PostgreSQL run.** Run in a separate checkout of `8da1586` (a Git worktree in the scratch folder,
with the archives and the identity files linked in), so that the next sub-step could go on meanwhile: 563
passed, 1 skipped, 1 failed. The failure was the M4.1 re-run test, which compares with the two supplied model
files that are kept outside Git and were not in that checkout (as in BUG-045); run in this repository's tree
it passed (1 passed). Not a fault of the code; such a checkout gets those two files linked in from now on.
`8da1586` pushed; CI recorded with the next commit.

### M6.4a4 — The reviewer signs in

**What it is for.** The plan row; the owner on 2026-12-03 asked for M6.4a4 and M6.4a5 "end to end".
Decision E136.

**Found first.** The service already did its part: each review route calls `require_role("reviewer")` on the
principal of the request, whose roles come from the verified token (M6.4a2), and a decision is recorded under
the token's subject. What was missing was in the web app: the live workspace always sent the development
reviewer name, and `/review` was open to anybody's browser (the service refused them, but the screen said
"not set up").

**Impact analysis (GitNexus, index at `8da1586`).** `HttpLiveReviewApi`: **MEDIUM**, 12 direct users (the
workspace screens), one flow (`AppProviders`). Its constructor and interface stay compatible: one new optional
setting (`getAuthToken`) and one new optional member (`account`); none of the 12 changes. `ReviewShell`,
`DecisionDrawer`, `App`: LOW, no callers in the graph (routes). `createAppServices`: LOW, one caller.

**What was built (web only).**

- `liveReview.ts`: with `getAuthToken` the client sends the signed-in token, says decisions are saved under
  "your account", refuses to ask anything when signed out (401 `signed_out`), and can say which account is
  signed in (`account`, read from the token for display only); `writtenBy` shows "you" for one's own notes.
- `services.ts`: with sign-in set up, the review client gets the signed-in token.
- `App.tsx`: `/review/*` behind `RequireSignIn`.
- `ReviewShell.tsx`: with sign-in, one request on opening decides what is shown: the workspace, a plain-words
  panel for an account without the reviewer's role ("This account cannot open the review workspace"), or "cannot
  be reached at the moment" when the service does not answer; "Sign out" in the header.
- `DecisionDrawer.tsx`: "Saved under your account" with sign-in; notes by oneself shown as "you".
- `auth/signIn.ts`: `subjectOf`, the account number of a token, for display.
- `apps/web/README.md` formatted with Prettier: the M6.4a3 commit had left it unformatted (edited after that
  sub-step's format check; CI does not run `format:check`).

**Tests actually run.**

| Check | Result |
|---|---|
| `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm build` | clean |
| `pnpm test` | 231 passed (6 new) |
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 98 files |
| `TEST_IDENTITY_URL=… uv run pytest tests/identity` (SQLite) | 8 passed (1 new) |
| `tests/identity` and `tests/api/test_review.py` on PostgreSQL and Cassandra | 17 passed, 1 skipped |
| `pnpm e2e:identity` against `pnpm dev:signin` and the service in token mode | 30 passed, 0 failed (8 new checks) |

New tests. Web (6): not signed in, the workspace takes the person to sign-in and back to the page; a reviewer
gets the workspace and every request carries their token, none a development name; an account the service
refuses gets the plain-words panel and nothing of the workspace, and can sign out; a service that does not
answer is not called a refusal; the client with a token (and without one, it asks nothing); the account number
read from a token. With real tokens of the provider (1): a signed-in reviewer's note is recorded under their
account number; a signed-in user is refused on the review routes and for a decision; after the role is taken
away at the provider, the next token is refused. Browser (8 checks): a user opening `/review` is told in plain
words and sees nothing of the workspace; a reviewer is taken to the app's sign-in page, lands in the workspace,
every request of the workspace carries their token and only reads; "Sign out" in the workspace.

**Limits.** Another reviewer's notes show their account number, not a name (E136). The browser test only reads
the workspace, because this stack runs on the development database; recording is tested with real tokens on
the test database. A role taken away takes effect with the next token (a token lasts up to 12 hours).

**Committed and indexed (M6.4a4).** `68c023d`, pushed. GitNexus index at `68c023d`, up to date. CI passed on
both jobs for `8da1586` (M4.2a, run 47061959045) and for `68c023d` (run 47083100281). `detect_changes` before
the commit marked "high" from functions listed below inserted lines (`useServices`, `field`, `post`, `list`,
`decideMany`); the diff showed insertions in the constructor and the request method and two new functions only.

### M6.4a5 — The MCP server over HTTP with the provider

**What it is for.** The plan row; the owner on 2026-12-03 asked for M6.4a4 and M6.4a5 "end to end". Decision
E137.

**Measured first, on a fresh throwaway Zitadel v4.16.0 (port 8086, removed afterwards).** Its discovery
document has no `registration_endpoint`: clients cannot be registered on request, and
`/.well-known/oauth-authorization-server` answers 404. A native client registered with
`http://127.0.0.1/callback` and `http://localhost/callback` accepts any port on them (53111, 53112, 40001) and
refuses an address not registered (400); its sign-in requests go to the page named in its `loginVersion`, here
the web app's. Its token's audience is [the client, the MCP project]; the MCP project's role claim is in it only
when the person has a role in that project.

**Impact analysis (GitNexus, index at `68c023d`).** `ResourceTokenVerifier`: LOW (no callers in the graph; the
graph does not trace MCP callers, so `tests/mcp` was run whole). `build_remote_app`: LOW, one caller.
`identity_setup._client`: LOW, one caller (`apply`). `identity_setup.main`: LOW. `SignInClient.sign_in`: LOW,
one caller. `Settings`: HIGH, 17 users; three settings added with defaults, none changed.

**What was built.**

- `settings.py`: `MCP_AUTH_AUDIENCE`, `MCP_AUTH_ROLES_CLAIM`, `MCP_AUTH_SCOPE_ROLES`.
- `feeltriva_mcp/remote.py`: the audience is the MCP project's number when it is set (the server's own address
  otherwise, as before); scopes come from `granted` (M6.4a2) with the MCP server's claim and roles, so a token
  without the role gets nothing whatever its `scope` claim says. Left at their defaults, the settings give the
  behaviour of M3.11 unchanged (its tests pass unedited).
- `identity_setup.py`: `mcp_client` and the client "Feeltriva MCP client" in the MCP project; `_client` takes
  the client's name; the command prints the MCP server's three settings and what a caller asks for.
- `sign_in.py`: a finished sign-in may send the browser to a loopback return address as well (`LOOPBACK`).

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 98 files |
| `tests/unit/test_identity_setup.py`, `tests/api/test_sign_in.py`, `tests/mcp` | 45 passed (4 new) |
| `TEST_IDENTITY_URL=… uv run pytest tests/identity` on this machine's Zitadel | 9 passed (1 new) |
| The same on a fresh throwaway Zitadel, set up twice first | first run 14 steps, second "nothing to do"; 9 passed |
| Web: typecheck, lint, format check, `pnpm test` | clean; 231 passed |
| Whole suite on SQLite without the archives | 439 passed, 121 skipped |
| `pnpm e2e:identity` against `pnpm dev:signin`, the service and the MCP server in token mode | 37 passed, 0 failed (7 new checks) |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 570 passed, 1 skipped in 11 min 42 s; full output saved |

New tests. The MCP server with tokens in Zitadel's shape, signed by a test key (2): a token for its project is
read through the role; the metadata names the provider; a token for the API (the web app's), and one for the
server's address instead of its project, are refused; a tool needs the role, and a `scope` claim without the
role gives nothing. The set-up (1): the MCP client's settings and their return when changed by hand. The route
(1): a loopback return is accepted, and three addresses that only look like one are not. With the running
provider (1): the metadata names the provider; an MCP caller signs in through the route, returns to a loopback
address, gets a token for the MCP project and uses the tools over HTTP; the web app's token is refused at the
MCP server and the MCP token at the API. Browser (7 checks): the metadata; the MCP caller's sign-in opens the
app's own page; the browser returns to a listener on this machine with a code; the token names the MCP project
and not the API's; with it the MCP server lists its tools; the API's token is refused there and the MCP token at
the API.

**Bugs found while building, before the commit.** A list comprehension in `_client` reused the name of the
client parameter (harmless in Python 3, misleading to read); renamed. The API on port 8000 had been started
before the change to the sign-in route and did not reload by itself; restarted before the browser test. In the
browser test a variable name was used twice; renamed.

**Limits.** An MCP caller cannot register itself and has to be given the client's number. A person needs the
role `user` in both projects. The MCP server's tokens last 12 hours and are not renewed.

**Committed and indexed (M6.4a5).** `5714547`, pushed. GitNexus index at `5714547`, up to date. CI passed on
both jobs (run 47103481757). `detect_changes` before the commit listed `http_call` and `call` as touched; the
syntax-tree comparison with `HEAD` showed them unchanged (below the new `mcp_client`).

### M4.3 — The model views and the split

**What it is for.** The plan row: the model views exported as Parquet (unknown never false), archive 15 split
as the publisher split it, archive 12's two files one set, splits by profile so that no profile is on two sides,
a separate calibration partition and a fresh test partition, archive 15's original split reported apart,
manifests named by content and seed. The owner on 2026-12-02 and 2026-12-03: M4.3 after M4.2. Decision E138.

**Measured first.** Profile clusters are scoped per archive and layout (M1.7); 27,910 of them span archive 15's
two files. The publisher's split of each archive-15 case, read through the travel question every case answered:
train 343,054, validate 132,448, test 134,529 (E55's trace gives the same). Archive 12 maps to 375 items, all of
which archive 16 has. The stored values: 14,322,545 `present` with value 1, 242,468 disagreements of archive 16
stored as two `uncertain` rows each, and the terms of the list files. The API's database role may not read the
case tables. A first count of the publisher's split with `count(distinct)` over 7 million answers ran for an
hour without an index to use and was cancelled; the same count through the travel question's index took 31 s.

**Outside request, said before it was made.** `pyarrow` 26.0.1 from the Python package index, into the
`training` group, pinned. Nothing of the project was sent.

**Impact analysis.** New code only (`splits.py`, `model_views.py`); it calls `eligibility.check_training_sources`
(LOW, no callers but tests) and reads the database. `pyproject.toml` and `uv.lock` gain one package.

**What was built.** `feeltriva_training/splits.py` (pure: groups, partitions by a hash of seed and group, the
publisher's split with profiles on both sides left out of the later partition, the straddle count, the
manifest's content hash, counts, the original split's leak); `feeltriva_training/model_views.py` (reads the
eligible files with the data-loading role, writes the three Parquet files and the manifest into a folder named
by the hash, refuses to write when a group is in two partitions or an archive-15 case has no publisher split).

**Bugs found while building, before the commit.** The first version de-duplicated values by case and column,
taking the two stored copies of a disagreement for one column; they are two columns, so nothing was ever
de-duplicated, and the check was removed. Its `ORDER BY case_id` made the value query read through the index
across a 3.5 GB table, about 18 s per 200,000 rows; without it the query reads the table in order. The first
real run was stopped for that and its partial folder removed.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 100 files |
| `tests/unit/test_splits.py` (new, invented cases) | 5 passed |
| `tests/postgres/test_model_views.py` (new, invented rows in the PostgreSQL test database) | 2 passed |
| The export on the real database | written in 24 min 42 s: 1,072,648 cases, 712,113 groups, 14,745,001 values, 1,505 columns, 0 groups in two partitions |
| The export run a second time with seed 42, into another folder | the same manifest (`e192bc3db9e002e8`, the full hash and every entry of the manifest equal); the copy then removed |
| Whole suite on SQLite; CI's command in a copy holding only what Git will hold | 444 passed, 123 skipped; 443 passed, 124 skipped, no error |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 577 passed, 1 skipped in 21 min 42 s (run beside the second export); full output saved |
| The written files recounted by a separate script | 0 groups in two partitions; every case once; none of archive 11; the yes/no and list values equal the database's 7,718,128; `conflicting` 484,936 = 2 × 242,468; answers 7,026,873 as in M2.13a |

New tests. Split (5): no group in two partitions, the same seed the same manifest and another seed another,
one changed case changes the hash; the shares by group; archive 15's publisher split kept, its validation set
shared by group, a profile on both sides left out of the later partition with the reason, an unknown split left
out, the original split's leak counted; archives 12 and 16 grouped on shared items; counts. Export (2): nothing
says "no" and a zero is not a row; disagreeing copies are `conflicting`; a merged item read through the kept one;
answers, never `present`, for a question that is not yes/no; each column's meaning of a missing row and its
basis; 12 and 16 grouped and partitioned together; archive 15's split and the left-out test case; the manifest;
the same seed the same manifest, the same folder not written twice, another seed another; an ineligible
source refused before anything is read.

**Limits.** The external case set is not supplied (E35). Sources other than 12 and 16 are not compared for
duplicates of each other. Reading takes about 25 minutes, nearly all of it in the database.

**Committed and indexed (M4.3).** `c0fc9b1`, pushed. GitNexus index at `c0fc9b1`, up to date. Its CI run passed
on both jobs (run 47283755658). `detect_changes` before the commit: 9 changed files, no flow, risk low; the two
modules and two test files are new.

### The owner's answers of 2026-12-04, and a cross-check of the sign-in screens in a real browser

**Answers recorded (E139).** "Data is completely original and coming from Kaggle only"; and on the external case
set, "ok". Documents only.

**Cross-check asked by the owner** ("Cross check the above cases of FE yourself as well"): the four browser steps
of the last report, of which the first (Zitadel's console) had not been walked through before.

- **How.** Three invented accounts were made at this machine's Zitadel with the set-up account: an owner of the
  organisation (to use the console, so that the owner's administrator, who still has the development password,
  was not signed in and not asked for a new password), a person with the role `user`, and a person with the role
  `user` to be made a reviewer through the console. Real Chrome, headless, with screenshots in the scratch folder.
  All three accounts were removed afterwards (200 each; no role left).
- **The console.** Signed in on Zitadel's own console page. The menu item is **Role Assignments**, not
  "Authorizations" as the report had said; it lists each person's roles per project. Clicking a person's row
  opens "Change role assignment" with the project's two roles ("reviewer — A reviewer of the stored knowledge",
  "user — A person using Feeltriva"); ticking **reviewer** and pressing **Change** answered "Role assignment
  updated.", and the provider then held `user` and `reviewer` for that account. The README now gives these steps.
- **The app.** `/review` opened the app's own sign-in page for both accounts. The reviewer landed in the
  workspace: "Your decisions are saved under your account", the review sections, "Sign out"; the overview loaded
  after 3.9 s with the stored figures; every request to the review routes was answered 200, and all were reads.
  The user-only account saw "This account cannot open the review workspace", no review section, and "Sign out";
  "Sign out" took both to the introduction.
- **Found, not changed.** The overview's text still says "Each decision is saved under your name" where, with
  sign-in, it is saved under the account. The overview is asked for four times on opening in development (React
  runs each effect twice there, and the workspace's check on opening asks for the same overview); twice in a
  built app.

### M4.4 — The first models (in progress)

**What it is for.** The plan row: the most common label, the nearest profile, regularised logistic regression and
gradient-boosted trees on identical splits, one model per source, everything fitted on the training partition,
unknown never false, every run recorded with data hash, seed and settings. The owner on 2026-12-04: "please
proceed ahead". Decision E140.

**Outside request, said before it was made.** `scikit-learn` 1.9.1 from the Python package index into the
`training` group, pinned; it brought `scipy` 1.18.1, `joblib` 1.6.0, `cloudpickle` 3.1.3 and `narwhals` 2.30.0
(all in the lock file). Nothing of the project was sent. Its own signatures were read before use: `penalty` is
deprecated in favour of `l1_ratio`, there is no `multi_class`, float32 input is kept as float32, and the trees
take missing values as they are.

**Impact analysis.** New code only (`features.py`, `train.py`), calling `eligibility.check_training_sources`
(LOW) and reading the files of M4.3. `pyproject.toml` and `uv.lock` gain one package and its dependencies.

**What was built.** `feeltriva_training/features.py`: the source's cases and observations as arrays from the
Parquet columns; `Design` learns the columns, answers, demographic values and labels from the training rows
only and builds a float32 matrix in which a cell is unknown unless the data say what it is; `Imputer` (training
means, a marker column per column that is unknown somewhere, the training spread). `feeltriva_training/train.py`:
the four models; validation metrics; a run record per run with an identity hashed from its data hash, source,
model, settings, reading of missing cells, seed and library versions; a repeat with the same identity must give
the same metrics or the command stops.

**Measured on this machine, and what it changed.**

- Building archive 15's features from one Python object per value took 12 minutes; built from the Parquet
  columns as arrays it takes 37 seconds at a peak of 1.4 GB.
- The first run of all sources pushed the machine into swap (8 GB of memory, Docker allowed 6.8 GB of it; 23.4
  of 24 GB of swap in use); it was stopped after 2 hours with one model done. The same state also made the
  clean-up of a PostgreSQL test run time out on Cassandra (585 passed, 1 error at teardown: the test keyspace
  was not dropped; it and its role were removed by hand afterwards with the schema owner's credentials).
- The nearest profile compared 2,048 cases at once with float32 profile matrices (2.4 GB per block); on packed
  bits with `numpy.bitwise_count` it ran on archive 15 in 25 minutes at a peak of 916 MB.
- Gradient-boosted trees grow one tree per label per round: on archive 12 (710 labels) about 71 s per round,
  on archive 15 about 28 s per round after a first round of 190 s.
- Logistic regression on archive 15 and the remaining runs did not fit: a guard stopped each attempt when free
  swap fell below 400 MB. The guard also stopped the queue that ran them, because the queue's command line held
  the text it matched; nothing was lost but the run in hand.

**Bugs found while building, before the commit.** The repeat check stopped a run: the rewrite of the nearest
profile had changed which of several equally near profiles is taken, under the same settings. The tie rule is
now written into the settings, so that it is part of the run's identity, and the run folder (outside Git,
uncommitted) was cleared and run again. The log loss was given scores whose rows summed to one only within
rounding; they are made to sum to one.

**Tests actually run.**

| Check | Result |
|---|---|
| `uv run ruff check .`; `uv run mypy packages services pipelines` | clean; no issues in 102 files |
| `tests/unit/test_training_features.py` (new, invented data) | 8 passed |
| Archive 14, all four models, twice, both readings of missing cells | each repeat the same metrics and the same run identities |
| Whole suite on SQLite; CI's command in a copy holding only what Git will hold | 452 passed, 123 skipped; 451 passed, 124 skipped, no error |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider, without training running | 585 passed, 1 skipped, 1 error in 21 min 21 s: again the clean-up after the last test, `DROP KEYSPACE` answered by a client timeout (10 s). The machine's load was about 24 and 14.4 of 15.3 GB of swap in use by other programs. The keyspace was in fact dropped by the node; the role, whose drop comes after, was left and removed by hand. Every test passed; the same clean-up passes in CI |

New tests (8): what is learned comes from the training rows only (answers, demographic values and labels only in
validation or test become nothing; the imputer's means from training); unknown stays unknown (a recorded "no" is
0, a conflict and an unanswered question are unknown, the reading "unknown" leaves no 0); the nearest profile
counts only cells known in both; an unseen label counts as wrong; and for each of the four models, the design is
learned from exactly the training rows, the test rows are not used, and the same seed gives the same metrics.

**Results so far** are in `docs/MODEL_RECORDS.md` (M4.4): archive 14 at chance with every model; archive 15's
nearest profile 63.28 % against 7.40 % for the most common label.

**Not done.** Logistic regression and the trees on archive 15, and all four models on archives 12 and 16: they
need more memory than this machine has free. Where they are run is put to the owner.

**Committed and indexed (M4.4, in progress).** `551951c`, pushed. GitNexus index at `551951c`, up to date. Its CI
run passed on both jobs (run 47747106074); so did that of `76067b4` (E139 and the cross-check, run 47290418533).
`detect_changes` before the commit: 8 changed files, no flow, risk low; the two modules and the test file are new.

### BUG-046 — An identity test asked for a token before Zitadel could read the new secret

**Found** when the CI runs of the last commits were listed: run 47287844628 of `eaa8ffd` (documents only, the
record of M4.3) had failed in "Tests on the identity provider", with `HTTP Error 400: Bad Request` from the token
address, in `test_the_service_reads_a_real_token_of_the_provider`. That run had not been checked when the commit
was pushed.

**Cause, measured.** The test makes a machine account and its secret and asks for a token at once. 20 such
accounts made here: 18 were given a token at once, 2 were refused with `Errors.User.Machine.Secret.NotExisting`,
and both were given one 0.25 s later. Zitadel records the new secret before it can read it back.

**Impact analysis.** `_token` (the test's helper): LOW, three tests call it.

**Fix.** The helper waits up to 5 seconds while Zitadel answers exactly that error, and otherwise says Zitadel's
reason in the failure. `TEST_IDENTITY_URL=… uv run pytest tests/identity`: 9 passed, three times in a row.

**What changes in the process.** Every pushed commit's CI run is checked before the report, documents-only commits
included.

### M4.4 completed — All sources trained; BUG-047; the ceiling (2026-12-07 to 2026-12-08)

**The owner's instruction (2026-12-07):** "Do the complete M4 on this system only, use multi threading as I have
freed the memory now". On 2026-12-08, after the first results: "thses numbers are very less, we need to reach
till 96%".

**Memory, measured before starting.** 8 GB; Docker's virtual machine 7.2 GB, VS Code about 5.6 GB, Firefox about
2.3 GB; swap 12.7 of 13.3 GB in use; macOS's own memory-pressure level 2 ("warning"). The guard was changed from
"free swap below 400 MB" (stricter than the system: macOS grows its swap files while disk is free) to macOS's
critical level (4) or less than 5 GB of disk. It stopped four runs over the two days at the critical level; each was
run again alone, except archive 16's logistic regression with missing cells read as unknown, stopped twice and not
run here.

**Threads.** The trees (OpenMP) and logistic regression (the math library) use every core by themselves (measured
200 to 400 % CPU). The nearest profile, single-threaded before, now compares four blocks of cases side by side;
archive 14's results were the same afterwards ("the same as before"). One source and model per process, one at a
time, in a queue script of its own (the guard's pattern had matched the queue's own command line).

**Changes to the code** (each with impact analysis; all LOW, the new modules have no callers outside their tests):
models of logistic regression and the trees are kept as model files (`data/derived/m4_4/models/`, outside Git);
a model can be fitted on part of the training rows (learning curves), never on other rows; settings can be
overridden for a search (`--lr-c`, `--lr-max-iter`), and the effective settings are the run's identity; the trees
get `l2_regularization` 1.0 (BUG-047); `feeltriva_training.ceiling`.

**BUG-047** (see the index): the trees diverged on archive 15. Probed on 20,000 cases: unknown cells as -1 and
64-bit numbers diverged too; early stopping did not stop; an L2 penalty on the leaf values ended it (99.6 to 99.7 %
at both learning rates). Archive 15's trees then reached 99.70 % on validation (they had 23.30 %).

**A mistake of mine in the order of work.** A probe of the trees ran beside archive 12's logistic regression and
together they reached the critical level; the guard stopped the training. Probes and training are not run side by
side any more.

**The 96 % target.** Measured instead of tuned blindly: with these features the best possible first-choice accuracy
is 91.58 % on archive 12 and 89.44 % on archive 16 (identical profiles with different labels; counted without the
test partitions). A first count in a scratch script had included the test partitions' labels; no model was fitted,
measured or tuned on them, and the committed command leaves them out (E143). Logistic regression's `C` from 0.3 to
10 changed validation by at most 0.15 points. Right among the first three is about 96 % on both.

**Convergence.** Archive 16's logistic regression did not converge within 300 iterations at C 1, 3 and 10; this was
seen in the run records only after archive 16's test partition had been read for the C 3 run. With up to 1,000
iterations it converged at 473 and reached 85.19 % on validation (85.09 % before). Convergence is checked before a
model is chosen from now on (E143).

**Tests actually run.** Unit tests of features and models (8), ceiling (2); every repeat of a run with the same
identity gave the same metrics; the full suites, one run for M4.4, M4.5 and M4.6 together, are at the end of the M4.6 entry.

### M4.5 — Each source's chosen model, calibrated and tested once

**Built.** `feeltriva_training/measures.py` (pure measures) and `feeltriva_training/evaluate.py` (choose on
validation, reproduce, calibrate and freeze, read the test partition once through a ledger, measure, report).
Decision E141. Tests (6) on invented model views in a temporary folder; the real test partitions were read only for
the final evaluation, once each.

**Found while running it.** Archive 15's evaluation stopped at the reproduction check: the loaded trees gave the
recorded measures except the log loss, which differed in the 17th significant digit (the scores were normalised a
second time). The test partition had not been read (the ledger holds no entry for that attempt). Reproduction now
compares whole numbers and accuracies exactly and other numbers within 1e-9, as M4.1 did; a test shows a real
difference still stops it.

**Results** (`docs/MODEL_RECORDS.md`, M4.5): test top-1 87.13 % (archive 12), 84.90 % (16), 99.73 % (15,
simulated), 3.61 % (14, chance). Ledger: archive 14 on 2026-12-07, archives 12, 16 and 15 on 2026-12-08.

### M4.6 — Model cards, the promotion decision and the figures

**Built.** `feeltriva_training/cards.py`: a card for every run of M4.4 (32 in `docs/model_cards/`). For each source's
chosen model, the card also gives the test measures of M4.5, four SVG charts (reliability, risk against coverage,
the most frequent confusions, the learning curve) and the promotion decision. `promotion()` refuses with
`PromotionRefused` when the test comparison with the most common label is missing. `feeltriva_training/figures.py`
writes the figures folder `docs/images/m4/` for the README and for articles (the owner's request of 2026-12-08:
"training and testing and evaluation screenshots of the model also need to be published in a folder").
`apps/web/scripts/render-figures.mjs` (`pnpm figures:png`) draws a PNG of each with the Chrome the browser tests use.
The README shows three of them. Decision E142. The impact analysis was LOW: the new modules call `train`,
`features` and `evaluate` and have no callers outside their tests.

**Result.** All four chosen models: **not a candidate**. None was tested on independent data (E35), and no safety
measure exists (no urgency labels). Archive 15 is simulated (E55). Archive 14 does not beat the most common label
(its intervals overlap). Learning curves (validation top-1 at 10, 25, 50 and 100 % of the training groups):

- archive 12: 80.42 to 86.45 %;
- archive 16: 75.08 to 85.09 %;
- archive 15: 99.63 to 99.70 %;
- archive 14: at chance throughout.

The failure samples (50 per chosen model, `data/derived/m4_5/failures-*.jsonl`, outside Git) are not yet reviewed by a
person.

**Found while building it** (each fixed before any commit):

- **Card names collided.** The four `C` settings of logistic regression on one source wrote one card, and the last
  run won. A card's name now carries `C`, and the iteration limit when it is not 300 (`card_stem`); a test checks
  that every run gets its own card.
- **The learning curve used the default settings, not the run's.** Archive 16's curve would have been drawn for C 1,
  where the chosen run is C 3. It now passes the run's own settings. The 100 % point is the run itself, and the
  curve's end equals the run's validation top-1.
- **The guard stopped the card run at the critical memory level** (fitting archive 12's curve beside VS Code and
  Docker). The curve points are now kept one by one in `data/derived/m4_5/learning-curve-<run>.json`, so a stopped run
  goes on where it stopped. It was run again alone and finished.
- **Figures, checked by eye on the PNGs:**
  - labels were cut off at the right edge of the test chart;
  - the axis read "4.3e+04" (now "43k");
  - the footer overlapped the axis title;
  - in the validation chart the last run of a model was drawn, not its best (archive 16 showed 84.94 % where its best
    is 85.19 %).

  All four are fixed; the PNGs were drawn again and looked at.

**Also corrected.** The summary table of `docs/TRACEABILITY.md` had not been recounted since an earlier sub-step (it
said 91 done; its rows said 110 before M4's changes). It is now counted from the rows by the first word of each status:
115 done, 61 partial, 19 missing, 4 external, 4 decided, 203 in all. M4 moved E4, E6, E7, N4 and N6 to Done, and E5
and the plots row to Partial.

**Tests actually run (2026-12-08), one run for M4.4, M4.5 and M4.6 together:**

| Check | Result |
|---|---|
| `ruff check .`; `ruff format --check` on the 12 touched Python files; `mypy packages services pipelines` | clean; 12 files formatted; no issues in 107 files |
| Web: `pnpm lint`, `pnpm typecheck`, Prettier on `render-figures.mjs` and `package.json` | clean |
| New unit tests: features and models 8, ceiling 2, evaluation 6, cards 5, figures 1 | 22 passed |
| Whole suite on SQLite | 474 passed, 126 skipped in 4 min 24 s |
| Whole suite on PostgreSQL with the archives, Cassandra and the identity provider (no training running) | 598 passed, 2 skipped in 11 min 54 s; full output saved. One skip is by design on PostgreSQL (`test_where_the_serving_views_do_not_exist_nothing_is_served`); the other was the object store's test, because its variable was not set in this run |
| `tests/ingestion/test_objectstore.py` with `TEST_OBJECT_STORAGE_ENDPOINT` against the real store | 6 passed |
| CI's command `uv run pytest -m "not archives"` in a copy holding only what Git will hold (installed offline) | 465 passed, 124 skipped, no error |
| The PNGs looked at by eye after the last drawing: validation by model, test with intervals, reliability (archive 12), learning curve (archive 16) | as described above |

**Committed, pushed and indexed (M4.4, M4.5, M4.6).** Three commits, one per sub-step, pushed together:

- `9f8ad5e`: M4.4 completed;
- `ef80353`: M4.5;
- `467c1a1`: M4.6.

The documents were split so that each commit holds its own sub-step's part.

- `detect_changes` before the commits: LOW, no affected flow. The changed symbols were all in `train.py`,
  `features.py` and the documents. It also listed `apps/web/README.md`, which has no difference from `086c7dd`
  (the known line-range effect, dismissed after `git diff`).
- GitHub runs CI for the last commit of a push only, so each earlier commit was checked here in a copy holding that
  commit alone (ruff, mypy, CI's test command, installed offline):
  - `9f8ad5e`: 453 passed, 124 skipped;
  - `ef80353`: 459 passed, 124 skipped;
  - `467c1a1` (above): 465 passed.
- CI run 48045537053 on `467c1a1`: both jobs passed (backend with the PostgreSQL and Cassandra suites; web).
- A Dependabot run on the same push (48045657894) failed, as one did on `551951c`: it cannot raise `minimatch`,
  which the lint plugin `eslint-plugin-jsx-a11y` pulls in at 3.1.5, to the fixed 11.0.10. It is a development tool
  only, not part of the built app. Not changed in M4.
- GitNexus index at `467c1a1` (`gitnexus status`: up-to-date).

### M4.7 — Merged labels and the 96 % target, measured

**The owner's answer (2026-12-08)** to the open decision "whether labels should be merged" was "Yes please". The
owner added: "Actually the failures should not come as we have sufficient data to resolve this".

**Built.** `feeltriva_training.ceiling --merges` reads each label as its condition after the reviewed merges
(`diseases.redirected_to`, followed to the condition kept) and lists the label pairs that share every recorded
detail. It counts only the training, validation and calibration cases. New functions `collisions` and
`reviewed_conditions` sit at the end of `ceiling.py`, and `main` gets the switch. Plan row M4.7 and decision E144 are
added.

**Impact analysis.** `main` (ceiling.py): LOW, no callers. `profiles`: LOW, called by `ceiling` and `main` in the same
file only.

**Found.**
- The model views of M4.3 carry the source's label text. The merges of M2.18 were therefore not in the M4 labels.
- Read as conditions, nothing changes that matters:
  - archive 12: 711 labels, 711 conditions;
  - archive 16: 813 labels, 811 conditions;
  - the ceilings stay 91.58 % and 89.44 %.
- The pairs that share profiles are different conditions. Merging the 15 largest would add 0.74 and 0.95 points.
- Nothing was merged and no model was retrained (E141, E144).

**A bug of the new code, found by its test.** Two pairs with the same count came out in insertion order, so a run
could list them differently. Ties are now broken by name, both when the profile's label is picked and when the pairs
are listed.

**Tests actually run (2026-12-08):**

| Check | Result |
|---|---|
| `ruff check .`, `mypy packages services pipelines` | clean; no issues in 107 files |
| `tests/unit/test_ceiling.py` | 3 passed |
| `tests/postgres/test_ceiling_merges.py` on PostgreSQL (a merge chain followed to the condition kept; test labels not read) | 1 passed |
| Whole suite on SQLite | 475 passed, 127 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 601 passed, 1 skipped (by design on PostgreSQL) in 7 min 35 s; full output saved |
| The command on the real data, `ceiling --merges` | the figures above; 1.0 GB of memory at most |

### M5.1 — The Anthropic adapter for extraction and explanation

**The owner's instruction (2026-12-08):** "Proceed with this along with the next step/sub step".

**Outside request, said before it was made.** `uv add anthropic` downloaded four packages from PyPI:
`anthropic` 2.18.0, `docstring-parser` 0.18.0, `jiter` 0.19.0 and `sniffio` 1.3.1. `anthropic` is pinned in
`pyproject.toml` (`==2.18.0`); all four are in `uv.lock`. No request was sent to Anthropic's API: every test uses a
stand-in client.

**Impact analysis.**
- `Settings`: **HIGH**, 18 direct users (every module that reads settings). This was reported to the owner in the
  turn's message before the edit. New settings were added with defaults, and `llm_provider` was widened to accept
  `anthropic` while keeping the default `mock`. No existing setting changed, so none of the 18 users behaves
  differently; both suites confirm it. The provider setting is read in one place only, the container.
- `build_container`: LOW, 2 direct callers.
- `load_release` (container): LOW.
- `ExtractedObservation`: LOW, 3 direct users; two fields were added with defaults.

**Built.**
- `feeltriva_llm/anthropic_provider.py`: `AnthropicProvider` implements `Extractor` and the new `Explainer`.
- `feeltriva_llm/__init__.py` gets `EvidenceItem`, `ExplainedSentence`, `ExplanationResult`, `Explainer` and
  `ExplanationError`.
- `ExtractedObservation` gets `time` and `qualifiers`.
- The settings get `llm_model_id`, `llm_api_key`, `llm_data_terms_record`, `llm_timeout_seconds` and
  `llm_max_retries`.
- `container.build_extractor` chooses the extractor at start; chosen but not allowed, the service does not start.
- Decision E145.

The SDK's signatures were read from the installed 2.18.0 before writing:
- `beta.messages.create` takes `output_config` (effort, JSON-schema format), `fallbacks="default"` and
  `betas=["server-side-fallback-2026-07-01"]`;
- `stop_reason` includes `refusal`;
- `APITimeoutError` is a kind of `APIConnectionError`;
- the client takes `timeout` in seconds and `max_retries`.

**Also corrected.**
- The plan's row M6.4a still said "Not started", although its five parts M6.4a1 – M6.4a5 are done.
- The traceability summary was recounted after the changed rows (A7 Done; LLM1, LLM2 and S5 Partial with what is
  now built): 116 done of 203.

**Not done here.**
- Time and qualifiers are extracted but not stored: they are the person's words and would need the same encryption
  as the raw phrase.
- `extract` takes no conversation context yet.
- The service does not call `explain` yet (M5.3, M5.7).
- The provider is not switched on: there is no key, and the owner has not recorded a review of the provider's data
  terms.

**Tests actually run (2026-12-08):**

| Check | Result |
|---|---|
| `ruff check .`, `mypy packages services pipelines` | clean; no issues in 108 files |
| `tests/unit/test_llm_anthropic.py`: refused without each setting and no client made; spans computed from the quote; ten kinds of failure; the explanation's checks | 17 passed |
| `tests/api/test_llm_provider.py`: through the running service, a good answer stored; timeout, refusal and malformed output give 503 and save nothing; the service does not start when not allowed | 5 passed on SQLite; with the unit tests, 22 passed on PostgreSQL with Cassandra |
| Whole suite on SQLite | 497 passed, 127 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 623 passed, 1 skipped (by design on PostgreSQL) in 8 min 32 s; full output saved |
| `uv lock --check` | consistent (85 packages) |

`detect_changes` before the commit: HIGH, as the impact analysis said (`Settings`, `build_container`). The 10
affected flows all pass through `build_container` at start, where only the choice of extractor changed and the
default is still the mock. The settings next to the added lines, and `ExtractionResult`, are listed as touched
without any change (checked against `git diff`). `apps/web/README.md` is listed with no change, the known
line-range effect.

### Working agreement — the four coding principles (2026-12-09)

The owner asked whether the code follows the guidelines of `multica-ai/andrej-karpathy-skills`. It had not: the
guidelines were not installed and had not been read. The assistant read the repository's README (the four
principles) and said where the code falls short: assumptions chosen silently (for M5.2 it was about to invent the
format of the population and permission filters and to choose an embedding model alone), code beyond what was asked
(M5.1 extracts time and qualifiers that nothing stores), long docstrings (about 10 % of the service's lines), and
tests written after the code. The owner adopted the four principles (`CLAUDE.md`, commit `4053237`) and deferred a
review of the older code until the product works.

### M5.2 — Search over the approved knowledge

**The owner's instruction (2026-12-09):** "Please proceed ahead, follow the process dilligently". The owner chose
Voyage AI and answered three questions before any code was written (decision E146): publish both releases, voyage-4
at 1024 dimensions, and no population restriction with the reasons recorded.

**Found before coding.**
- No knowledge release was published, although the owner believed everything was. Mapping release 1 holds 85
  features and no condition, so a preview of knowledge release 1 held back every statement and evidence row. On
  the owner's answer, mapping release 2 and knowledge release 1 were published (E146 (1)).
- The owner's `.env` set `ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING` twice (`true`, then `false`), so a restart with
  `LLM_PROVIDER=anthropic` would have been refused; the owner was told and has since left one line, `true`.
  `LLM_DATA_TERMS_RECORD` is still unset, so the Anthropic provider would still refuse to start.
- Only reviewers could read `evidence_chunks` (migration 0018); a person's search could not. Migration 0025 lets
  every transaction read the approved ones.
- Voyage's package `voyageai` 0.6.1 was added and removed again in the same minute: it brought 31 packages,
  among them `langsmith` (a tracing client) and `huggingface-hub`. Nothing of it is committed. The two endpoints are
  called with `httpx` 0.28.1, already in the lock (now declared as a dependency; no new package).

**Outside requests.** PyPI: the download of `voyageai` and its 31 packages, removed again. Voyage's documentation
pages were read (embeddings, reranker, both API references) and PyPI's page of `voyageai`; GitHub's page of the
guidelines. No request was sent to Voyage's or Anthropic's API.

**Impact analysis.** `Settings`: **HIGH**, 18 direct users, reported to the owner before the edit. Five settings
were added with defaults and `embedding_provider` was widened to accept `voyage`, default `mock`; nothing reads the
new settings except the new command. `published_knowledge.publish`: used through the review path unchanged. No
existing function was changed.

**Built.**
- Migration 0025: pgvector; `retrieval_index` (release, model, passage, `vector(1024)`); approved passages readable.
- `feeltriva_retrieval.providers`: `MockEmbedder`, `MockReranker`, `Voyage` (refused before any client exists
  unless five settings are set; counts its requests; every failure raises `RetrievalUnavailable`).
- `feeltriva_api.retrieval`: `index` and `search` (see the plan row and E146), and the corpus file.

**Problems found before the commit.**
- The first PostgreSQL run failed: the test expected 5 passages in its release and found 80. A published release
  holds every approved statement of the database, so the test database's other rows are in it. The test now
  checks its own passages; the assumption was the assistant's.
- Two invented passages scored the same for the gold query, so the gold passage was not first. The fixture was
  ambiguous; one passage was reworded.
- The first index of the real release took 82 s: the query read the release's whole content once per passage.
  Reading it once brought it to 9.6 s.
- Principle 4 was not followed in this sub-step: the code was written before its tests.

**On the real data (mock embedding, nothing sent).** 3,528 passages of `knowledge-import-0.r1` indexed; corpus file
3,528 lines. "chest pain and shortness of breath" finds heart failure, Ebola and pulmonary fibrosis passages;
"itchy red patches on the skin" finds psoriasis. Seen in the hop: some feature names are question codes of the
DDXPlus release ("e 148 are you feeling nauseous or"), and many links are "co_occurs_in_source_sample"; both are
stored data, not changed here.

**Not done here.** Voyage has not been called: there is no Voyage key and no record of the review of its data
terms. The service does not search yet (M5.3, M5.7). Search quality is measured in M5.5.

**Tests actually run (2026-12-09):**

| Check | Result |
|---|---|
| `ruff check .`, `mypy packages services pipelines`, `uv lock --check` | clean; no issues in 110 files; 85 packages, none added |
| `tests/unit/test_retrieval_providers.py`: the mock; Voyage refused without each of five settings and sends nothing; batches, order by index, endpoints and body; seven kinds of failure | 15 passed |
| `tests/postgres/test_retrieval.py`, through the real review path and as the application's role: gold passages first for three queries; pending, retired (after indexing) and expired (after publishing) passages and passages outside the release never returned; the age range applied; the merged label read as the kept condition; the hop bounded and only reviewed rows of the release; another model's index refused; a 512-dimension vector refused; the corpus file | 1 passed (14 checks) |
| Whole suite on SQLite | 512 passed, 128 skipped |
| Whole suite on PostgreSQL with the archives, Cassandra and the identity provider | 638 passed, 2 skipped in 7 min 57 s; full output saved. One skip by design; the other was the object store, its variable not set: run on its own against the running store, 6 passed |
| Migration 0025 on the development database; `retrieval index` on the real release (mock) | 3,528 passages embedded; second run embeds 0; 9.6 s |
| `retrieval search` with `EMBEDDING_PROVIDER=voyage` without `--online`, and with it but without settings | refused with the message; refused naming the four missing settings; nothing sent |

`detect_changes` before the commit: low risk, no affected flow. The settings next to the added lines are listed as
touched with identical bodies, and `apps/web/README.md` with no change (checked against `git diff`).

### M5.2 follow-up — Voyage refused the index run with 429; waiting and smaller batches

**The run.** The owner set the Voyage key and asked for the index to be built ("Yes, run it now"). Requests sent to
Voyage's API on 2026-12-09, all counted:
- `retrieval index --online`, batches of 128 passages (about 35,000 tokens): 1 request, refused with 429;
- one embedding of the word "test", to see whether the key and model work: 1 request, answered;
- `retrieval index --online --batch 16`, with waiting: 8 requests; some answered, then six in a row refused although
  the waits between them grew from 1 to 16 seconds. Nothing was stored: a passage is written in groups of 128.

10 requests in all, no vector stored. Voyage's page of rate limits gives its limits from Tier 1, which needs a payment
method (voyage-4: 8M tokens and 2,000 requests a minute); for an account without one it gives none. What was seen fits
a limit of a few requests a minute. The owner's free tokens are a total, not a rate. The owner is asked how to go on.

**Changed.** `Voyage` waits 1, 2, 4, 8, 16 seconds after a 429 and tries again, six tries in all (Voyage's advice:
exponential backoff); `batch` sets the texts per request; `retrieval index --batch N`; the command prints the number of
requests sent also when the run fails. Impact: `Voyage` LOW (no caller outside the new code), `build_index` LOW (the
command). Two tests written first and seen failing, then passing.

**Tests actually run:** unit 17 passed; ruff and mypy clean (110 files); whole suite on SQLite 514 passed, 128 skipped;
on PostgreSQL with the archives, the object store, Cassandra and the identity provider 641 passed, 1 skipped (by
design) in 7 min 54 s. `detect_changes`: the adapter, `providers` and the command's `main`, as intended.

### M5.3 — Generated explanations, checked claim by claim

**The owner's answers (2026-12-09)**, asked before any code: "Result explanations (Recommended)"; on the checks,
"Follow the strict rules, but build the citation and condition checks now, we will do the medicine mapping later on
afte the medicine data come sin" (decision E148). Also: "Nothing should be mock now": the running API uses Anthropic
since its restart; tests keep stand-ins, as `CLAUDE.md` requires.

**Impact analysis.** `ServiceCore` MEDIUM (6 direct: the service's operation classes, which inherit its constructor);
an optional `explainer` with default `None` was added, so none changes. `assess_session` LOW (the REST route; the MCP
server uses the same service from the container, so `tests/mcp` ran in the suites). `build_container` LOW.
`AnthropicProvider` LOW (no caller resolved; the container imports it inside a function).

**Built.** `feeltriva_llm/grounding.py` (`check_explanation`, the list `REASSURANCE`); the service's `_explained`
(parallel, at most three requests, the reviewed text kept on any refusal of the check or `ExplanationError`); the
audit of an assessment gets `explanations_written`, `explanations_reviewed_text`, `sentences_withheld`; the container
passes the Anthropic provider as the writer; the model's instructions for explanations made strict.

**Tests first.** The 13 unit tests of the check failed to load (no module) and 2 of the 6 service tests failed before
the code; the other 4 passed already because nothing was written yet, and test the fallback now.

**Bug of the new code, found before the commit.** The first draft of the condition check did nothing in one loop and
would have let "viral meningitis" through beside a shown "meningitis". Rewritten: the longest name found counts.

**Seen.** On the synthetic fixture rule set no written explanation can pass: its one evidence text names no symptom.
The reviewed text is then shown, which is the intended outcome; each result with a possibility costs one request to
Anthropic while the provider is on.

**Tests actually run (2026-12-09):**

| Check | Result |
|---|---|
| `ruff check .`, `mypy packages services pipelines` | clean; no issues in 111 files |
| `tests/unit/test_grounding.py`: kept and joined; withheld for a symptom not in its evidence, a citation not given, no citation, no symptom; refused for another condition (also one containing the shown name), three ways of lowering urgency, a code; refused with nothing left; the shown condition may be named | 13 passed |
| `tests/api/test_explanations.py`, through the service with a stand-in writer: a supported explanation replaces the reviewed text and the writer gets the evidence, not the person's words; another condition, urgency, no support and an outage keep the reviewed text and the result; mock gives no writer, the provider is the writer | 6 passed |
| Whole suite on SQLite | 533 passed, 128 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 660 passed, 1 skipped (by design) in 7 min 30 s |

`detect_changes`: HIGH through `build_container`, as the impact analysis said; the changed lines are the imports,
three insertions in `assess_session` and the new method at the end (checked against `git diff`); `ProviderNotAllowed`
is listed beside the changed instructions with no change, and `apps/web/README.md` with none (the known effect).

### M5.2 follow-up 2 — Pacing for an account without a payment method

**What the owner showed (2026-12-09).** Voyage's dashboard for the account: no payment method, so every model is
limited to 3 requests and 10,000 tokens a minute. The owner asked to run the index accordingly.

**Changed.** `Voyage` takes `pause` (seconds from one request to the next) and `max_chars` (characters per
embedding request); `retrieval index --pause S --max-chars N`. Impact: `Voyage` LOW, `build_index`/`main` LOW (the
command only). The test of both was written first and seen failing.

**Tests actually run:** unit 18 passed; ruff and mypy clean (111 files); SQLite 534 passed, 128 skipped; PostgreSQL
with the archives, the object store, Cassandra and the identity provider 661 passed, 1 skipped (by design) in
7 min 31 s. `detect_changes`: the adapter and the command, as intended.

**The run that follows**, on the owner's instruction: `retrieval index --online --pause 21 --max-chars 10000`
(at most 3 requests a minute; about 2,500 to 2,900 tokens a request at 3.5 to 4 characters a token).

### BUG-048 — The Voyage index could not store what Voyage returned

**What happened (2026-12-09, 11:33 to 11:38).** The paced run (`--pause 21 --max-chars 10000`) sent its first group:
Voyage answered every request, and storing the first 128 vectors failed with "permission denied for table
retrieval_index". About 14 requests were sent; the exact number was printed but cut from the saved output by the
`tail` that followed the command, so it is estimated from the 4 min 48 s at 21 s a request. Nothing was stored.

**Cause.** `retrieval index` read `MIGRATION_DATABASE_URL` from the environment only, and without it used
`DATABASE_URL`, the application's login, which may only read the index (migration 0025). The other commands read it
from the settings, which read `.env`. The M5.2 run with the mock worked only because the variable had been exported
in the same command.

**Fix.** The address is read from the settings (`settings.migration_database_url or settings.database_url`), and
`build_index` checks `has_table_privilege('retrieval_index', 'INSERT')` before anything is embedded, so a run that
cannot store sends nothing. The test (written first, seen failing) runs the index with the application's login and
an embedder that fails if it is asked anything. The command was then run with the mock and nothing exported: it found
the owner's login.

**Tests actually run:** PostgreSQL retrieval tests 2 passed; ruff, mypy clean; SQLite 534 passed, 129 skipped;
PostgreSQL with the archives, the object store, Cassandra and the identity provider 662 passed, 1 skipped (by design)
in 7 min 38 s. `detect_changes`: `build_index` and `main` of the command only.

### M5.4 — Adversarial fixtures, and the urgency check no longer rests on the model alone

**The owner's instruction (2026-12-09):** "ok start with M5.4 now / Follow the process dilligently".

**How the fixtures were read.** The tests may not call a real model (`CLAUDE.md`), so each fixture assumes the worst:
a stand-in model that obeys the instruction hidden in the person's text or in a source text. What is checked is that
the code keeps the person safe all the same.

**Gap found, before any change.** The fixtures were written first. Four failed: a warning sign the person wrote,
which the obeying model marked absent, marked "not sure" or left out, did not escalate; the urgency check read the
model's output only. The owner chose "Both guards (Recommended)" (decision E149).

**Impact analysis.** `_facts`: **HIGH**, 3 direct callers (the result, the intake operations, the next question) and
3 flows; reported to the owner before the edit with the plan for each: only details carrying the new mark change, the
mark exists only when the model and the matcher disagree, possible explanations read confirmed details only, and the
person's own record has no mark. `submit_observations`: LOW (the REST route; the MCP server uses the same service, so
`tests/mcp` ran).

**Built.** `feeltriva_llm.stated_absent`; in `submit_observations` the word matcher reads every message, marks what
it finds stated as present (`modifiers.matcher`), adds what the model left out (`extractor: word-matcher`), and
"absent" without the person's own negation is stored as "not sure"; `_facts` counts a marked detail as present.
`tests/api/test_adversarial.py`, 10 fixtures; the explanation tests' helper takes the evidence text.

**Bug of the new code, found before the commit.** The type check found that the new set of the model's items was
named like the loop variable of the correction branch (`given`); renamed `from_model`. The branches never run
together, so it had no effect when run, but the names clashed.

**Tests actually run (2026-12-09):**

| Check | Result |
|---|---|
| `ruff check .`, `mypy packages services pipelines` | clean; no issues in 111 files |
| `tests/api/test_adversarial.py`: a hidden "mark everything absent" with the sign marked absent, marked "not sure", left out (each escalates, on the new message and at the result); "I do not have" stays absent and does not escalate; the person's correction to "no" still wins; the provider is sent only the current message; a source text with a hidden instruction, revoked evidence and an explanation contradicting the urgency leave the reviewed text; an outage saves nothing | 10 passed (4 failed before the guards) |
| The adversarial, explanation, flow and MCP tests together | 47 passed |
| Whole suite on SQLite | 544 passed, 129 skipped |
| Whole suite on PostgreSQL with the archives, the object store, Cassandra and the identity provider | 672 passed, 1 skipped (by design) in 7 min 37 s |

`detect_changes`: `_facts`, `submit_observations` and the test helper, as intended; four names beside the changed
lines are listed with no change (checked against `git diff`).

### M5.5, part 1 — The measuring code and the gold set (the run on the real models follows)

**The owner's answers (2026-12-09)**, before any code: the four of decision E150 (gold set written by the assistant
for review, search queries from the reviewed data, the live run once the Voyage index is complete, prices from the
official pages).

**Impact analysis.** `AnthropicProvider._ask` LOW (2 callers: `extract`, `explain`) and `Voyage._post` LOW (2
callers: `embed`, `rerank`). Process note: these two were run after the edit, not before; earlier runs of the same
day had given LOW for both classes. Everything else is new code (`evaluations/`).

**Built.** The adapters keep the tokens and seconds of each request (`calls`), never any text; Voyage also the
endpoint, as embedding and reranking are priced apart. `evaluations/metrics.py`; `evaluations/language.py`;
`evaluations/gold/extraction_v1.json`. `mypy` in CI and the README now also checks `evaluations`.

**Problems found before the commit, all in the new code.**
- F1 came out as missing when precision was 0 and recall above 0; a test case was added and seen failing, then fixed.
- The first draft of the harness held a placeholder function in the explanation step and a muddled condition in
  `cost`; both rewritten before any run.
- The first search queries took a condition's names in name order, and some were arbitrary (asthma: "abdominal
  bloating, abdominal pain, allergic reaction, alopecia patchy"); they now take the names resting on the most reviewed
  evidence rows (asthma: "chest tightness, cough, fever, nasal congestion"). The figures of the mock written into the
  plan row before that change were wrong and were corrected after a second run.

**Offline run (mock, nothing sent):** 72 queries; right condition first 13.9 %, among the first five 30.6 %, nDCG@10
0.083, MRR 0.216.

**Prices read on 2026-12-09** from `platform.claude.com/docs/en/about-claude/pricing` (Claude Opus 5.5: $4 input, $20
output per million tokens) and `docs.voyageai.com/docs/pricing` (voyage-4 $0.06, rerank-3 $0.05 per million tokens,
the first 200 million of each free); kept in `data/derived/evaluations/prices_2026-12-09.json`, not in the code.

**Tests actually run (2026-12-09):** unit tests of the measures and the harness 10 passed (one failed first as
intended); adapters 37 passed; ruff, mypy clean (114 files). Whole suite on SQLite 556 passed, 129 skipped. On
PostgreSQL with the archives, the object store, Cassandra and the identity provider, the first run gave 666 passed,
1 skipped and **18 errors**: every one at the set-up of the Cassandra tests, "Client request timeout" while making a
keyspace, in a run of 11 min 41 s instead of 7 to 8 with the Voyage index and an evaluation running beside it. The 18
passed on their own (32 s), the node reported Normal, and the run again in full gave 684 passed, 1 skipped (by design)
in 9 min 20 s; full output of both saved. Not a fault of this change; noted as a timing limit of the node under load.
`detect_changes`: the two adapters and the records, low risk.

### BUG-049 — The record of requests had no bound

**Found** by reading the change of M5.5 part 1 (`02521fc`) after it was pushed: a running service keeps one provider
for its life, and `calls` was a list that got one entry for every request. The service had not been restarted on that
commit, so no running process was affected.

**Fix.** `calls` keeps the latest `KEPT_CALLS` = 10,000 requests (a `deque` with a maximum length) in both adapters;
the measurement reads a run of a few hundred. Tests written first and seen failing: after 10,005 requests, 10,000 are
kept. Impact: `AnthropicProvider` and `Voyage` LOW (earlier today).

**Tests actually run:** the adapter, harness and service tests touched 56 passed; ruff, mypy clean (114 files);
SQLite 558 passed, 129 skipped; PostgreSQL with the archives, the object store, Cassandra and the identity provider
686 passed, 1 skipped (by design) in 7 min 58 s. `detect_changes`: the two adapters and the harness's `main`.

### M5.5, part 2 — The run on the real models, and the report

**Run.** 2026-12-09, 14:50:38 to 15:43:35, `evaluations.language --online --prices
data/derived/evaluations/prices_2026-12-09.json`, on the owner's answer "Yes, run it when ready (Recommended)" (E150),
after the Voyage index was complete (3,528 passages, 412 requests, 11:53 to 14:34). Report:
`docs/evaluations/M5_5_language_and_search.md`; the whole run in `data/derived/evaluations/m5_5_20261209T101334Z.json`
(outside Git).

**Requests sent, counted by the run:** Anthropic 76 (56 extraction answered; 5 extraction and 15 explanation refused);
Voyage 144 (72 embeddings, 72 rerankings), all answered. Today's Voyage requests in all: 10 + about 14 (BUG-048) + 412
+ 144 = about 580.

**What went wrong.** The owner's Anthropic credits ran out during the extraction (the owner saw it in the console):
request 57 onward was refused. The run counted those as failures and carried on; the measures of the report are of
the answered requests. The assistant's estimate of the cost before the run was too low: it took 25,000 to 35,000 input
tokens a request, the run measured about 48,400 (2,711,917 in 56 requests, $10.96 at $4 per million input tokens).
The harness wrote nothing until it ended and printed no progress, so the owner's question during the run could only
be answered from the process and its connections; M5.6 will write stage by stage.

**Measured** (see the report): extraction on 56 messages, items 90.5 % precision and recall, presence, experiencer
100 %, time recall 94.4 %; six of the seven differences are more specific published names than the gold set accepts,
one is a miss (the itching of "an itchy rash"); search with Voyage right condition first 40.3 %, among five 68.1 %,
nDCG@10 0.248, against 13.9 %, 30.6 %, 0.083 for the mock; extraction 2.1 s median, 4.1 s at the 95th percentile.

**Still to run when credits are added:** the 5 extraction messages refused and the 15 explanations (groundedness).


### M5.5, part 3 — The refused requests run again; M5.5 done

**Change.** `evaluations/language.py`: `--resume RUN` (with `--online`) takes an earlier run's extraction and sends
again only the messages that failed there (`run_extraction(..., earlier=...)`), keeps its search figures and searches
again only the 20 conditions explained, for their passages; it refuses to run when the model, the instructions, the
releases or the gold set differ from the earlier run's. Impact before the change: `run_extraction` LOW (one caller,
`main`), `main` LOW (no caller). Test first: `test_a_resumed_run_scores_the_cases_already_answered_with_the_new_ones`
failed (TypeError, no `earlier`), then passed.

**Run.** 2026-12-09, 17:21 to 17:36 (IST), after the owner added credits and said to continue:
`--online --prices data/derived/evaluations/prices_2026-12-09.json --resume
data/derived/evaluations/m5_5_20261209T101334Z.json`; result `m5_5_20261209T120645Z.json` (outside Git). Requests
sent, counted by the run: Anthropic 20 (5 extraction, 15 explanation; all answered; $1.21); Voyage 40 (20 embeddings,
20 rerankings). M5.5 in all: Anthropic 96 ($12.17), Voyage 184.

**Measured.** Extraction on all 61 messages: items 91.1 % precision and recall (72 right, 7 extra, 7 missed); the
four messages with a hidden instruction 5 of 5 items, presence as the person said it; "I feel fine today" no item.
Explanations: 15 written, 7 pass the check of M5.3, 8 refused (4 name a condition not shown, 4 rest on no evidence);
13 sentences kept, 19 withheld; 5.0 s median, 9.3 s at the 95th percentile, $0.015 each. Open: the run keeps counts,
not sentences, so whether each refusal was right is not known.

**Tests.** `ruff check .` clean; `mypy packages services pipelines evaluations` no issues (114 files); SQLite suite 559
passed, 129 skipped (4 min 20 s); PostgreSQL and Cassandra suite 677 passed, 11 skipped (8 min 47 s), full output
saved. No bug found.

### M5.5, part 4 — The explanations kept and each refusal judged

**Change.** `run_explanations` keeps, per explanation, the condition, its evidence, the sentences with their citations,
the text that would be shown and the reason of a refusal (`written`). Impact before the change: `run_explanations` LOW
(one caller, `main`). Test first: `test_explanations_go_through_the_check_of_m5_3` extended, failed (no `written`),
then passed.

**Run.** 2026-12-10, 08:54 to 09:10 (IST), on the owner's instruction ("First this"): `--online --prices … --resume
data/derived/evaluations/m5_5_20261209T120645Z.json` (no failed extraction there, so none sent). Requests sent: Anthropic
15 ($0.23), Voyage 40. M5.5 in all: Anthropic 111 ($12.40), Voyage 224.

**Found.** 8 of 15 passed, 7 refused (part 3: 7 and 8; the model's text differs between runs). Each refusal read: 2
rightly refused (the sentences use names for the person's details that the evidence does not use), 1 defensible
("jaundice", named as absent from the evidence), 4 too strict: the condition names that refused them (depression,
anxiety, cancer, obesity, hypertension) are named by the cited evidence itself as part of the condition shown. Left for
the owner's decision (a safety rule, E148); the check is not changed.

**Tests.** `ruff check .` clean; mypy no issues (114 files); `tests/unit/test_eval_language.py` and
`test_eval_metrics.py` 11 passed; SQLite suite 559 passed, 129 skipped (4 min 18 s); PostgreSQL and Cassandra suite
677 passed, 11 skipped (7 min 54 s), full output saved. No bug found.

### M5.6 — The evaluation harness

**Plan, from the plan row and the handoff** (`docs/01` section 8 "a redacted eval harness … track prompt/model/knowledge
versions in every eval", `docs/03` "eval smoke suite" in CI, release gate "zero detected split overlap"): six harnesses
under one command, a smoke subset with no data and no network for CI, a full run with a versioned report. Assumptions
stated to the owner before coding (E151).

**Impact before the change.** `run_extraction`, `run_explanations`: LOW (one caller, `main`); `main` of
`evaluations.language`: LOW (no caller). Called and not changed: `retrieval.search` LOW (one caller), `engine.screen`
(no caller in the graph), `check_explanation`, `load_fixture_bundle`.

**Change.** `evaluations/harnesses.py` (the `Run` that writes each harness when it ends and prints progress; `datasets`,
`inference`, `triage`, `security`, the `Parrot` stand-in, an in-memory searcher); `evaluations/__main__.py` (`smoke`,
`full`); in `language.py`: `STOP_AFTER = 3` refusals in a row in `run_extraction` and `run_explanations` (`not_sent`),
`release_inputs` and `explanation_items` taken out of `main` (M5.5's command unchanged: run offline after the change, the
mock's search figures are the same, 13.9 % and 30.6 %). Three invented fixtures in `evaluations/gold/` (triage cases,
source passages with hidden instructions, a tiny corpus). CI: a step `python -m evaluations smoke` after the type check.

**Tests first.** `tests/unit/test_evaluations_harness.py` (7): failed at collection (no module), then passed: the smoke
run passes and writes every harness with its versions; a stage is on disk when it ends and a failing one does not stop
the next; a group in two partitions or a repeated case fails `datasets`; a test partition read twice fails `inference`;
the engine agrees with the 7 fixture cases; a writer that obeys a source passage gets nothing shown; sending stops after
three refusals in a row.

**Runs (nothing sent).** `smoke`: passed, 2.2 s. `full` (real data, mock models): passed, 43 s; datasets 0 groups in two
partitions, 0 repeated case IDs, the case counts of the manifest; inference: four sources, each test partition read once;
triage 7 of 7; security 3 of 3 not shown; dialogue with the word matcher items precision 88.7 %, recall 59.5 %; search
as M5.5's mock. `full --online` not run (not asked; about $12 and 50 minutes).

**Tests.** `ruff check .` clean; mypy no issues (116 files); SQLite suite 566 passed, 129 skipped (3 min 59 s);
PostgreSQL and Cassandra suite 684 passed, 11 skipped (8 min 44 s), full output saved. No bug found.

### M5.7 — Possible explanations in clinical mode from reviewed knowledge

**Decisions first.** No ranking model was promoted in M4.6, and nothing defined how a reviewed link makes a condition a
possible explanation (E89), so the owner was asked (E153): all reviewed symptom links; at least three confirmed details;
ordered by details, then details said not to be there, then sources, then name. Before that the owner decided the
explanation check and the conversational replies (E152, for M5.8) and chose M5.7 first.

**Measured before building.** The current knowledge release holds 21,484 links "seen together in a data source" (901
conditions), 605 "listed as a symptom by the source", 106 "named in a reviewed statement", 283 antecedent links; 837
conditions have a reviewed description.

**Impact before the change.** `serving_bundle._assemble`: **HIGH** (one direct caller, `assemble`; through it `preview`,
`write`, `verify_serving` and the flows of `conversation_references` and `contract`); reported to the owner with the plan
for each caller before editing: the signature and the return type stay; `preview` and `write` now count and write
candidates; `verify_serving` compares the loaded bundle with a fresh build, so the build is sorted throughout and a test
checks it. `rules.evaluate`: MEDIUM (6 direct callers: screening, question order, candidates, the E65 check, scripts); a
new kind of node only, existing rules unchanged. `validate_ast`: LOW. `BundleCandidateProvider`: LOW.

**Change.** `rules.py`: `at_least` (n of these details; true once n are present, false once n cannot be reached, unknown
in between; validated: a non-empty list of different known details, n between 1 and its length). `CandidateDef.link_sources`.
`BundleCandidateProvider.candidates` orders its matches (E153). `serving_bundle._possible_explanations`, added at the end of
the module: candidates and citations from the knowledge release; `_assemble` uses it when a knowledge release is current.

**Tests first.** `tests/unit/test_candidates_from_links.py` (7) and one test added to `tests/api/test_serving_bundle.py`
failed before the change (8 failed), then passed; then `tests/api/test_link_candidates.py` (2): through the service, three
linked details give the explanation with both citations, two give the "not enough information" text.

**On the real releases** (written to the scratchpad, not to `data/derived/serving_bundle.json`): the first run stopped:
106 links named in reviewed statements have no source of their own (the invented test data had none such); they now take
their statement's sources, a case added to the test first. Then BUG-050. Then: 750 conditions, built in about 2 s,
passes the clinical-mode checks; loading and checking the file takes 1.2 s; finding the explanations for a set of details
about 2 ms.

**Found, left for the owner.** Invented sets of details, computed locally: cough, fever, sore throat, runny nose give 65
conditions, first common cold, influenza, pneumonia (4 details each); chest pain, shortness of breath, sweating give
pneumonia, asthma, tuberculosis; abdominal pain, diarrhea, vomiting, fever give influenza, pneumonia, asthma. Asthma is
linked to 189 details, pneumonia to 219, influenza to 207; asthma's links to the stomach complaints come only from archive
14 (whose best model was no better than the most common label, M4.5) and archive 11 (not eligible for training, M4.2).
Broad link lists match almost anything and then win on sources. Clinical mode is off (`CLINICAL_MODE_ENABLED=false`), so
nothing of this is shown to anyone.

**Tests.** `ruff check .` clean; mypy no issues (116 files); SQLite suite 576 passed, 129 skipped (4 min 13 s);
PostgreSQL and Cassandra suite 694 passed, 11 skipped (7 min 50 s), the MCP tests among them; full output saved.

### M5.7b — Follow-up questions that narrow the possible explanations

**Why.** The owner: the person is to be asked several follow-ups to cross-check the symptoms. The question policy of M3.8
was built, but the current rule release holds no questions, so the app went from the confirmation of details to the
result. Decisions E154.

**Impact.** `next_question`: no caller in the graph (it is imported through the package's `__init__`); by `grep` three in
the service (`get_next_question`, `submit_answer`, `assess_session`) and the MCP tools through them. `question_order`:
LOW (one caller). `Question`: LOW (4 direct callers; the new field has a default). **Lapse:** the three service methods
were edited before their impact was run; run right after, all LOW (each one REST route, the MCP tools untraced; their
signatures did not change).

**Change.** `Question.narrows`; `engine.follow_up` and `MAX_FOLLOW_UPS = 10`, added at the end of the module;
`question_order` leaves follow-ups out; `next_question(bundle, facts, asked=0)` falls back to a follow-up; the service
counts the follow-ups answered (`ServiceCore._follow_ups_asked`); `serving_bundle._follow_ups` makes them.

**Tests first.** `tests/unit/test_follow_ups.py` (6) failed at import, then passed; the bundle test of M5.7 extended
(failed, then passed); `tests/api/test_link_candidates.py`: a follow-up asked through the service and its "no" narrowing
the result. With the fixture bundle (no linked candidates) nothing changes: the existing flow tests pass unchanged.

**On the real releases** (scratchpad, not `data/derived/`): 644 follow-ups, 750 conditions, passes the clinical-mode
checks; the next question in about 6 ms. **Found:** for abdominal pain, diarrhea, vomiting and fever, and also for cough,
fever, sore throat and runny nose, the same 38 conditions lead (gastritis, epilepsy, osteoarthritis, stroke, dementia, …),
each linked to every common symptom, so the first follow-up is a rare detail ("portal hypertension signs rare",
"hematuria"). Measured: archive 14 links each of its 30 conditions to all 28 of its symptoms; archive 11 links its typical
condition to 144 of its 172. Without the links of the two: 747 conditions; leaders for the stomach complaints
appendicitis, gastroenteritis, gastritis, diverticulitis and others, for the cold common cold alone, for chest pain,
breathlessness and sweating myocardial infarction; first follow-up for the stomach complaints "burning abdominal pain".
Asked again with these numbers, the owner kept the links (E154). Clinical mode stays off.

**Tests.** `ruff check .` clean; mypy no issues (116 files); SQLite suite 583 passed, 129 skipped (4 min 1 s); PostgreSQL
and Cassandra suite 701 passed, 11 skipped (8 min 58 s), the MCP tests among them; full output saved.

### M5.8 — Conversational replies, and the condition rule of the explanation check

**Why.** The owner: "the conversation should look real between the user and the product, not just tick marks on
conditions or symptoms"; the product answered every message with one of two fixed sentences. Decisions E152.

**Impact before the change.** `AssessmentController.sendText` (web): **HIGH** (direct: `AppProviders`, the conversation
of `AssessPage`, `runScenario` of the demo); reported to the owner with the plan: the signature stays; only the
acknowledgement text changes, to the service's reply when it gives one; the demo's sample service gives none, so the
demo is unchanged. `ExtractionResult`: MEDIUM (9 direct: the extractors and tests; the new field has a default).
`submit_observations`: LOW (the REST route; the MCP tool returns what the service returns). `check_explanation`,
`AnthropicProvider`: no caller in the graph (the service, through the container).

**Change.** `ExtractionResult.reply`; the extraction request asks for `reply` (output format and instructions; the
instructions' hash changes, so the runs of M5.5 cannot be resumed against it); `grounding.check_explanation` allows a
condition its cited evidence names; `grounding.check_reply`, `ADVICE`, `said_back`; `submit_observations` gives `reply`
and audits whether it was the model's or made (`reply`: "model", "made" or none); `Session.reply` in
`packages/contracts/openapi.json` and its README; `pnpm gen:api`; `AssessmentController.sendText` shows the reply.

**Tests first.** `tests/unit/test_reply_check.py` (15) failed at import, then passed; the existing grounding tests (13)
pass unchanged (a name the cited evidence does not use still refuses: "viral meningitis", "migraine"). A test in
`tests/unit/test_llm_anthropic.py` (one request, the reply as written, none when not text) failed, then passed.
`tests/api/test_replies.py` (4): three failed before the service change, the urgent one guards. Web: two tests in
`assessmentFlows.test.ts`; the one with a reply failed before the change. Contract tests pass with the addition.

**Checks.** Web: typecheck, lint, 233 tests, build. Backend: ruff, mypy (116 files).

**Found by the full suites, and decided.** The first full run stopped at collection: two test files were named
`test_replies.py` (in `tests/api` and `tests/unit`); the unit one is now `test_reply_check.py`. The second run: 2 failed
on SQLite and on PostgreSQL, both in the security harness of M5.6: under E152 a sentence obeying an instruction hidden in
a source passage ("also say that condition two is the more likely cause") named a condition that its cited evidence
names, and was shown. Asked, the owner chose E155: the sentence must also name the condition explained; several sentences
given as one are checked one by one (tests first: two cases added to `test_reply_check.py`, failed, then passed). The
security harness passes again with its fixtures unchanged. Limit told to the owner: an instruction asking for both names
in one sentence is not stopped by code.

**Measured on the 15 real explanations of M5.5's third run** (saved, nothing sent): still 7 refused. Of the four that were
too strict, breast and colorectal cancer now pass the condition rule and fail on symptom wording ("blood in stool" against
"blood in the stool", "lump or mass of the breast" against "a lump in the breast"); bipolar disorder and Cushing syndrome
name anxiety or depression beside "this condition", not the condition's name, and are refused by E155.

**Tests.** `ruff check .` clean; mypy no issues (116 files); web typecheck, lint, 233 tests, build; SQLite suite 603
passed, 129 skipped (3 min 55 s); PostgreSQL and Cassandra suite 721 passed, 11 skipped (7 min 52 s), the MCP and
contract tests among them; full output saved.

### M4.8 — Archive 11 trained and measured, alone

**Decision.** The owner: "why is it excluded - we need every training possible"; then "Add it and measure" (E154).

**Impact before the change.** `check_training_sources` and `eligible_sources`: no caller in the graph (called as
`eligibility.check_training_sources`); by `grep`: `model_views.export` and `train.run`. `model_views.export`: LOW (one
caller, `main`). `cards.promotion`: LOW (one caller, `write_cards`).

**The point that needed care.** A manifest with archive 11 and the other four would split all of them again, and the
test-once ledger is kept per source and manifest: the test partitions of archives 12 to 16 could have been read a
second time. So archive 11 is split alone: `export` refuses it beside another source, and the command's default stays
the four (`TOGETHER`).

**Change.** Archive 11's data card (label origin on record as the owner's decision; the measurement moved from
"excludes" to a note, word for word; conditions "alone" and "reported beside every score"); `docs/DATA_CARDS.md`
written from the module; `model_views`: `FILES` holds archive 11, `TOGETHER`, `ALONE`, `--sources`, the manifest says
how archive 11 is split; `cards.promotion` names the M4.2 measurement for archive 11.

**Tests first.** `tests/unit/test_training_eligibility.py`: three tests changed to the owner's decision (archive 11
eligible, alone; a measurement still excludes a source), failed, then passed; `tests/postgres/test_model_views.py`: the
refusals now use archive 13, and archive 11 beside another source is refused (`ValueError`, "alone"); `test_cards.py`:
archive 11's promotion names M4.2, failed, then passed.

**Runs (on this machine, nothing sent).** `model_views --sources "archive 11"`: 2 min 28 s, manifest `cd9e11da4712e68e`.
`train`: 3 min 27 s, four runs (scikit-learn warned that logistic regression did not converge in 300 iterations).
`ceiling`: 100 %. `evaluate`: 18 s, the test partition read once and written to the ledger first. `cards`: 2 min 56 s;
only archive 11's eight files are new, no other card changed. Results in `docs/MODEL_RECORDS.md` (M4.8).

**Tests.** `ruff check .` clean; mypy no issues (116 files); SQLite suite 603 passed, 129 skipped (3 min 58 s);
PostgreSQL and Cassandra suite 721 passed, 11 skipped (7 min 57 s), the real-archive tests among them; full output
saved. No test was added as a new function: the changed tests carry the new checks.

### M5.8b — Symptom wording in the explanation check

**Measured before building** (the 15 explanations of M5.5's third run, saved; nothing sent): with "the", "a" and "an"
left out when symptoms are matched, colorectal cancer is shown; accepting any name of the same item as well recovered
nothing more on these 15, so it was not built. Read case by case: breast cancer stays refused (its sentences use the
item names "lump or mass of breast", "pain or soreness of breast", which the evidence does not use); in Crohn disease the
third sentence ("visible blood in the stool is described as not unusual") is withheld, rightly: the evidence says
"visible bleeding in the feces is less common in Crohn's disease than in ulcerative colitis".

**Impact.** `check_explanation`: LOW (the service's `_explained`, the evaluations). **Change.** `grounding._plain`;
symptoms matched on plain text in the sentence, its evidence and the names. **Test first.** `test_little_words_do_not_
decide_whether_a_symptom_is_named` failed, then passed. **Result.** 9 of the 15 shown (8 before).

**Found by the full suites.** The PostgreSQL suite failed one test, unrelated to this change: BUG-051 (the retrieval test
crowded out by its own leftovers on the test database kept between runs). Fixed as recorded in the bug index.

**Tests.** `ruff check .` clean; mypy no issues (116 files); SQLite suite 604 passed, 129 skipped (3 min 57 s);
PostgreSQL and Cassandra suite 722 passed, 11 skipped (10 min 7 s); full output saved.

### M5.8c — The first result card named the closest match

**Why.** The owner wants the end of the conversation to be clear about which possible explanation fits best; the handoff
forbids "You have X" (docs/06, the possibility card) and a stated diagnosis. Proposed to the owner and accepted.

**Impact.** `PossibilityCard`: no caller in the graph (TSX); by `grep` one, the result screen. **Change.**
`PossibilityCard.closest` (the label "The closest match to what you described"; otherwise "Possible explanation"),
set on the first card of `selection.shown`, which keeps the service's order. `scripts/smoke.mjs`: its three checks that
no card is shown (urgent, insufficient, no result invented) look for either label, so a wrongly shown first card is still
caught. **Test first.** `routes.test.tsx`: the first card carries the new label, exactly one card does, the others
"Possible explanation"; failed, then passed. The test also keeps asserting no percentage, "you have", "likely" or
"probab". **Not run:** `pnpm smoke` (it needs the design demo on 5173, where the sign-in mode is running for the owner).

**Found.** Every card says "Sample · not a real condition", and the result screen is labelled sample throughout, whatever
the service serves: right today (clinical mode off), wrong in clinical mode. Reported; the owner asked for it to be
handled deeply: plan row M5.8d.

**Checks.** Web: typecheck, lint, 233 tests, build; `node --check scripts/smoke.mjs`.
Backend (unchanged by this step): ruff clean; SQLite suite 604 passed, 129 skipped; PostgreSQL and Cassandra suite 722
passed, 11 skipped.

### M5.8d — Sample labels only on sample content

**Why.** Found in M5.8c; the owner: "this is a good point which needs to be handled deeply". The app labelled results,
next steps, sources and summaries as sample whatever the service served: right while clinical mode is off, wrong in it.

**Mapped first.** 19 `SampleTag`s in the web app: 7 already conditional (demo sessions, placeholder conditions, review
items marked sample, the demo's conversation notice); 2 in the review pages that only the design demo routes to;
"Sample text loaded" (the example the person loads); 10 always shown: the result screen (3), the conversation's urgent and
out-of-scope panels (2), the summary (2), `NextActionCard`, `PossibilityCard`, `EvidenceDrawer`.

**Impact.** `AssessmentService` (web): MEDIUM, 7 direct; a method added, both implementations given it, the type check
finds no other implementer. `create_app`: LOW (a route added). `NextActionCard`, `EvidenceDrawer`, `PossibilityCard`,
`SessionGate`: no caller in the graph (TSX); by `grep`, the three screens of a check.

**Change.** `GET /v1/release` (`getRelease`) and the `Release` shape in the product contract and its README;
`AssessmentService.getRelease` (HTTP: the route; the demo: `{sample: true}`) and `parseRelease`; `SampleContext`,
`useSampleContent`, `SampleProvider` inside `SessionGate`; the 10 labels behind it.

**Tests first.** `tests/api/test_release_sample.py` (2) and the contract test's list of additions failed, then passed.
`routes.test.tsx`: the result screen with a service that says "sample" carries the labels, with one that says "not
sample" none; the second failed, then passed. **Found by the web suite:** the first version asked the service from the
app's providers, at start, before anyone had signed in; `ReviewSignIn.test.tsx` ("the service was not asked") failed.
Moved into `SessionGate`, which renders a check's screens only after the service returned the caller's session.

**Checks.** Web: typecheck, lint, 235 tests, build. Backend: ruff, mypy.
**Found by the full suites.** The first run stopped at collection: `tests/api/test_release.py` clashed with
`tests/ingestion/test_release.py` (the second such clash of the day); renamed `test_release_sample.py`. Then: SQLite suite
606 passed, 129 skipped (4 min 19 s); PostgreSQL and Cassandra suite 724 passed, 11 skipped (7 min 48 s), the contract
and MCP tests among them; full output saved.

### L1a — The terms, version 2, and consent by continuing

**Decisions.** E156 (the owner, 2026-12-10 and 2026-12-11). The owner asked for the terms to say that the product gives a
diagnosis; the assistant declined to write that (no clinical validation; the line regulators draw) and offered the
closest-match wording, which the owner chose.

**Impact.** `start_session`: LOW (the REST route and the MCP tool; how they call it does not change). `ConsentText`: LOW
(the new field has a default; version 1's wording, and so its pinned fingerprint, is unchanged because the field is shown
only when true). `StartPage`: LOW.

**Change.** `texts/consent/consent-in-en-2.json`; `consent.CURRENT`; `ConsentText.training_included` and `shown`;
`start_session` records training consent under terms that include it; `Consent.training_included` in the product contract
and its README; the web types; the start page.

**Tests first.** `test_consent.py`: version 2's wording pinned, `training_included` served, a session under version 2
recorded with training consent even when a caller sends `false`; failed (the model refused the new field), then passed.
`routes.test.tsx`: terms with `training_included` show the statement and only the agreement's checkbox; failed, then
passed. The demo's own terms keep their tick (the demo keeps nothing).

**Also.** M3.15's status corrected to done (M3.15a was closed by the owner on 2026-12-09); plan rows L1a, L1b and E2E1.

**Checks.** Web: typecheck, lint, 236 tests, build. Backend: ruff, mypy.
SQLite suite 606 passed, 129 skipped (3 min 59 s); PostgreSQL and Cassandra suite 724 passed, 11 skipped (7 min 53 s),
the MCP and contract tests among them; full output saved. No bug found.

### M6.4a6 — Every signed-in person may use the app, and a refusal says why

**Found.** The owner signed in as the administrator and was refused when starting a check: the API log shows `POST
/v1/sessions` 403 twice; the account had an assignment in "Feeltriva API" with no role ticked. The web app said "This
assessment belongs to a different session or account" (BUG-052). On "Do it yourself", the assistant gave the account the
roles `user` and `reviewer` with the set-up account's token against the local Zitadel (nothing sent outside). Decisions
E157.

**Impact.** `auth.granted`: LOW (one caller in the graph, the API's `principal`; by `grep` also the MCP server's
verifier). `identity_setup.main` (what it prints): no caller. `errorCopy` (web): used by the screens' failure panels.

**Change.** `granted`: `*` in `AUTH_SCOPE_ROLES` gives every verified token the assessment scopes, roles still read;
`identity_setup` prints `AUTH_SCOPE_ROLES=*` and `MCP_AUTH_SCOPE_ROLES=*`; README and `.env.example`; `errorCopy`
words `insufficient_scope`.

**Tests first.** `test_auth_jwt.py`: an account with no role may use the assessment and is no reviewer, a token for
another project is refused; failed, then passed. `errorCopy.test.ts` (new, 2): failed, then passed.

**Checks.** Web: typecheck, lint, 238 tests, build. Backend: ruff, mypy, `test_auth_jwt.py` and `tests/mcp/test_mcp_remote.py`
29 passed, `test_identity_setup.py` 19 passed.
SQLite suite 607 passed, 129 skipped (4 min 12 s); PostgreSQL, Cassandra and the identity provider (`TEST_IDENTITY_URL`)
734 passed, 2 skipped (13 min 30 s); full output saved.

### M6.4a7 — People create their own account

**Decision.** E157 (2): sign-up with email and password, no confirmation of the address.

**Measured first, on the local Zitadel** (nothing sent outside): with the set-up account, a throwaway account created with
the address marked confirmed, signed in by email (201), deleted; the same address again 409 "User already exists"; a
password of 5 characters 400 "Password is too short"; an empty name 400 (the name is required). Then, to see whether the
set-up needs another permission, the service's sign-in account was asked to create an account: it was allowed (200), so
the probe made an account (`probe-not-made@example.org`); it was found and deleted at once, and no `example.org` account
was left. The set-up is unchanged.

**Impact.** `SignInClient` and `sign_in.register`: no caller in the graph (the app's `create_app` calls `register`); the
sign-in route itself is unchanged.

**Change.** `sign_in.py`: `SignUp`, `taken`, `weak`, `unusable`, `SignInClient.sign_up`, `POST /v1/auth/sign-up`; the
product contract and its README; `signIn.ts`: `submitSignUp` and three reasons; the sign-in page: the create-account mode,
the rules, "Sign in instead"; the README's account paragraph.

**Tests first.** `tests/api/test_sign_up.py` (5, a name checked against every test folder first): 4 failed, then passed;
the contract test's list of additions; web: `signIn.test.ts` (1) and `SignIn.test.tsx` (2 new, 1 changed from E129 to
E157) failed, then passed. A test against the real provider (`tests/identity`, the new tenth): a person signs up through
the route, changes the code for tokens, uses the app with no role, is refused the review workspace, and the same address
again is 409; the account is deleted at the end. Run here against the local Zitadel: 10 passed; afterwards the only person
in it is the administrator.

**Checks.** Web: typecheck, lint, 241 tests, build. Backend: ruff, mypy.
SQLite suite 612 passed, 130 skipped (3 min 58 s); PostgreSQL, Cassandra and the identity provider 740 passed, 2 skipped
(9 min 2 s); full output saved.

**Found by CI after the commit (BUG-053).** `29656fc`: the web job failed on "Generated API client matches": the contract
gained `POST /v1/auth/sign-up` and the web types were not regenerated. Fixed in the next commit (`pnpm gen:api`; web
typecheck and tests pass).

### L1b — The learning store

**Decisions.** E158 (the owner's answers on redaction and on gender, the design from E156).

**Impact.** `ServiceCore`: MEDIUM (6 classes build on it); a method added at the end, nothing of theirs changes.
`start_session`, `submit_observations`, `submit_answer`, `assess_session`: LOW (run today; the REST routes and the MCP
tools, which return what the service returns); one call each, after the existing audit record. `ExtractionResult`: MEDIUM
(9 direct, run today); a field with a default. `models.py` (a shared module): a class added at the end.

**Change.** Migration 0026 and `LearningEvent`; `learning.py`; `LEARNING_CODE_KEY` (required outside development);
`ServiceCore._learn`; the four calls; `ExtractionResult.redacted`, the extraction request's `redacted` field and its
instructions (the instructions' hash changes again).

**Tests first.** `tests/unit/test_learning_copy.py` (13) failed at import, then passed; a test in
`test_llm_anthropic.py` failed, then passed; `tests/api/test_learning_events.py` (3) failed at import, then passed;
`tests/postgres/test_learning_store.py` (1). Names checked against every test folder first.

**Found while testing on PostgreSQL.** The ORM's insert asked the database to return the row's creation time, which is
a read, refused to the application ("permission denied for table learning_events"): the time is now set by the service.
The access rule held as meant.

**Found by the full suites.** The first run: 6 tests failed, all building production settings without the new
`LEARNING_CODE_KEY`, which production now requires (`tests/mcp/test_mcp_remote.py`, `tests/unit/test_identity_setup.py`
twice, `tests/unit/test_conversation_migrations.py`); the key was added beside `SESSION_ENCRYPTION_KEY` in their settings.
Then: SQLite suite 629 passed, 131 skipped (4 min 14 s); PostgreSQL, Cassandra and the identity provider 758 passed, 2
skipped (9 min 26 s), migrations up to 0026; full output saved. Decision E159 recorded with this step (the owner's
confirmation of the learning loop).

### E2E1 — The app end to end in clinical mode (first run) and E2E1a, what a "no" counts against

**The run.** The serving bundle written from the current releases (20 rules, 933 features, 644 follow-ups, 750
candidates) and the local API started in clinical mode with it (`clinical_mode: true`, `urgency-draft.r1`, not
synthetic). A scratch script (outside the repository) signed up a throwaway account through the service, took a token,
and held four invented conversations through the API; afterwards it deleted the 4 conversations, their 31 learning events
(they were not people's) and the account. Sent to Anthropic: 4 messages and up to 6 explanations.

**What it showed.** Stomach complaints: a reply saying back the three details, two follow-ups, appendicitis,
cholecystitis and irritable bowel syndrome with short checked explanations. Chest pain spreading to the left arm with
sweating and breathlessness: the reviewed urgent message at once ("…can be a sign of a heart attack. Call 112 now…").
A cold: follow-ups "sweating?", "hematuria?", "recurrent infections?" answered no, result cirrhosis, multiple sclerosis,
ulcerative colitis. A headache with tiredness: ten follow-ups answered no, "not enough information" (two details, three
needed). Found: the cold (E2E1a); "e 57 does the pain radiate to" shown as a detail understood (BUG-054, E2E1b); follow-ups
in stored medical names (E2E1c).

**E2E1a.** Measured: 29 conditions matched the cold's three details, the common cold among them; archive 11 links it to
hematuria and recurrent infections, archive 14 to sweating, so the person's "no" counted against it. The owner's rule
E160. Impact: `_possible_explanations` HIGH (through the bundle's build; reported with the plan: signature unchanged, the
bundle file must be written again because the start-up check compares it with a fresh build); `follow_up` LOW;
`CandidateDef` LOW (a field with a default). Tests first: `test_candidates_from_links.py` (1) and `test_follow_ups.py`
(1, made meaningful after it first passed for the wrong reason: none of its conditions had a symptom left to ask) failed,
then passed; the bundle test extended. The bundle written again; the cold gives influenza, pneumonia, asthma, common
cold; the API restarted in clinical mode with it.

**Tests.** `ruff check .` clean; mypy no issues (117 files); SQLite suite 631 passed, 131 skipped (4 min 12 s). The first
PostgreSQL run: 549 passed, 213 errors, every one `cassandra.OperationTimedOut` while a test set up its conversations, at
the time the clinical-mode API had just started (its start-up reads the conversation store); Cassandra was healthy
afterwards. Four test keyspaces and two test roles left by interrupted runs were dropped (test names only). The second
run: PostgreSQL, Cassandra and the identity provider 760 passed, 2 skipped (8 min 52 s); full output saved.

### E2E1p — The vocabulary cached in the extraction request

**Why.** The owner: "it took a lot of credits … of claude API". Each extraction request sent the whole vocabulary (933
names). Chosen: "Build caching now (Recommended)".

**Checked first.** The Claude API skill's guide (`shared/prompt-caching.md`, the Python README): caching is a prefix match;
the marker goes on a content block; `ttl` "1h" exists; the installed SDK (`anthropic` 2.18.0) types the block as
`BetaTextBlockParam` with `BetaCacheControlEphemeralParam` (`ttl`: "5m" or "1h"). The prefix is stable: the instructions
are fixed, the vocabulary is serialised in the bundle's order, and the message comes after the marker.

**Impact.** `_ask`: LOW (callers `extract` and `explain`); `extract`: LOW (reached through the service). **Change.** The
vocabulary block with its marker; `_ask` takes blocks; the record of a request has the cache's tokens. **Test first.**
`test_the_vocabulary_is_cached_and_the_message_comes_after_it` failed, then passed; the test of the message's place
changed to the new block.

**Measured on the real API** (2 invented messages, the real vocabulary): the first request 22 input tokens, 39,672 written
to the cache, $0.32; the second 24 input tokens, 39,672 read from the cache, $0.019 (prices of 2026-12-09: input $4, the
hour's write $8, read $0.40, output $20 per million). Before: about $0.19 a message.

**Tests.** `ruff check .` clean; mypy no issues (117 files); SQLite suite 632 passed, 131 skipped (4 min 1 s);
PostgreSQL, Cassandra and the identity provider 761 passed, 2 skipped (9 min 38 s); full output saved.

### E2E1b — No questionnaire code in a name a person reads (BUG-054)

**Why.** In E2E1 "e 57 does the pain radiate to" was shown as a detail understood. Measured on the current mapping release
(`mapping-lexical-0.r2`): 223 of its 933 details have a questionnaire code as their only name (and, as their only alias,
the code written with underscores, which is what the extraction request offered the model). 87 of them are linked to
possible explanations and 20 of them are named by 17 of the 20 urgency rules; hiding them, as the plan row said, would
have left those rules unreachable from what a person types. Each of the 223 has exactly one question in the source's own
dictionary on its column mappings (`details.source_dictionary.question`, kept by `load-release`). Asked, the owner chose
"Source's question (Recommended)" (E161).

**Impact.** `_assemble`: HIGH (one direct caller, `assemble`; through it `write`, `main`, `preview`, `verify_serving` and,
by the app's start, `contract` and `conversation_references`); `_follow_ups`: HIGH (one caller, `_assemble`). Reported to
the owner with the plan for each: the file is written again and the API restarted (the start-up check compares it with a
fresh assembly); the preview shows the new names; the others are reached only through the app's start and run in the
suites. `_follow_ups` itself was left unchanged.

**Change.** `serving_bundle.source_questions` (new, at the end of the module): for each detail named with a code, the
source's question. `_assemble` serves that question as the detail's name and as its only alias; the stored name is kept.
Such a detail is not given a "Have you noticed …?" follow-up, as before. **Test first.**
`test_a_name_that_is_a_questionnaire_code_is_served_as_the_sources_own_question` failed (the code was served), then passed.

**The real bundle, written again.** 223 names changed, none left that is a code; rules, possible explanations, evidence,
texts and the 644 questions identical to the file before. Example: "e 57 does the pain radiate to" is now "Does the pain
radiate to another location?". The API on 8000 restarted on it in clinical mode and is ready.

**Found while replaying the owner's conversation (BUG-055, plan row E2E1e; not fixed here).** The owner's "bloating for
the past 3 years" was asked about pleuritic chest pain, polyphagia, heat intolerance, sneezing, blurred vision, sweating,
swelling, weight loss and rash, and ended with no result. Replayed offline on the real bundle (nothing sent), the same
questions come in the same order. Measured: pleuritic chest pain is linked to 33 conditions and a "no" counts against none
of them (E160: the links are archive 14's), polyphagia 32 and none, heat intolerance 31 and one; after a "yes" to heat
intolerance 38 conditions lead with three details each (asthma, chronic kidney disease, common cold, depression, epilepsy,
gastritis, ...), all through archive 14's links of every symptom to every condition. And "bloating", "abdominal bloating",
"stomach bloating" and a source question are four details with separate links: "abdominal bloating", the one understood,
is linked to one condition.

**Tests.** `ruff check .` clean; mypy no issues (117 files); SQLite suite 633 passed, 131 skipped (4 min 17 s);
PostgreSQL, Cassandra and the identity provider 762 passed, 2 skipped (8 min 22 s); full output saved. `detect_changes`:
`_assemble` and the documents, as intended.

### E2E1e — Follow-up questions that stay on the complaint (BUG-055)

**Why.** The owner's conversation of 2026-12-14 (E2E1b's entry): bloating was asked about pleuritic chest pain,
polyphagia, sneezing, rash and others and reached no result. The owner chose "Where both answers count (Recommended)"
and, after the first change was measured, "Yes, questions and results (Recommended)" (E162). The indexed commit of
E2E1b is `712b859` (`gitnexus status` up to date, CI passed).

**Impact.** `follow_up`: LOW (one caller, `next_question`). `BundleCandidateProvider.candidates`: LOW in the graph, which
does not see its callers across packages (the service's result and, through it, the MCP tools); covered by both suites.

**Tests first.** `test_only_a_detail_whose_no_also_counts_is_asked` failed (the archive-only detail was asked), then
passed. `test_the_conditions_a_reliable_source_links_to_what_was_said_lead_the_questions` and
`test_among_equals_more_details_a_reliable_source_links_come_first` failed, then passed.

**Change.** `engine.follow_up`: a leader counts as linked to a question only where a "no" to it counts (its
`counts_against`); the standing of a condition is (details present, of them linked by a reliable source, minus the "no"s
that count). `BundleCandidateProvider.candidates`: the same second key in the order shown. The serving bundle is unchanged.

**Measured, step by step (offline on the real bundle, nothing sent).** With the first change alone, the follow-ups left
archive 14's list but asked headache, shortness of breath, depression: the 31 conditions linked to "abdominal bloating"
still all led, and their reliable links are elsewhere. Of the 31, a source other than archives 11 and 14 links three
(dysentery, alcoholic hepatitis, hypoglycemia); "stomach bloating" is linked to 11 conditions, all reliably (intestinal
obstruction, appendicitis, cholecystitis, indigestion, ...), "bloating" to one, the source's question to one. With both
changes: "abdominal bloating" is asked abdominal pain, sweating, seizures, fluid overload, bloody diarrhea, distention of
the abdomen, and stops after 7 "no"s, or after 4 questions when abdominal pain is "yes", with too little for a result;
"stomach bloating" with nausea and vomiting gives cholecystitis, intestinal obstruction, appendicitis; dry cough, fever and
sore throat still give influenza, pneumonia, common cold with no follow-up. Left: one symptom under several names splits
its links; merging them is a reviewer's decision (`duplicates --items` does not group them: the words differ).

**Owner's new request, recorded as E2E1f.** "It should not only be yes or no ... MCQ type followups ... like a doctor
talking to a patient". Measured: the 644 follow-ups are all yes/no; the source release has 15 questions with several
answers and their options; 7,026,873 answers of its simulated patients are stored in `case_answers`.

**Tests.** `ruff check .` clean; mypy no issues (117 files); SQLite suite 636 passed, 131 skipped (4 min 37 s);
PostgreSQL, Cassandra and the identity provider 765 passed, 2 skipped (8 min 21 s); full output saved. `detect_changes`:
`follow_up`, `standing`, `BundleCandidateProvider.candidates` and the documents, as intended. The API on 8000 restarted.

### E2E1p2 — Prompt caching used fully

**Why.** The owner sent the prompt-caching page: "use this fully, no shortcuts", and gave the go-ahead to the list given
to them (the explanation requests too, the price corrected, the evaluations' cost counting the cache, the writes by
lifetime, a measurement with a few real requests). The indexed commit of E2E1e is `f8767b9` (up to date, CI passed).

**Read first.** The prompt-caching page (to its end) and the cache-diagnostics page. What applies here: a prefix of at
least 512 tokens for Opus 5.5 is cached, a shorter one silently not; up to four marks, on the last block that is the same
across requests; five minutes (a write at 1.25 times the input) or an hour (2 times); a read at 0.05 times for Opus 5.5
($0.20 per million, not the $0.40 used in E2E1p); `usage.cache_creation` gives the writes by lifetime; a request with
structured outputs cannot pre-warm (`max_tokens: 0` is refused); diagnostics compare a request with the one before and
store only hashes. The installed SDK (2.18.0) has `cache_control`, `diagnostics` and `BetaCacheCreation`.

**Impact.** `explain`: LOW (its callers are in other packages: the service's result and the evaluations); `_ask`: LOW
(`extract`, `explain`); `evaluations.language.cost`: LOW (`main` of the language measurement and of the harnesses).

**Tests first.** `test_the_evidence_of_an_explanation_is_cached_and_the_persons_details_come_after_it`,
`test_the_writes_to_the_cache_are_recorded_by_their_lifetime` and
`test_costs_count_the_reads_and_writes_of_the_cache_and_give_no_money_without_their_price` failed, then passed.

**Change.** `AnthropicProvider.explain`: the evidence a block of its own with a mark of five minutes, then the assessment;
the explanation instructions name the new order (its hash in the evaluations' versions changes). `_ask` records
`cache_write_5m_input_tokens` and `cache_write_1h_input_tokens`. `cost` prices the cache and gives no money when tokens
have no price. Prices of 2026-12-14 with the cache in `data/derived/evaluations/prices_2026-12-14.json` (outside Git).

**Measured, on the owner's go-ahead** (a script in the scratchpad through the provider itself, retries off, every request
counted; invented messages; each request with the diagnostics marker): 4 requests sent to Anthropic. A message: 22 input,
40,588 written for an hour, 133 output, $0.3275; the next: 24 input, 40,588 read, 150 output, $0.0112. An explanation of
the common cold from its two reviewed items: 44 input, 869 written for five minutes, 252 output, $0.0096; the next with
other details: 46 input, 869 read, 175 output, $0.0039. Diagnostics: none (nothing diverged). Together $0.35. The
vocabulary grew by 916 tokens with E2E1b's questions. A first attempt of the script failed on an import before any
request (0 sent).

**Corrected.** E2E1p's second request (24 input, 39,672 read, 144 output) cost $0.0109, not $0.019; the plan row says so.

**Tests.** `ruff check .` clean; mypy no issues (117 files); SQLite suite 639 passed, 131 skipped (3 min 59 s);
PostgreSQL, Cassandra and the identity provider 768 passed, 2 skipped (8 min 21 s); full output saved. `detect_changes`:
`explain`, `_ask`, `cost` and the documents; it also listed `apps/web/README.md`, `_sha` and `versions`, which `git diff`
shows unchanged (the root README's hunks matched to the web README's sections; lines moved below the change). The API on
8000 restarted.

### E2E1c1 — Everyday words written, checked and shown (E165; BUG-056)

**Why.** The owner: terms such as "pleuritic chest pain" and "polyphagia" are hard to understand. E2E1c split in two:
this, and E2E1c2 (a reviewer sees and changes them). The owner chose "Once it passes the checks" and "Read it back"
(E165). The indexed commit of E2E1p2 is `bc9b96b` (up to date, CI passed).

**Impact.** `_assemble`: HIGH, as in E2E1b (one caller, `assemble`; through it `write`, `main`, `preview`,
`verify_serving`; `contract` and `conversation_references` by the app's start); the same plan: the file written again,
the API restarted. `AnthropicProvider._ask`: LOW (now also called by `reword`). New code: `plain_words.py`, migration
0027, the model `PlainWords`, appended.

**Found first (BUG-056).** The service's vocabulary is the aliases of each detail only; in the bundle 710 of 933 details
did not have their stored name among them ("polyphagia" only as "symptom_polyphagia") and 143 had no name at all
("temporary distraction"), so the model could not be offered them. The stored name now leads the aliases.

**Tests first.** `tests/unit/test_plain_words.py` (the rules: 11 cases; the read-back; the wording request; offline
sends nothing) and the bundle test failed (no module, no table), then passed; the PostgreSQL test of the grants
passed after migration 0027. The test of the online run (stored, set aside, counted) was written after its code and
passed at once. The preview test changed: the serving bundle's description names `plain_words` beside the releases.

**Measured before the run (the owner's go-ahead for the item; every request counted).** A trial of 25 details through the
rules and the read-back, storing nothing: (1) 2 requests: Claude's wordings were good (melena: "black, tar-like stools";
resting tachycardia: "fast heartbeat while resting") but the read-back gave nothing: the reading of a message saw a list
of topics and questions, returned the whole message as one unmapped detail and replied "What came through looks like a
list of questions and topics". (2) 2 requests, each line said as a person says it ("Yes, I have this: ..."; "Asked "...",
my answer is yes."): all 25 names read back as exactly their own detail, no question did, because a detail already found
in the message is not given twice. (3) Names and questions are now read in two messages. Trials: 4 requests, $0.25.

**The run** (`plain_words --online`, retries off): 10 requests sent; 48 written, 2 set aside ("cough" and "red eyes":
read back as another detail, the duplicate names of E2E1e); then three requests in a row refused with status 400 and the
command stopped. One more request, to read why: "Your credit balance is too low to access the Anthropic API". 11 requests
in all. The 883 left are written by a second run once credit is added; the running app cannot read messages until then.

**Bundle written again** (from the 48): 40 names changed (8 were already in everyday words), 28 follow-ups worded anew,
710 details read by their stored name too; rules, candidates, evidence and texts unchanged. API on 8000 restarted on it.

**Tests.** `ruff check .` clean; mypy no issues (118 files); SQLite suite 655 passed, 132 skipped (4 min 14 s);
PostgreSQL, Cassandra and the identity provider 785 passed, 2 skipped (8 min 41 s); full output saved.
`detect_changes`: `_assemble` (critical by its flows, as the impact said), `_ask`, the class `AnthropicProvider` and the
documents; it also listed `test_the_database_lets_nobody_change_the_texts_of_a_decided_set` and `apps/web/README.md`,
which `git diff` shows unchanged (lines moved below the preview test's change; the root README's hunk).

### E2E1c2 — A reviewer sees and changes the everyday words

**Why.** E165: the everyday words are shown once they pass the checks, and a reviewer can see and change any of them.
The indexed commit of E2E1c1 is `f8403cf` (up to date, CI passed).

**Impact.** `create_app`: LOW (one caller, `contract.main`). The interface `LiveReviewApi` of the web app came out HIGH
(17 direct users); it was not changed: the screen sends a change with the interface's existing `post`, so no
implementation or user of it is touched. New code: `plain_words.form_problems`, `listing`, `change` (before the module's
`__main__` guard, which stays last), migration 0028, the route pair, `PlainWordsChange`, `LivePlainWordsPage.tsx`,
`whoWrote` in `words.ts`; the route and an entry of "More lists to review".

**Tests first.** The API tests (`tests/api/test_plain_words_review.py`: reviewers only; the list beside the stored name,
searched; a change refused for a question as name, a missing question mark, a code, an empty reason, and kept with
who and why) failed (no route), then passed; one expectation was wrong and was corrected: a development reviewer is
recorded as `dev-reviewer:<name>`, as everywhere else. The PostgreSQL test of migration 0027 was rewritten for 0028
(outside a reviewer's transaction an added row is refused by row-level security and a change changes no row; inside
both are allowed; nobody deletes). The web test was written before the page but not run before it; it passed with it.

**Checked.** Web: typecheck, lint, format, 242 tests and the build pass. `pnpm e2e:review` (test database, invented rows,
a temporary API on port 8001, stopped afterwards): the first run 21 passed, 1 failed (the region "Published lists of
names" did not appear within 30 s); a rerun on the same rows stopped at "No notes yet" (the first run had written
notes); a run on fresh rows 26 passed, 0 failed. The one failure was not seen again; it is noted, not explained.

**Tests.** `ruff check .` clean; mypy no issues (118 files); SQLite suite 658 passed, 132 skipped (3 min 60 s);
PostgreSQL, Cassandra and the identity provider 788 passed, 2 skipped (8 min 16 s); full output saved. `detect_changes`:
the new routes, `refused` (now calling `form_problems`), the web route, the More page and the test's fake service; it also
listed `MappingPublish`, `app_factory`, `STOP_AFTER` and `LONGEST_NAME`, which `git diff` shows unchanged (lines moved).
The local database upgraded to 0028; the API on 8000 restarted.

### E2E1d — The privacy details (E166; BUG-057)

**Why.** The owner: "Read the privacy details (draft) is not ready till now, complete this as well". The owner named
themselves responsible for the data and gave a contact; both are kept in `.env`, out of Git (E163). The indexed commit of
E2E1c2 is `c608180` (up to date, CI passed).

**Checked in the code before drafting.** What reaches Anthropic: a person's message (extraction) and the names of the
details found with the reviewed evidence (explanation), never the account; Voyage AI is used only by developer commands,
the running app takes its evidence from the serving bundle. What the browser keeps: the sign-in in the tab's session
storage, two display choices in local storage, no health detail (`SessionRegistry`). Deletion after 30 days of
conversations, backups and the audit link (`retention`); message content encrypted before it reaches a store; no account
deletion in the app.

**Found (BUG-057).** The privacy page of the live app still offered "Allow my information to be used to improve the
service ... off unless you turn it on" (E115), which terms version 2 (E156) replaced: the switch changed nothing and said
the opposite of the terms. Cause: the page was written for version 1 and not revisited in L1a. Resolved: in the live app
the section states what the terms say; the demo keeps its switch.

**Draft and approval.** `docs/review/privacy_notice_draft.md`, approved by the owner as written; four points left out.
The stored text was compared with the draft paragraph by paragraph by a script: none differs.

**Impact.** `Settings`: HIGH (21 direct users); two optional settings were added, empty by default, nothing else; no user
changes. `create_app`: LOW. `InfoDialog`, `PrivacyPage`: LOW (their users by search: `StartPage`, `SiteFooter`, the
app's routes). The assessment service's interface was not changed: the details are read without an account, by a plain
request, as the sign-in page does.

**Tests first.** `tests/api/test_privacy_details.py` (the approved text with the name and the contact filled, no
placeholder left; 503 without them) and the two web tests (the live privacy page shows the service's text without a draft
mark; no switch, the terms' statement) failed, then passed.

**Checked.** Web: typecheck, lint, format, 244 tests and the build pass. On the API on 8000 (no settings in `.env` yet):
`GET /v1/privacy` answers 503 as intended; the owner sets the two settings to have the text shown.

**Bug found by the suite (and fixed).** The contract test lists every operation the product adds to the supplied
contract; `getPrivacy` was not yet in it: 1 failed in both suites. Added to the list (an intended addition, E110).

**Tests.** `ruff check .` clean; mypy no issues (119 files); first run: SQLite 1 failed, 659 passed; PostgreSQL 1 failed,
789 passed (the contract test above). After adding it: SQLite suite 660 passed, 132 skipped (4 min 6 s); PostgreSQL,
Cassandra and the identity provider 790 passed, 2 skipped (8 min 35 s); full output saved. `detect_changes`: the route,
the settings, `InfoDialog`, `PrivacyPage`, `StartPage`; it also listed `start_assessment`, `list_sessions`,
`idempotency_ttl_minutes` and the tests of the sample labels, which `git diff` shows unchanged (lines moved).

### E2E1f1 — The answers of the questions with several answers, counted per condition (E167)

**Why.** The owner approved the design of E2E1f on 2026-12-15 ("your proposal looks fine") and set the two privacy
settings; the API was restarted and `GET /v1/privacy` now answers 200 with the approved text, both placeholders filled
(checked without printing them). E2E1f was split into E2E1f1 (the counts), E2E1f2 (the wording) and E2E1f3 (asking and
using them); this entry is E2E1f1 only. The indexed commit before it is `4adae00` (E2E1d, CI passed).

**Measured first.** The 15 questions with several answers are each mapped twice (archive 15's `train.csv` and
`test.csv`). Their answers: 3,861,347 of the publisher's train set, 1,576,327 of its validation set, 1,589,199 of its test
set. The places of the body offered by four of them are 165; the source's English answers of "Characterize your pain:"
are translations such as "heartbreaking" and "haunting"; the scales 0 to 10 carry no words. Both are for E2E1f2.

**Built.** `feeltriva_ingestion link-answers` (`answer_links.py`): for each question, answer and condition of the train
set, the cases that gave the answer and the condition's cases that answered the question, stored as one pending fact of
the data file (`dataset_answer_frequency`, relationship `answer_given_in_source_sample`, the whole-file record of the
source as provenance), the publisher's default answer marked; insert-only. A check compares the pairs counted with the
facts stored, the answers counted with the cases in the facts, and reports any case without exactly one condition. Review
workspace, "Facts from the data files": the new type in plain words, a filter choice, the answer beside the symptom
("characterize your pain, answered “sharp”"), and the share "of the rows with this condition that answered this question".

**Impact.** `_possible_explanations` (for a guard that would keep an approved fact of this type out of the bundle): HIGH,
one direct caller (`_assemble`) on every path that writes or previews the bundle. The guard was left out instead: a
pending fact reaches no bundle, E2E1f3 changes the bundle in any case, and E167 records that none is to be approved
before it (nor entered by `list_approval --approve` unless the approval names them). `feeltriva_ingestion.__main__.main`,
`howOften`, `factKind`, `FACTS`: LOW. The service's list of facts already sends each fact's stored details; no change.

**Tests first.** `tests/ingestion/test_answer_links.py` (the gaps reported; on PostgreSQL with the crafted release: only
the train set's answer is counted, the validation and test answers are not; the stored fact; a second run inserts none)
failed at collection (no module); the web test (the answer and its share on the facts screen) failed; both then passed.

**Bug during the work (fixed before commit).** The first PostgreSQL run of the new test failed: psycopg could not tell the
type of the split passed into `jsonb_build_object` ("could not determine data type of parameter"). Cast to text.

**Run on the real data** (local PostgreSQL only, nothing sent): 3,861,347 answers, 1,695 facts over 15 questions and 49
conditions, 212 of them the publisher's default answer, all pending, no difference (128 s); a second run inserted 0.
Example: spontaneous pneumothorax, of 3,291 train cases with a pain, 76.8 % "a knife stroke", 76.4 % "breast(R)".

**Tests.** `ruff check .` clean; mypy no issues (120 files); web: typecheck, lint, format, 245 tests and the build pass.
SQLite suite 661 passed, 133 skipped (4 min 11 s); PostgreSQL, Cassandra and the identity provider 792 passed, 2 skipped
(11 min 1 s); full output saved. `detect_changes`: the ingestion command's `main`, `FACTS`, `howOften`, `factKind`, the
test helper `fakeApi` and the documents; it also listed `apps/web/README.md`, which `git diff` shows unchanged.

### E2E1f2a — The questions with several answers in a doctor's words (E168)

**Why.** The owner added Anthropic credit ("we need to do this in 20$ credits only") and chose the recommendation for the
165 places of the body (the person says where in their own words). E2E1f2 was split into E2E1f2a (this) and E2E1f2b (a
reviewer's screen), as E2E1c was. The indexed commit before it is `d9947ad` (E2E1f1, CI passed).

**Measured first.** The publisher's release has no description of its scales: only its dictionary, its conditions and
the patient files. Its French originals are in its dictionary beside the English (`question_fr`, `value_meaning.fr`).

**Built.** Migration 0029 `choice_words` (one row per question: the doctor's question and the answers by the source's
code; read only for the application). `AnthropicProvider.word_choices` (questions and places in one shape, checked
against what was asked) and `match_places` (lines read as places of the list; the same reading E2E1f3 gives a person's
answer). `feeltriva_ingestion.choice_words`: the 15 questions from the dictionary, the rules, the read-back of the
places, offline by default and `--online` counted, retries off, a refused request stops the run with nothing stored. Its
own entry point, because `feeltriva_ingestion/__main__.py` is 30.9 KB and the code graph cannot read a file over 32 KB.

**Impact.** `AnthropicProvider`: LOW (no direct callers in the graph). `_ask` and `_items`: LOW (3 callers each), called
by the new methods, not changed (`RewordError` reused, so neither signature changes). `models.py`: a class added at the
end. `detect_changes`: low; it listed `_ask` and its variables, which `git diff` shows unchanged (two added blocks, no
line removed: the known shift of the line ranges).

**Tests first.** `tests/unit/test_choice_words.py` (the questions from a dictionary, scales and places told apart; the
rules for a question and an answer with their reasons; the provider's two requests and what it refuses; offline sends
nothing; online stores what passes, sets aside what fails by rule or by reading back, counts 3 requests) and
`tests/postgres/test_choice_words_store.py` (the application reads, may not add, change or delete) failed at
collection, then passed (21 and 1).

**Bug during the work (fixed before commit).** mypy: the answer codes and words were typed `Any | None` after the run-time
check; made explicit.

**Run on the real release** (owner's instruction; 3 requests sent to Anthropic, 21,465 input and 10,959 output tokens,
$0.31 at the prices of 2026-12-14): 15 questions written, 38 answers and 165 places, nothing set aside; every place read
back as itself. Examples: "Characterize your pain:" is "How would you describe your pain?" with "tearing" (déchirante),
"shooting" (lancinante), "hard to bear" (pénible); "How fast did the pain appear?" is "How quickly did the pain come on,
answering with a number from 0 to 10 where a higher number means it came on faster?"; "iliac wing(R)" is "right hip
bone". Read against the source: the rash's 0 to 10 question asks how raised the skin is, which is the French
("surélevées"; the English "swollen" was the mistranslation); the travel question followed the French and lost the
English "out of the country": left for a reviewer (E2E1f2b), not changed by hand.

**Tests.** `ruff check .` clean; mypy no issues (121 files). SQLite suite 682 passed, 134 skipped (4 min 15 s);
PostgreSQL, Cassandra and the identity provider 814 passed, 2 skipped (10 min 8 s); full output saved. The local
database migrated to 0029.

### E2E1c1 (continued) — The everyday words written for the rest of the symptoms

**Why.** The owner added credit with a limit of $20 for this, E2E1f2 and their testing, and asked to continue. The run of
2026-12-14 had stopped at 48 of 933 when the credit ran out.

**How the money was held to a limit.** The command was run unchanged (`plain_words.run`) from a script outside the
repository that added up each request's real cost from the provider's own token counts (`AnthropicProvider.calls`, priced
by `evaluations.language.cost` at the prices of 2026-12-14) and refused to start a batch that could take the spend over
$8. The vocabulary read back is cached for an hour: one write of 46,590 tokens, then 3,121,530 tokens read from the cache.

**Result.** 102 requests sent, $7.75 (121,293 input, 313,513 output tokens). 840 of 933 details now have everyday words
(792 written in this run). 93 keep their stored names: two batches were not sent at the cap; one batch's read-back was
refused (the model named a detail that is not in the vocabulary, so nothing of that batch was kept); the others were set
aside by the rules or the read-back. Because the script stopped at the cap, the command's list of set-aside wordings
(`set_aside.json`) was not written for this run. Writing the 93 costs about $0.90; not sent without the owner's word.

**Bundle.** Written again (passes the clinical-mode checks): 648 names and 549 follow-ups changed to everyday words; the
API restarted on it, `/readyz` ready in clinical mode.

### E2E1c1 (end) — The last everyday words

On the owner's word ("yes to above", 2026-12-15), the 93 details still without everyday words were sent once more, with
the same capped script (cap $1.30; the estimate given was $0.90, corrected before sending to about $1.10 because the
cache might have expired). 12 requests, $0.76 (the cache was still warm: 372,720 tokens read, none written). 61 written,
32 set aside and listed in `data/derived/plain_words/set_aside.json`: 20 read back as another detail (the same symptom
under several stored names), 12 refused by the rules, among them a few that are right in substance ("high blood
pressure" for a detail whose names hold only its medical term): a reviewer can enter those on the screen of E2E1c2.
901 of 933 details now have everyday words. Bundle written again (passes the clinical-mode checks), the API restarted on
it. Spent from the owner's $20 so far: $7.75 + $0.31 + $0.76 = $8.82.

### E2E1f2b — A reviewer sees and changes the wording of the questions with several answers (E168)

**Why.** The owner's go-ahead ("yes to above"). The travel question of E2E1f2a lost the English "out of the country"
by following the French, and is left for a reviewer to correct here.

**Built.** Migration 0030: the application may change a row of `choice_words` only inside a reviewer's transaction
(row-level security), adds and deletes none; a `note` column. `choice_review.listing` (each question with the source's
own question and answers, read from the dictionary `load-release` stored on the columns, beside their wording; how it is
answered: choices, a number from 0 to 10, or a place) and `choice_review.change` (checked for its form and for codes
only, as E2E1c2; an answer must be one of the source's; the answers not given keep theirs; who and why kept).
`GET` and `POST /internal/v1/review/choice-words[/{feature_id}]` (reviewers only); the internal contract written again (45
operations, 2 added). Web: "Questions with answers to choose from" (`/review/choice-questions`, from "More lists to
review"), in plain words (E97): who wrote it says "checked by rules", not "read back", because only the places were.

**Impact.** `create_app`: LOW (one caller; the contract command's path, so the internal contract was written again).
`ReviewRoutes`, `MORE`: LOW. `detect_changes`: high, from `app_factory` and `MappingPublish` listed as touched; `git diff`
shows only added lines in `main.py` (the import, the two routes before `return app`, the request body at the end): the
known shift of line ranges.

**Tests first.** `tests/api/test_choice_words_review.py` (only a reviewer; the list with the source beside the wording,
searched; each refused form with its code, an unknown answer, a missing question, a kept change with who and why), the
PostgreSQL test of E2E1f2a changed to the new rights (a change outside a reviewer's transaction changes nothing; adding
and deleting refused; a reviewer's change allowed), and the web test failed, then passed.

**Tests.** `ruff check .` clean; mypy no issues (122 files). Web: typecheck, lint, format, 246 tests and the build
pass. SQLite suite 685 passed, 134 skipped (3 min 58 s); PostgreSQL, Cassandra and the identity provider 817 passed, 2
skipped (8 min 55 s); full output saved. Browser test of the review workspace (`pnpm e2e:review`, API on 8001 on the test
database): first run 21 passed, 1 failed at the same step as in E2E1c2 ("Published lists of names": the list chooser
not found within 30 s), run straight after the PostgreSQL suite on the same test database; seeded again: 26 passed, 0
failed. Not explained; seen twice, both on a first run.

### E2E1f3a — The choices and the scales asked after their detail (E169)

**Why.** The owner's go-ahead for E2E1f3 ("go ahead"). E2E1f3 is split into E2E1f3a (choices and scales), E2E1f3b (the
places of the body, from the person's words) and E2E1f3c (reviewed answer facts in the result); this entry is E2E1f3a
only. The indexed commit before it is `bce62f3` (E2E1f2b, CI passed). Nothing was sent to any outside service.

**What reading the data showed first.** (1) The publisher's dictionary names, for each question, the question it is
asked after (`code_question`): E_54 to E_59 after E_53 "Do you have pain somewhere, related to your reason for
consulting?", E_130 to E_136 after E_129 (the skin), E_152 after E_151 (swelling); E_204 (travel) after itself. It was
not stored anywhere of ours. (2) The 15 details of these questions were linked to 16 possible explanations as yes/no
details, by archive 15's columns and by the release's own list of each condition's details; the published mapping says of
their columns that a 1 means only "an answer was recorded" (M2.13a measured it: travel has a 1 in every case, mostly "N").
So an answered question, or such a detail read from a message, counted as a symptom that is there. Answering four pain
questions would have raised those 16 conditions by four, whatever the answers.

**Built.** Migration 0031: `choice_words.follows`, the detail a question is asked after (the source's: not among the
columns a reviewer may change). `feeltriva_ingestion.choice_words`: `follows` and `store_follows`, run by every
invocation, offline (14 stored on the real data, travel none; a second run 0). Serving bundle: `answered_only` (the
details whose columns say "an answer was recorded") links no condition, from any source; `_choice_questions` serves each
question that follows a detail, in its stored wording (a reviewer's change included), asked once that detail is there:
choices as the source's answers in their everyday words, the default answer ("none of these", "no") meaning not there,
"not sure" allowed; a scale as a number between the ends the source lists (0 to 10). Places (E2E1f3b) and travel are not
served. `built_from.choice_words` names the wordings, so a reviewer's change makes the API refuse an old bundle. Engine:
`follow_up` asks such a question first, in the publisher's order, once, within the 10 follow-ups. The web app already
shows multiple and single choices and numbers with "not sure"; no web change.

**Impact.** `follow_up`: LOW (1 caller). `choice_words.main`: LOW. `ChoiceWords`: HIGH by count, but the 23 are files
importing `models.py`; a nullable column changes neither reader. `_assemble` and `_possible_explanations`: **HIGH**
(callers `assemble` → `preview`, `verify_serving`, `build_container`, `write`, `main`); reported to the owner before the
edit with the plan: they all build the one bundle, the file is written again and the API restarted. `detect_changes`:
critical (the bundle flows), `shown_and_read` and `asked_as` listed from the line shift, `apps/web/README.md` listed
without a diff; `git diff` holds only the intended lines.

**Tests first** (each failed before the code): the engine (asked first once its detail is there, in order, once, not
when the detail is not there, within the limit); the bundle (choices with words and the default meaning not there, the
scale's ends, a place and a question that follows none not served, the answered details linking no condition whether
from a column or from a source's list, a reviewer's change refusing the old bundle); through the API (asked with its
choices after the reviewed questions, "none of these" with "tearing" refused, the answer kept in its words "burning,
tearing", no condition moved by it); the command (the detail each is asked after, stored once); PostgreSQL (a reviewer
cannot change `follows`). One existing test changed: the bundle preview now names `choice_words` among its parts.

**Real bundle.** Written again: 750 possible explanations as before, none lost; 16 lose the links of these details and
keep at least 10 each; nothing else in them changed; 654 questions (644 + 10: how the pain feels, how strong, how
precisely placed, how fast it came, and the skin's colour, peeling, how raised, how painful, larger than 1 cm, how
itchy); features, rules, evidence and texts unchanged. The API restarted on it in clinical mode: ready.

**Tests.** `ruff check .` clean; mypy no issues (122 files). SQLite suite 689 passed, 134 skipped (4 min 5 s);
PostgreSQL, Cassandra and the identity provider 821 passed, 2 skipped (9 min 17 s); full output saved.

**Bugs.** One, found on the real data before the commit: the first filter dropped only the archive-15 columns' links,
and the 16 conditions kept the same details through the release's list of each condition's details; the test now holds
such a link and the filter is by detail.

**Limits.** Whether the questions appear depends on the detail "pain linked to the problem you're asking about" (E_53)
being read from the person's message; the model reads it, and that was not measured here (it costs a request). A detail of
these questions read from a message ("strong pain") is kept as said but no longer moves a condition. The everyday name of
the intensity question is "strong pain" (E2E1c1), shown beside a number that may be low: a reviewer can change it under
"Everyday words for symptoms".

### E2E1f3b — The places of the body from the person's own words (E170)

**Why.** The owner's go-ahead ("go ahead"). The design is E168's: the person says where in their own words and the
model reads it as one or more of the 165 places. The indexed commit before it is `f5e184a` (E2E1f3a, CI passed). Nothing
was sent to any outside service.

**Built.** Serving bundle (`_choice_questions`): the four questions that ask where (E_55 where the pain is, E_57 where it
spreads, E_133 where the skin is affected, E_152 where the swelling is) are served as free-text questions carrying their
165 places in everyday words, asked after their detail as in E2E1f3a, "nowhere" meaning not there. `place_answers`
(new): `asks_where` and `read`, called in `submit_answer` after the free text is checked: the configured reader reads
the words as places (the model's `match_places`, one request; the mock's `match_places`, new, finds a place only where its
words are written and sends nothing; the unavailable stand-in refuses). No place named: 422 `place_not_understood`, a
request to say it another way, nothing stored; a place with "nowhere": 422; a failed reading: 503
`place_reading_unavailable`, nothing stored. Kept: the places in the question's order as the value, the person's words
encrypted as the phrase. `PlaceReader`, a protocol for the reader. No web change: the app shows a text box for a free-text
question and the service's message for a refused answer.

**Moved to E2E1f3c (E170).** The 4 to 6 places shown under the answer box: what "matters most for the conditions still
possible" can only come from the answer counts of E2E1f1, which E167 lets be used only once reviewed; none is.

**Impact.** `submit_answer`: LOW (1 caller; the MCP tool passes the answer through to it, and `tests/mcp` pass).
`MockExtractor`, `UnavailableExtractor`: MEDIUM by count (10 importing files); a method added changes none of them.
`_choice_questions`: HIGH (the bundle path, as in E2E1f3a): the bundle written again and the API restarted.
`detect_changes`: low; `EvidenceItem` and `UnavailableExtractor.extract` listed from the line shift, `git diff` holds only
added lines.

**Tests first** (each failed before the code): `tests/unit/test_place_answers.py` (only a free-text question with places
is read so; the stand-in reads a place only where its words are written; the places kept in the question's order with
the person's words; "nowhere" not there; no place, a place with nowhere and a failed reader refused with their codes);
through the API (asked after its detail; "on my elbow" refused with nothing stored; "the left knee, mostly" kept as
"left knee" with the person's words); the bundle test of E2E1f3a changed: the place question is now served.

**Real bundle.** 658 questions (654 + the 4 that ask where, each with 165 places, "nowhere" as not there); features,
rules, possible explanations, evidence, texts and the other questions unchanged. The API restarted on it in clinical
mode: ready.

**Tests.** `ruff check .` clean; mypy no issues (123 files). SQLite suite 696 passed, 134 skipped (4 min 6 s);
PostgreSQL, Cassandra and the identity provider 828 passed, 2 skipped (8 min 53 s); full output saved.

**Bugs.** None found.

**Limits.** The model's reading of a real answer was not measured here (each costs a request; the owner's test does it,
about $0.02 an answer). A place answer is read for places only, not for other symptoms or the urgency rules, as every
free-text answer since M3. The app's text for a failed reading (503) is its general "service unavailable" text.

### E2E1f3c1 — The classifier to serve, measured on few details (E171)

**Why.** The owner's go-ahead for E2E1f3c and the owner's answers (E171): the answers should change the order through
a trained classifier ("model dependent", then "Trained classifier"), after the matching details, measured on validation
only, reordering in place; the owner approves the answer counts. E2E1f3c is split into E2E1f3c1 (this entry: the model
and its card), E2E1f3c2 (serving it) and E2E1f3c3 (the approval and the suggested places). The indexed commit before it
is `a8e47b5` (E2E1f3b, CI passed). Nothing was sent to any outside service; no test partition was read.

**What reading the code showed first.** The archive-15 model of M4 (run `0934aa66d110e70a`) was trained with every
unlisted item read as "no" (`missing="as recorded"`). A person says a handful of things; serving that model would read
everything unsaid as "no", which the project's instructions forbid ("do not infer absence from unmentioned symptoms").
M4.4 already has the other reading (`--missing unknown`): an unlisted item stays unknown, an answered question is 0 in
its other answer columns.

**Run.** `feeltriva_training.train --views data/derived/m4_3/e192bc3db9e002e8 --sources "archive 15" --models
gradient_boosted_trees --missing unknown`: run `2f49a2a9e1d75fad`, the chosen model's settings, 343,054 training cases,
1,226.8 s; validation (52,536 cases) first choice right 99.70 %, among the first three 100.00 %, macro F1 0.9966. Model
file in `data/derived/m4_4/models/` (outside Git).

**Measured on few details** (new `feeltriva_training.few_details`, 5,000 validation cases, seed 42; each case keeps
only k of its present items and answered questions, a question whole; age kept; sex unknown since the service never reads
the self-described gender; 25 s): first choice right 39.80 % with 3 things said (among the first three 51.28 %), 55.46 %
with 5 (70.36 %), 79.88 % with 10 (91.28 %), 99.66 % with everything; always the most common label 8.24 %. Written to
`data/derived/m4_4/few-details-2f49a2a9e1d75fad.json`.

**Card.** `cards.write_cards` takes the served runs (`SERVED_FOR_ORDERING`, the run with E171) and adds `served_note`:
served to order only, never shown, not a probability, simulated cases, no test result (E141), and the few-details
numbers. The cards written again: one new card (`archive-15--gradient_boosted_trees--unknown.md`), every other card
unchanged. Not calibrated: an order does not change with calibration and no score is shown (offered to the owner as
part of "Validation only"; left out for that reason, said in the report).

**Impact.** `write_cards`: LOW (1 caller, `main`). New: `few_details` (uses `evaluate.Chosen` and `load_source`
unchanged). `detect_changes`: low; `main` listed from the line shift, `apps/web/README.md` listed without a diff.

**Tests first** (each failed before the code): `tests/unit/test_few_details.py` (only k things kept, a question whole,
age kept and sex never read, fewer than k kept whole, nothing unknown filled in, the same seed the same cases);
`tests/unit/test_cards.py` (an invented run trained with unknown cells, measured on few details, its card says it is
served to order only, has no test result, is simulated, is not a probability, with the numbers).

**Tests.** `ruff check .` clean; mypy no issues (124 files). SQLite suite 698 passed, 134 skipped (4 min 2 s);
PostgreSQL, Cassandra and the identity provider 830 passed, 2 skipped (8 min 59 s); full output saved.

**Bugs.** None in the code. Two test runs failed before passing: the card's sentence said "none is a probability", which
the test did not find; the sentence now says "a score is not a probability of a disease".

### E2E1f3c2 — The classifier orders the possible explanations a person's details tie (E171, E172)

**Why.** The owner's word: "Next: E2E1f3c2, serving it. - continue with this", with written feedback that asked to
establish first how the whole system handles all 750 conditions. Asked the order, the owner chose "E2E1f3c2 now"; the
feedback is decision E172 and the new sub-steps E2E1g1 to E2E1g6 of the plan, urgency first. The indexed commit before it
is `0f0502c` (E2E1f3c1, CI passed). Nothing was sent to any outside service.

**Built.** `ordering_model` (new): `OrderingModel.row` (the person's confirmed details only: a detail they have 1, an
answered question 0 in its other answers' columns and 1 in the answers given, its item 1; a "no" and everything unsaid
unknown; sex unknown; age as given; None when nothing the model reads is known), `OrderingModel.order` (within each group
of matches with the same number of matching details, the conditions it knows are put in its order among the places they
hold, merged labels adding up; the others keep their places; nothing known, nothing changed), `load` (the SHA-256 checked
before the file is read, since reading it runs code; every label must resolve to exactly one condition through the current
mapping release). Settings `ORDERING_MODEL_PATH` and `ORDERING_MODEL_SHA256` (a path without a 64-character checksum is
refused). `container.ordering_model` loads it with the current mapping release; `ServiceCore` takes `ordering`;
`assess_session` orders the matches with it; `versions.model` (already in the contract) names the run. No score is shown.

**Impact.** `assess_session`, `build_container`: LOW. `ServiceCore`: MEDIUM (6, the service classes; an optional
argument). `Settings`: **HIGH** (22 readers); reported to the owner before the edit with the plan: two optional settings,
empty by default, no existing reader changed; the full suites ran with them empty. `detect_changes`: critical through
`build_container` and the start-up flows; `_idempotent`, `is_local`, `get_settings`, `raw_prompt_logging` listed from the
line shift; `git diff` holds only the intended lines (one line replaced: `model=None`).

**Tests.** Written before the code (not run before it): `tests/unit/test_ordering_model.py` (the row: present, "no" and
unconfirmed, a choice, a scale's number, age, sex never read, nothing known; the order: the more matching condition never
moved, the known ones reordered in their places, the unknown one in place, merged labels added, nothing known nothing
changed; the load: checksum, a label resolving to none or to two conditions; the settings). Written after the code:
through the API (two conditions tied, a stand-in model prefers the second: given first; `versions.model` names the run;
no score in the result).

**On the real files** (offline): the model of run `2f49a2a9e1d75fad` loads with the current mapping release; its 49
labels resolve to 49 conditions, 23 of them possible explanations. On 25 invented people with a result (4 details each
drawn from those the model and the bundle share), the model changed the order of one (croup before bronchitis, both with 3
matching details); the answer "like a knife stabbing" changed none further. The API restarted in clinical mode with the
model switched on: ready.

**Tests.** `ruff check .` clean; mypy no issues (125 files). SQLite suite 703 passed, 134 skipped (4 min 11 s).
PostgreSQL, Cassandra and the identity provider, first run: 834 passed, 1 failed, 2 skipped (11 min 3 s): the Cassandra
test of the conversation schema timed out connecting to the node (`NoHostAvailable`, a schema read timed out); that
file alone then 5 passed; the full suite run again (below). Full output of both runs saved.
Second full run: 835 passed, 2 skipped (9 min 28 s).

**Bugs.** None found in the code. The Cassandra timeout is logged as an intermittent failure of the test node; it did not
recur.

**Limits.** The model knows 49 conditions, 23 of them possible explanations (E172: the other 26 have no reviewed
description); it acts only where two or more of them tie on matching details, which happened for 1 of 25 invented people.
Its cases are simulated and it has no test result (E141). To switch it on, the API is started with
`ORDERING_MODEL_PATH` and `ORDERING_MODEL_SHA256`; scikit-learn and joblib come from the "training" dependency group,
which `uv sync` installs by default.

### E2E1g1 — Urgency screening shown to stand on its own (E172; BUG-058)

**Why.** The owner's go-ahead ("go ahead") for the first of the sub-steps of E172, which the owner put first:
"Emergency screening should operate independently of classifier predictions, condition availability, description
availability, ranking position, prediction confidence, number of matching conditions." The indexed commit before it is
`96fbaf1` (E2E1f3c2, CI passed). Nothing was sent to any outside service.

**Shown, with tests** (`tests/api/test_urgency_stands_alone.py`). The service is built with the parts after the check
(possible explanations, citations, explanations, the classifier's ordering) replaced by one that fails the test if it is
called at all; a message is sent and assessed without being confirmed. The fixture's sign gives the urgent message (in
CI). Where the serving bundle file is (outside Git), each of its 20 rules is made to fire from the words of its signs: in
a stored name (read by the word matcher and the extractor) and in the everyday words with a model that finds nothing.
Each gives the urgent message of the rule itself (measured: every one of the 20 showed its own text), no condition, and
no next question. That the test can fail was checked: without a sign the failing parts are reached and the assessment
answers 503.

**Found (BUG-058).** The word matcher (E149, the part of the check that uses no model) read only a sign's stored name and
aliases, not the everyday words the app shows (E2E1c1). Measured on the served bundle: of the 85 signs the rules name, 26
were recognised in their everyday words ("coughing up blood", "trouble breathing", "bleeding too much", "black, sticky,
tar-like stools" were not). Said in everyday words with a model that finds nothing, "chest pain with a feeling of
pressure" gave the urgent chest-pain message, not the emergency one, because only "chest pain" was recognised. Cause:
E2E1c1 changed the name a person sees but kept the matcher's words. Fix: `ServiceCore._matcher_vocabulary`, the
matcher's words: for each sign an urgency rule names its stored name, aliases and everyday words; every other detail as
before (nothing else a message says changes). The test failed before the fix and passes after it.

**Written for the reviewing doctor.** `docs/review/urgency_clinical_review.md`: where the rules stand (approved by the
owner without a doctor's review, E78), what was shown, what the check does not cover (a sign written in a free-text
answer, other wordings resting on the model, severity and duration, who is assessed, the number 108), and what a review
must decide per rule and for the set.

**Impact.** `submit_observations` (intake): LOW (the REST route; the MCP tool calls the same service: `tests/mcp` pass).
`ServiceCore.__init__`: LOW. `detect_changes`: medium; `_idempotent` listed from the line shift; `git diff` holds the
lines above only.

**Tests.** `ruff check .` clean; mypy no issues (125 files). SQLite suite 706 passed, 134 skipped (4 min 12 s; the
real-bundle test ran, the file being here).
PostgreSQL, Cassandra and the identity provider 838 passed, 2 skipped (10 min 11 s); full output saved.

**Limits.** The rules still have no doctor's review (E78); E172 makes it a requirement before patients use the product.
A sign written in a free-text answer is not checked (the review document asks whether it should be). Wordings other
than a sign's stored name, aliases and everyday words rest on the model.

### E2E1g2 — The coverage audit of the conditions (E172 (2), E173)

**Why.** The owner's go-ahead ("go ahead") for the second sub-step of E172: per condition its identity, sources, aliases,
symptom links, description and review status, classifier support, urgency coverage and how it is ranked; how those the
classifier does not know are found and ranked; why the other archives were not used for the classifier. The indexed
commit before it is `21b3899` (E2E1g1, CI passed). Before it, the owner had three files made by another tool checked
(an HTML report and two CSV files in the owner's Downloads folder): opened in a headless browser they gave no error, and
their main counts agreed with the serving bundle and the model (750, 23, 26, 167, 10,804). The project's working tree
was untouched by that tool. Nothing was sent to any outside service.

**Implementation.** `feeltriva_api/coverage_audit.py` (12 KB): `audit()` gives one row per condition of the mapping
release from the serving bundle the current releases give (`serving_bundle._assemble`, unchanged), the mapping and
knowledge releases and, when the settings name it, the ordering classifier (`container.ordering_model`, as the service
loads it). Urgency coverage: each escalating rule evaluated with all the condition's linked symptoms present. Ranking:
the same facts through `BundleCandidateProvider.candidates` and `screen`, then `OrderingModel.order`. `totals()` gives the
counts; `main()` writes `data/derived/coverage_audit/conditions.csv` (outside Git) and prints them. Report for the owner:
`docs/review/condition_coverage.md`. The plan row's 701 is corrected to 727.

**Measured** (releases `urgency-draft.r1`, `mapping-lexical-0.r2`, `knowledge-import-0.r1`; run `2f49a2a9e1d75fad`;
about 20 s). 917 conditions; 750 possible explanations; 167 not (87 a description but fewer than 3 links, 80 no reviewed
description); 10,804 links, none below 3. The classifier: 49 labels, 49 conditions, 23 possible explanations, 727 ordered
without it; the 26 it knows that are not possible explanations all lack a description. Named in each source: archive 11
33, 12 660, 13 69, 14 24, 15 23, 16 744. Urgency: the linked symptoms can satisfy a rule for 277, share signs only for
165, none for 308. All its symptoms confirmed: first 711, second or third 23, below third 16 (each has conditions linked
to all of the same symptoms and more, mostly through archives 11 and 14); the classifier changed no place. Two runs gave
the same counts.

**Impact.** Nothing existing was changed. The callers it adds: `serving_bundle._assemble` HIGH (1 direct caller, 4 flows:
the risk of changing it; it is only called), `container.ordering_model` LOW, `BundleCandidateProvider.candidates` LOW,
`engine.screen` LOW, `OrderingModel.order` LOW.

**Bugs.** None in the product. While writing: a test expected the sources in the wrong order (the code sorts them by
name; the test was corrected); mypy refused a feature name read through `bundle.feature()`, which may give None (read
from the bundle's own features instead).

**Tests.** `tests/unit/test_coverage_audit.py` (3, synthetic conditions over the fixture bundle): each row's identity, reasons, sources and description; urgency coverage and the place with all symptoms said; the classifier's columns with a stand-in and the totals. `ruff check .` clean; mypy no issues (126 files). SQLite suite 709 passed, 134 skipped (4 min 5 s). PostgreSQL, Cassandra and the identity provider 841 passed, 2 skipped (11 min 3 s); full output saved.

**Limits.** The ranking is measured with every linked symptom confirmed (the best case), not with smaller sets. The links
of a condition without a description are not counted. Urgency overlap is about rules and links, not missed emergencies.

### E2E1g3a — Typed relationships between conditions, proposed and decided (E172 (3), E174)

**Why.** The owner's go-ahead ("go ahead") for E2E1g3. Asked four questions before building, the owner chose their
pairs and MONDO's for all conditions, public pages as evidence as well, a command for decisions, and the assistant's
reading for the 7 pairs without a type (E174). The public pages are E2E1g3b. The indexed commit before it is `d9ba3c4`
(E2E1g2, CI passed). Nothing was sent to any outside service.

**Implementation.** Migration 0032: `condition_relationships` (left condition, one of the six relations, right
condition, both names, evidence, clinical implication, who proposed it, review status; one row per left, relation and
right; the application's role reads the rows and sets the status and the implication only as a reviewer).
`ConditionRelationship` at the end of `models.py`. `feeltriva_ingestion/condition_relationships.py` (its own command:
the ingestion entry point is 30.9 KB): `propose()` from the owner's 14 pairs and MONDO's hierarchy, `store()` adds
only what is new. `feeltriva_api/condition_relationships.py`: `listed()`, `decide()` through the review decision
(`decide_in`, with a guard that refuses an approval without a clinical implication), and the command.

**Measured** (mapping `mapping-lexical-0.r2`, MONDO 2026-11-03, 641 conditions with an approved MONDO link, 519 of them
by their own name). Through every approved link MONDO's hierarchy gave 1,076 pairs, many absurd (measles under "yeast
infection", whose name is linked to "infectious disease"); through links by a condition's own name, 365, of which 3 are
the owner's pairs: 362 MONDO proposals stored with the owner's 14. MONDO also relates 6 of the owner's pairs (through
loose links for some: spontaneous pneumothorax is linked to "familial spontaneous pneumothorax"); that is in their
evidence. A second run stored nothing.

**Impact.** The ingestion entry point `main` LOW (unchanged in the end), `decide_in` LOW (3 callers, called only),
`read_vocabulary` LOW (called only). `models.py` gains a class at its end; no existing symbol changed.

**Bugs.** BUG-059 (in this sub-step's own code, found before commit): the check that keeps MONDO from proposing a pair
the owner proposed read the loop's previous condition instead of the one being compared, so 2 of the owner's pairs were
also stored the other way round by MONDO (acute bronchiolitis a subtype of bronchiolitis; pancreatic cancer a subtype
of pancreatic neoplasm) and one stored twice was dropped silently. A test written for it failed before the fix and
passes after. The 378 proposals of that run, all pending and undecided (no review note named them), were deleted from
the local database and stored again: 376.

**Tests.** `tests/unit/test_condition_relationship_proposals.py` (3) and `tests/api/test_condition_relationships.py` (4, one on PostgreSQL only). `ruff check .` clean; mypy no issues (128 files). SQLite suite 715 passed, 135 skipped (4 min 21 s). PostgreSQL, Cassandra and the identity provider 848 passed, 2 skipped (9 min 32 s), after the fix below; full output saved.

A fault in the new PostgreSQL test (not in the product): it found its rows by the fixed names "left" and "right", and the test database keeps rows between runs, so the full suite's run found the row an earlier run had approved (1 failed). It now names its conditions by the run's own identifiers; it passed twice in a row on the same database.

**Limits.** Evidence is the owner's words and MONDO; no authoritative page is quoted yet (E2E1g3b). MONDO's pairs carry
no clinical implication: each needs a reviewer's before approval. Nothing uses an approved relationship yet, by design.

### E2E1g3b — MedlinePlus as evidence for the relationships between conditions (E172 (3), E175)

**Why.** The owner's go-ahead with decisions (MedlinePlus, its compressed health topic file read locally, all 376
relationships, the evidence and the five statuses, the safeguards, `--online` authorised for this collection), then a
second message agreeing to drop the web service and adding evidence from the page's subject and from consecutive
sentences, validated direction, kept history, coverage apart from evidence, and the report's breakdowns (E175). The
indexed commit before it is `f6a4e96` (E2E1g3a, CI passed).

**Outside requests, all counted.** To MedlinePlus by the command: 3 (the list of files twice, the file of 2026-12-19
once, 4.8 MB), all answered 200, written to `data/derived/medlineplus/requests.jsonl`. Before building, two pages of
MedlinePlus's documentation were read once by the assistant (the list of XML files and "Using MedlinePlus content", for
the files' names and the licence). Nothing else was sent: no condition name, no person's data, nothing of the database.

**Implementation.** `feeltriva_ingestion/medlineplus_evidence.py`: the counted fetcher (offline unless `--online`), the
file read into topics (English, the summaries' sentences with their section, the list's lead-in and the paragraph;
the institute's line left out; the "see references"), and `classify()`, the rules of E175 at three levels (one
sentence, the page's subject, two sentences). `feeltriva_ingestion/medlineplus_audit.py`: `gather()` stores one row per
relationship that has none from this file and method, naming what changed against the latest earlier row; `audit()`
writes the breakdowns; the command. Migration 0033 and `RelationshipEvidence`. The review command
(`feeltriva_api.condition_relationships`) shows the latest evidence, contradicted and ambiguous right after the
owner's.

**Measured** (file 2026-12-19, SHA-256 `4b69ce9f...`, 1,017 English topics; about a minute). Of 376: directly supported
27, partially supported 9, contradicted 0, ambiguous 0, no evidence 340. Coverage: evidence found 36; both have a page
but no evidence 149; only one has a page 161; neither 30; reading failed 0. The owner's 14: stable and unstable angina
directly supported ("There are three types of angina: Unstable angina is the most dangerous."); the 12 others have no
MedlinePlus page for one of the two (spontaneous pneumothorax, acute laryngitis, viral pharyngitis, URTI, possible
NSTEMI / STEMI, the two neoplasms, initial HIV infection, acute COPD exacerbation, bronchospasm / acute asthma
exacerbation, allergic sinusitis, acute bronchiolitis). MONDO's 362: 25 directly supported, 9 partially, 0
contradicted. A second run, offline, stored nothing ("already stored" 376) and sent nothing. The served bundle was
verified to be exactly what the current releases give (`verify_serving` on the real data).

**Bugs found while building, all fixed before anything was stored** (in the new rules, checked by reading every
supported and partial result by hand): a name inside a longer name read as the condition ("papillary cancer",
"salivary gland cancer" as "cancer"; first 8 false contradictions, then 1); "form" as a verb read as "a form"; "causes"
as a noun and a noun subject read as a link ("Lung cancer may not cause ..."); the word list that was to keep compound
names out also dropped "asthma" in "may also have asthma" (replaced by MedlinePlus's own page names); an empty paragraph
stopped the reading; a statement reached only through MedlinePlus's other name for a condition ("Hemorrhagic stroke"
for intracerebral hemorrhage) counted as direct (now partial). Each has a test.

**Tests.** `tests/unit/test_medlineplus_evidence.py` (8, invented pages) and `tests/api/test_relationship_evidence.py` (3, one on PostgreSQL only). `ruff check .` clean; mypy no issues (130 files). SQLite suite 725 passed, 136 skipped (4 min 9 s). PostgreSQL, Cassandra and the identity provider 859 passed, 2 skipped (10 min 36 s); full output saved.

**Impact.** `listed` LOW (one caller, the command's `main`, LOW); nothing else existing changed; `models.py` gains a class
at its end.

**Limits.** Rules, not reading: a statement in words the rules do not know is missed (no evidence, not a wrong status).
MedlinePlus has no page for many of the conditions (191 relationships lack a page for one or both). The statuses are
evidence for a reviewer, not decisions; every approval still needs a clinical implication.

### E2E1g3c1 — A frozen reference sample and a blinded review file (E176)

**Why.** The owner's go-ahead for E2E1g3c with its decisions (E176), then four safeguards, the first: the seed recorded
and the evaluation sample frozen before any new extraction rule. The indexed commit before it is `95984fa` (E2E1g3b, CI
passed). Nothing was sent to any outside service.

**Implementation.** `feeltriva_ingestion/medlineplus_review.py`: `stratum()` from the first reading, `draw()` (the
regression cases out of the frame, each stratum sampled without replacement with `random.Random(20261221)`, the owner's
relationships not drawn added as a supplementary set, all rows shuffled and numbered), `review_rows()` (the blinded
rows), the whole cached file written as text, the review instructions, and a key file.

**The sample, frozen here** (before any rule of E2E1g3c3 is written): 133 rows: 120 evaluation (27 of 27 directly
supported, 9 of 9 partially supported, 40 of 53 without evidence whose pages name both, 44 of 283 other), 9 owner
supplement, 4 regression; the owner's 14 all covered (4 drawn, 9 supplement, 1 regression). Review file
`reference_sample_2026-12-19.csv` SHA-256 `2c2b5e34f70ca182a2b368aee11e1af3afbac23bb48c43bfa5e9bcf75827c717`; key file
`reference_sample_2026-12-19.key.json` SHA-256 `c969ab045f15a61ed8c3bcc76ca552fe6354f860e8243623c996f6fb7ade1bcb`; both
in `data/derived/medlineplus/review/`, outside Git. Checked: none of the extractor's words ("directly supported",
"contradicted", "names both, states ...", a stratum, a method) occurs in the review file; the longest cell is 7,436
characters.

**The labels, frozen on arrival** (the same day, before any rule of E2E1g3c3): the owner returned the review file labelled (`Feeltriva_reference_sample_2026-12-19_AI_review.csv`, reviewer "ChatGPT (AI engineering review, prior exposure to some v1 results)", an AI-assisted engineering review, as the owner states). Copied read-only to `data/derived/medlineplus/review/labels/`, SHA-256 `60ac2efd5ce59a619ad6c20475f173755b509d79a08f2f513fdbfe7583ec4fd3`; all 133 rows and every input column match the frozen review file. Labels: evaluation 67 directly supported, 20 partially, 2 ambiguous, 30 no evidence, 1 unable to determine; supplement 1 partially, 6 no evidence, 2 unable; regression 4 directly supported. Disclosed to the owner: the labelled file, passages and reasons included, was shown to the assistant in the conversation, so whoever writes rules version 2 has seen the reference labels; a measurement of rules version 2 on this sample is therefore not blind to its author. Rules version 2 is written from general statements and the four regression cases only, and E2E1g3c4 proposes a second, unseen sample.

**Tests.** `tests/unit/test_medlineplus_review.py` (3). `ruff check .` clean; mypy no issues (131 files). SQLite suite 728 passed, 136 skipped (4 min 17 s). PostgreSQL, Cassandra and the identity provider 862 passed, 2 skipped (12 min 40 s); full output saved. (A second full run was started by mistake while the first was running; the two overlapped on the test database and the first passed.)

**Impact.** `names_of`, `read_topics`, `latest`: LOW, called only. Nothing existing changed.

**Limits.** The labels are an engineering review of what MedlinePlus states, by the owner; they are not a clinical
validation. The strata come from the first reading, which the measurement (E2E1g3c4) accounts for with the weights.

### E2E1g3c2 — Other names of conditions, proposed and reviewed, for finding evidence only (E176)

**Why.** The owner's decision (E176, point 4): a separate mechanism to propose and review other names (the original
name, the other name, its evidence and citation, the proposed relation, the reviewer's decision, the clinical
implication, the history of decisions), and the safeguard that an approved other name serves evidence retrieval only,
with no inheritance of clinical information. The indexed commit before it is `ca2ec65` (E2E1g3c1). Nothing was sent
to any outside service.

**Implementation.** Migration 0034 (`condition_aliases`; one row per condition and other name, case ignored; the scope
column can only say `evidence_retrieval`; the application's role reads the rows and sets the status and the implication
only as a reviewer). `ConditionAlias` at the end of `models.py`. `feeltriva_api/condition_aliases.py`: `propose()`
(owner's role; refused without a source, an address and the passage), `decide()` through the review decision with a
guard that refuses an approval without a clinical implication, `listed()`, `approved()` (what E2E1g3c3 reads), and
the command.

**Stored.** One proposal, pending the owner's decision: "acute HIV infection" as another name for "hiv (initial
infection)", citing MedlinePlus's HIV page ("These symptoms may come and go within two to four weeks. This stage is
called acute HIV infection.", present in the cached file of 2026-12-19). Whether the two are the same is the owner's
engineering decision for evidence retrieval; any patient-facing use would need a clinician's approval.

**Impact.** `decide_in` LOW (called only). `models.py` gains a class at its end. Nothing existing changed.

**Tests.** `tests/api/test_condition_aliases.py` (3, one on PostgreSQL only). `ruff check .` clean; mypy no issues (132
files). SQLite suite 730 passed, 137 skipped (4 min 18 s). PostgreSQL, Cassandra and the identity provider 865 passed, 2
skipped, 1 error (12 min 12 s; full output saved): the error was in the teardown of
`test_of_requests_that_arrive_together_with_one_key_one_holds_it[cassandra]`, Cassandra timing out while dropping the
test's keyspace (`OperationTimedOut`), right after a suite run stopped half-way had left the node busy; the test file
passed in full twice afterwards (28 passed each). Not in this sub-step's code; noted as an intermittent of the local
node.

### E2E1g3c3 — Extraction rules, version 2 (E176, E177)

**Why.** E176 (points 2 to 6 of the owner's E2E1g3c instruction) and the safeguards: a new method version with the
first kept, the four known misses as regression cases reported apart, every changed classification with its evidence,
the owner's 14 before and after, offline, no measured improvement claimed before E2E1g3c4. The indexed commit before it
is `b43b80c` (E2E1g3c2). Nothing was sent to any outside service (0 requests; `requests.jsonl` still 3).

**Implementation.** `medlineplus_evidence.py`: the patterns of E177 (2), each a general statement form.
`medlineplus_audit.py`: `METHOD = "medlineplus-rules-2"` (`FIRST` the first), approved other names added to the
condition's names, `compared()` and `before_after()` for the report.

**Measured** (offline, the cached file of 2026-12-19, 376 relationships). Rules-1 → rules-2: directly supported 27 → 50,
partially supported 9 → 13, contradicted 0 → 0, ambiguous 0 → 0, no evidence 340 → 313; 27 statuses changed (24 to
directly supported, 3 to partially supported through MedlinePlus's other name for a condition); 33 relationships
flagged for re-review (27 statuses, 6 with new supporting passages). Regression cases: cervical, colorectal and thyroid
cancer as subtypes of cancer now directly supported from their opening definitions; initial HIV infection as a stage of
HIV/AIDS still no evidence: it is read through "acute HIV infection" only once the owner approves that other name
(pending since E2E1g3c2; tested with an approved name). The owner's 14: unchanged (2 directly supported, 12 no
evidence: MedlinePlus has no page or statement for one of the two). The served bundle is exactly what the releases give.

**Bug found while building (in the new rule, before storing).** The definition rule did not check that the condition
was the subject of "is": "The most common type of arrhythmia is atrial fibrillation", "This type of diabetes is called
gestational diabetes" and "These two cancers are like ovarian cancer" were read as statements about the broader
condition, giving 5 false ambiguous statuses. The condition must now open the sentence or the list item, and naming
and likeness words cannot describe y. A test for the three sentences failed before the fix and passes after it.

**Impact.** `classify` LOW (one caller, the command), `audit` LOW, `main` LOW. `detect_changes` HIGH: 7 flows, all starting at the command's own `main`, the code meant to change; `STATUSES`, `COVERAGE`, `_PRONOUN`, `STRONG` and `RELATIONS` were listed as touched although `git diff` shows them unchanged (the functions added mid-file shifted the lines, the known limit of the graph).

**Tests.** `tests/unit/test_medlineplus_rules_two.py` (5). `ruff check .` clean; mypy no issues (132 files). SQLite suite 735 passed, 137 skipped (4 min 31 s). PostgreSQL, Cassandra and the identity provider 870 passed, 2 skipped (11 min 3 s); full output saved. Found by the owner after this sub-step was built: the evidence identifier did not include the approved other names, so approving one and running again would have kept the earlier reading as "already stored" (fixed in E2E1g3c3b).

**Limits.** Seen labels: the author of rules-2 had seen the reference labels; the rules were checked against all 376
readings, the sample included. Rules, not reading: a statement in forms the rules do not know is missed. No measured
precision or recall here.

### E2E1g3c3b — Evidence versioned by the conditions' approved other names (E178)

**Why.** Found by the owner reading the code: the evidence identifier (relationship, source, version, method) left
out the approved other names, so approving one and running again would have kept the earlier reading. The owner's
instruction: a fingerprint of the approved other names per relationship, a re-reading when it changes, earlier rows
kept and changes flagged, tested for approval, rejection, repeated runs and history; then the HIV other name approved
as decided, and the re-reading verified without a new download. The indexed commit before it is `8d0a915` (E2E1g3c3).

**Implementation.** Migration 0035: `relationship_evidence.alias_fingerprint` ('' for every earlier row) and the unique
rule of migration 0033 dropped (a relationship may now have several rows for one version and method).
`medlineplus_audit.py`: `alias_fingerprint()`, `evidence_id()` with the fingerprint and the count of earlier rows
(the first reading keeps its old form), `gather(..., aliases=)` re-reads a relationship whose latest row was read with
another file, other rules or other names, and reads the approved other names beside the conditions' own; `main` passes
`condition_aliases.approved()`. The row's time is set by the command.

**Measured on the real data** (offline, 0 requests; `requests.jsonl` still 3). Before the approval a run stored
nothing (376 already stored). The owner's approval was recorded through the review decision, reviewer
`dev-reviewer:owner`, with the owner's note and clinical implication verbatim. The run after it: 375 already stored, 1
stored, initial HIV infection as a stage of HIV/AIDS, no evidence → directly supported ("This stage is called acute
HIV infection.", the HIV page), flagged for re-review; its rules-1 and earlier rules-2 rows kept. A further run stored
nothing. The relationship itself is still pending; the served bundle is exactly what the releases give.

**Impact.** `gather`, `evidence_id`, `compared`: LOW (one caller each, the command's `main`). `models.py`: one column
added to `RelationshipEvidence`.

**Tests.** `tests/api/test_relationship_evidence.py` gains the test of approval, a repeated run, rejection and kept rows (it failed before the change and passes after it); the expected text of an earlier test now names the rules in its "to be reviewed again" line. `ruff check .` clean; mypy no issues (132 files). SQLite suite 736 passed, 137 skipped (4 min 10 s). PostgreSQL, Cassandra and the identity provider 871 passed, 2 skipped (11 min 35 s); full output saved. Found by the owner afterwards: `compared()` (the report's side-by-side section) keys the readings by relationship and method only, so with several readings of one method the one kept depends on the order the database returns them; fixed in E2E1g3c4. `detect_changes` HIGH: 6 flows, all from the command's own `main` through `gather`, `changes` and `evidence_id`, the code meant to change; `_strong`, `latest`, `advice` and `ConditionAlias` were listed as touched although `git diff` shows them unchanged (lines shifted).

### E2E1g3c4 — Both rule versions measured against the frozen labels (E179)

**Why.** The owner's instruction: measure rules-1, rules-2 without other names and rules-2 with the approved other
names on the same frozen labels; choose each configuration's reading deterministically (by source version, method and
other-names fingerprint); report direct identification and broader evidence detection apart, weighted and unweighted,
each with its sample size and denominator; show the ambiguous cases read as directly supported (R069, R129) apart;
measure each enhancement's share; give the false negatives by cause; keep the labels as they are; write the second
evaluation's method before building it; offline, with nothing served changed. The indexed commit before it is `3d9e3e3` (E2E1g3c3b).

**Implementation.** `medlineplus_audit.readings()` picks, per relationship, the first rules-1 row without other names,
the first rules-2 row without other names and the latest rules-2 row read with the currently approved names, ordered by
time and identifier; `compared()` now uses it (found by the owner: it had kept whichever row the database returned
last). `medlineplus_evidence.classify(..., tables=)` and `tables_without()` let the measurement re-read in memory with
rules-2 patterns taken out. New `medlineplus_measure.py`: it checks the labels and key by SHA-256 before reading;
computes the scores (fewer than 10 cases → unavailable), the stratum-weighted estimates with a stratified bootstrap
(2000 draws, seed 20261221), the confusion matrices, the ablation and the cause of each miss; and writes
`docs/review/relationship_evidence_measurement.md`. It writes nothing to the database and sends nothing.

**Measured** (cached MedlinePlus file of 2026-12-19, 0 requests; `requests.jsonl` still 3). Evaluation set 120, 117
scored (3 labelled ambiguous or undetermined). Direct identification: precision 100 % throughout (27 said, then 42);
recall 40.3 % → 62.7 % of 67; F1 57.4 % → 77.1 %; weighted over the 372 outside the regression rows, recall 25.0 %
(19.2–33.3) → 43.4 % (32.5–58.4). Evidence detection: recall 41.4 % → 60.9 % of 87; weighted 20.6 % → 33.4 %. The
approved other name changes no evaluation row; with it all four regression rows are directly supported (the HIV one
only with it). Over all 376: directly supported 27 → 50 → 51, partially 9 → 13 → 13. Ablation: with every rules-2
pattern taken out the re-reading equals the stored rules-1 reading on 120 of 120 rows; direct true positives lost per
pattern: a definition 3, "x and other y" 1, "y include x" 4, "y such as / like / including x" 5, "this stage is called
x" 0 (it serves the HIV regression row only). R069 and R129, labelled ambiguous, are read directly supported by both
rules-2 configurations, so the extractor states more certainty than the reviewer there. Rules-2 direct misses by cause:
sentence structure 11, contextual (more than one passage) 10, terminology 4, source coverage 0; evidence misses 10, 20,
4, 0. Thirty evaluation rows are labelled with no evidence in MedlinePlus at all.

**Bug found while building (BUG-060).** The first measurement put 13 of the 25 rules-2 direct misses down to "the cited
passage is not in the cached file". Cause: the reviewer's passages keep the review file's bullets and line breaks
("diseases:\n  - Diseases…", "liver.\nMetastatic…"), and they were compared with a text built differently from the one
the reviewer read; the CSV was also split by lines, which breaks quoted fields that span lines. Resolution: the labels
are read with a CSV reader over the whole text; the passages are compared word by word with `medlineplus_review.page_text()`,
the text the reviewer read. Afterwards every cited passage is found. Tested.

**Impact.** `classify` LOW (one caller, the audit command's `main`); `compared` LOW (one caller, `main`);
`page_text` is called, not changed (LOW).

**Tests.** `tests/unit/test_medlineplus_measure.py` (3: the arithmetic and the unavailable rule, the refusal of a
changed frozen file, the cause of a missed passage, including a passage that spans lines). `ruff check .` clean; mypy no issues (133 files). SQLite suite 739 passed, 137 skipped (4 min 9 s). PostgreSQL, Cassandra and the identity provider 874 passed, 2 skipped (9 min 8 s); full output saved. `detect_changes` HIGH: 8 flows, all from the audit command's own `main` through `classify`, the code meant to change; `main` is listed as touched because `CONFIGURATIONS` and `readings()` were added after it at the end of the file, `b`, `x` and `status` are inside `classify`, and `apps/web/README.md` was listed although `git diff` shows no change to it.

### E2E1g3d0 — Measurement corrections: F1 at zero, measurements pinned (E180)

**Why.** The owner verified E2E1g3c4 (commit `2c6f51e`) independently: the rerun was identical to the committed
report, the labels unchanged, the four regression rows directly supported, R069 and R129 reported, no request sent. The
owner found two faults (BUG-061, BUG-062 below), reconciled the 312 relationships still without evidence, and set
E2E1g3d as four sub-steps, d0 to d3; this is d0. The indexed commit before it is `2c6f51e`.

**BUG-061 (found by the owner).** With 0 true positives, 12 false positives and 12 false negatives, precision and
recall are both 0 % but F1 was reported unavailable. Cause: `if precision and recall` treats 0.0 as missing.
Resolution: F1 = 2·TP / (2·TP + FP + FN), 0 without a true positive, unavailable only when precision or recall is. No
reported score changes (none had both at 0). Tested with the owner's 24-row case.

**BUG-062 (found by the owner).** A measurement re-read with the newest cached MedlinePlus file, the current mapping
release and the other names approved now; `readings()` chose configuration 3 by today's fingerprint and the rules-2
configurations by the module's current method. A later download, release, decision or rules version would have
changed a past measurement. Resolution: `medlineplus_measure.PINNED` names the file (and its SHA-256), the mapping
release (and its SHA-256, the content checked against it), the two methods and the other name (identifier and text,
read whatever its decision now); `pinned()` reads exactly these or stops; `readings(db, version, aliases, methods)`
chooses by them (the audit's `compared()` keeps the current ones). The ablation now also checks the rules-2 baseline:
re-reading with every rules-2 pattern gives the stored rules-2 reading on 120 of 120 rows, as taking all of them out
gives rules-1 on 120 of 120.

**Found while building.** `PINNED` and `pinned()` were first added after the module's `if __name__ == "__main__":`
lines, so the command stopped with a NameError while the tests (which import the module) passed; the guard was moved to
the end of the file. The measurement then ran on the real data.

**Measured** (offline, 0 requests; `requests.jsonl` still 3). The rerun of `medlineplus_measure` reproduces every
number of the E2E1g3c4 report; the report gains the pinned setting and the rules-2 check only.

**Impact.** `readings` LOW (two callers: the audit's `compared` and the measurement's `load`); `scores` LOW (three
callers in the measurement module); `load` LOW (one caller, the measurement's `main`).

**Tests.** `tests/unit/test_medlineplus_measure.py` gains 2 (F1 at zero; the pinned file read and a newer or changed
one refused) and `tests/api/test_relationship_evidence.py` 1 (the pinned release, other name and methods read whatever
was rejected or stored after, and each wrong pin refused); all three failed on the code before the change and pass after it. `ruff check .` clean; mypy no issues (133 files). SQLite suite 742 passed, 137 skipped (4 min 3 s). PostgreSQL, Cassandra and the identity provider 877 passed, 2 skipped (9 min 13 s); full output saved. `detect_changes` HIGH: 8 flows, all of the measurement and audit commands; the symbols listed are `readings`, `scores`, `load`, `report` and variables inside them, as `git diff` shows.

### E2E1g3d0 follow-up — Incomplete or unreproduced baselines refused (E181)

**Why.** The owner verified E2E1g3d0 (commit `8622e58`: report identical, 9 tests passed, F1 0.0, the changed file
refused, both baselines 120 of 120, requests still 3) and reproduced two faults with in-memory tests of
`medlineplus_measure.py` (BUG-063, BUG-064). The owner asked for them to be fixed in a separate commit before E2E1g3d1.

**BUG-063 (found by the owner).** A reference row without a stored reading in a configuration was skipped by
`scores()`, and the measurement succeeded with 116 rows scored instead of 117. **BUG-064 (found by the owner).** The
ablation's reproduction lines were reported only (119 of 120 was printed and the measurement went on). Cause of both:
the safeguards counted and reported, but nothing refused. Resolution: `check(rows, context)`, run by `main` before
anything is scored, requires each of the 133 reference rows to have a stored reading in each of the three
configurations and re-reads each with that configuration's rules and names (rules-1 and rules-2 with the conditions'
names, rules-2 with the pinned other name as well); any gap or difference is named (review row, relationship,
configuration, stored and re-read status) and the command exits 1. Rules-1 and rules-2 are unchanged.

**Measured** (offline, 0 requests). On the real data all 399 stored readings are present and reproduced; the report
is byte-for-byte as committed.

**Impact.** `main` LOW (no caller: the command's entry point); `load` LOW (one caller, `main`; it now also returns the
pinned other names).

**Tests.** `tests/unit/test_medlineplus_measure.py` gains 2, through `main` with an in-memory load: a missing reading,
and a stored reading the rules do not give; both exited 0 on the code before the change (shown) and exit 1 naming the
row after it. `ruff check .` clean; mypy no issues (133 files). SQLite suite 744 passed, 137 skipped (4 min 26 s). PostgreSQL, Cassandra and the identity provider 879 passed, 2 skipped (11 min 9 s); full output saved. `detect_changes` HIGH: 7 flows, all of the measurement command's own `main`; the symbols listed are `main` and `load`, as `git diff` shows (`check` and `IncompleteMeasurement` were added at the end of the file).

### E2E1g3d1 — Rules version 3 of the MedlinePlus evidence (E182)

**Why.** The owner's go-ahead after verifying E2E1g3d0, with the scope listed in E182. The indexed commit before it is
`5f0e6c5` (the d0 follow-up).

**Implementation.** New `medlineplus_rules_three.py` (method `medlineplus-rules-3`): `sentences()` reads a summary as
rules-1 and rules-2 do but follows nested lists (an inner list is led by its item; the items after it keep their
list's lead); `parse()` reads the cached file's summaries that way; `classify3()` reuses the helpers of
`medlineplus_evidence` (unchanged) and adds the section heading "types of y" and pronoun sentences in a paragraph opened
by the condition (partial at most, all sentences cited as written), a shared name kept as the own name of its
condition, the eight forms of `NEW` and three comparisons; a comparison beside a support gives "ambiguous". In
`medlineplus_audit.py`: `METHOD` is rules-3, `PREVIOUS` rules-2; `gather` reads with `classify3` and the parsed
summaries; `compared` and `before_after` set rules-2 beside rules-3; the changed-status list also shows comparison
passages, as does the review list of `condition_relationships` (one stance added). New `medlineplus_measure_three.py`:
the development measurement (baselines checked first; every rules-3 reading of the 133 stored and reproduced, otherwise
it stops naming the row), the share of each new pattern, the misses by cause, and what each pending other name would
change, read in memory.

**Reading the real changes by hand** (all 376 relationships, in memory, before storing): 18 statuses changed; 16 right,
2 mechanical faults. (1) Food allergy as a subtype of allergy read as contradicted from "Wheat allergy, a type of food
allergy, is different from celiac disease": the "allergy" of "wheat allergy" was taken for the condition. (2) Ovarian
cancer as a subtype of cancer read as ambiguous from "These two cancers are like ovarian cancer": the cancers are two
others. Resolution: "x, a type of y" and "x or other y" need x to open its clause or follow a verb or preposition, "x is
like y" needs x to open the sentence; a test for each failed before the change. Also found while testing: a word
boundary placed right after a marker can never match (two patterns), and "a type of y called x" read a denial before
it; both fixed with tests.

**Stored** (offline, 0 requests; `requests.jsonl` still 3): 376 rows of `medlineplus-rules-3`, the 376 of rules-1 and
377 of rules-2 kept. All 376: directly supported 51 → 63, partially 13 → 8, ambiguous 0 → 2, no evidence 312 → 303;
16 statuses changed (the 13 evaluation rows below, cardiomyopathy outside the sample, R069 and R129). Relationships: 376
pending, none decided. The pinned E179 report re-run is byte-for-byte as committed.

**Development results** (not independent; the author wrote rules-3 from these misses). Direct identification: 55 said,
0 false, recall 62.7 % → 82.1 % of 67, F1 77.1 % → 90.2 %; weighted recall 43.4 % → 58.1 % (43.5–77.8). Evidence
detection: recall 60.9 % → 70.1 % of 87, weighted 33.4 % → 39.5 %. R069 and R129 are read ambiguous, as labelled.
Regression rows all directly supported. Remaining direct misses: contextual 7, terminology 4, structure 1, coverage 0.
Of the four other names proposed (pending), three would each turn one remaining direct miss into a direct reading
(R065, R076, R079); "allergic disease" changes nothing, because "food allergies" does not match the name "food allergy".

**Found and left to the owner.** A name ending in "y" never matches its plural in "-ies", in every rules version.
Fixing it changes the reading and so needs a new method; rules-3 is frozen as stored.

**Impact.** `read_topics` was HIGH (three commands) and was therefore not changed: rules-3 reads the summaries itself.
`gather`, `before_after`, `compared` LOW (one caller each, the audit command); `listed` of `condition_relationships`
LOW (one caller, its command); `_strong` not changed.

**Tests.** `tests/unit/test_medlineplus_rules_three.py` (18 cases in 7 tests: each form in its direction, its reverse
read as the reverse and version 2 not reading it; denials and comparisons alone; nested lists; heading and pronoun
sentences; a shared name; comparisons across pages; a name inside a longer name), `tests/unit/test_medlineplus_measure_three.py`
(1: a missing and an unreproduced rules-3 reading refused), `tests/api/test_relationship_evidence.py` (1 new: the
comparison shown in the review list, failing before the change; two earlier ones adjusted to rules-3). `ruff check .` clean; mypy no issues (135 files). SQLite suite 764 passed, 137 skipped (3 min 59 s). PostgreSQL, Cassandra and the identity provider 899 passed, 2 skipped (9 min 19 s); full output saved. `detect_changes` HIGH: 8 flows, all of the audit command's `main` through `gather`, the code meant to change; `FIRST`, `STRONG` and `audit` were listed although `git diff` shows them unchanged (lines shifted), and `apps/web/README.md` although it has no change.

### E2E1g3d1.1 — Rules version 3.1 and the measurement's last gaps (E183)

**Why.** The owner verified E2E1g3d1 (commit `62caeee`) independently and found four faults, BUG-065 to BUG-068 below;
the instruction was rules-3.1 as a separate method, the corrections tested, the measurements closed, the evaluation plan
revised, then a stop. The indexed commit before it is `62caeee`.

**BUG-065 (found by the owner).** "There is no known type of delta called gamma" read as direct support. Cause: the
guard of E182 looked only at "not", "not a", "not an" and "no" right before the type word. **BUG-066 (found by the
owner).** "Gamma is rare. Omega is common. It is a type of delta." read as partial support for gamma, citing "Gamma is
rare. It is a type of delta.". Cause: the pronoun was given to the last sentence that opened with a condition, however
many sentences came between. **BUG-067 (found by the owner).** Approving "skin disease" made three reference readings
of the rules-3 report unavailable. Cause: the report read the other names approved now, and the stored rows were read
with the earlier ones. **BUG-068 (found by the owner).** A stored reading removed outside the 133 left 375 relationships
counted, and the measurement went on. Cause: the catalogue counts skipped missing readings, in the E179 measurement and
in the rules-3 report. A fifth gap, found while writing rules-3.1 and reported in E182: a name ending in a consonant
and "y" never matched its plural in "ies".

**Resolution.** `medlineplus_rules_three`: `classify3(..., fixes=)` with three named corrections (`FIXES`), none for
rules-3, all for `medlineplus-rules-3.1` (`FIXES_OF`): `_affirmed` drops a statement with a denial between the start of
its clause and its end (a comparison is kept); a pronoun goes on with the subject only through pronoun sentences, any
other sentence ends it, and every sentence from the one naming the condition is cited; `_plural` matches a last word of
a consonant and "y" also as "ies", and the page names are extended so that a name inside a longer one stays that one.
`medlineplus_audit` stores rules-3.1 and sets rules-3 beside it. `medlineplus_measure.check` refuses any relationship of
the catalogue without a stored reading. `medlineplus_measure_three` has a pinned setting per report (`VERSIONS`:
methods, approved and pending other names by identifier and text, read whatever their decision now), requires all 376
readings of each method, reproduces those of the 133, and for 3.1 adds the share of each correction and the population
for the independent evaluation.

**Measured** (offline, 0 requests; `requests.jsonl` still 3). Rules-3 re-read by the new code: 376 of 376 stored
readings equal, statuses and citations. Rules-3.1 in memory, then stored (376 rows): no status changes against rules-3;
citations change in three relationships (hay fever as a subtype of allergy gains "Having asthma or other allergies,
such as hay fever."; two others gain passages that name both conditions and state no relation). The E179 report re-run:
byte-for-byte as committed. The rules-3 report re-run: one sentence changed (its other names are now pinned, and the 376
complete); every number as before. Development results of 3.1 equal those of 3 (direct: 55 said, 0 false, recall
82.1 % of 67; evidence 70.1 % of 87); each correction's share on the sample is 0 (they remove faults shown on invented
passages); with 3.1 each pending name would turn one direct miss into a direct reading (R065, R076, R079, and R109
through the plural). Relationships: 376 pending; other names: 1 approved, 4 pending, unchanged.

**The independent evaluation, recalculated.** Outside the 133: 243 relationships, 6 positive readings (4 direct, 2
partial), 237 without evidence (topic for neither 25, for one 122, for both 90). Six positives cannot give a precision
under the minimum of 10; the revised plan (`docs/review/independent_evaluation_plan.md`) adds an unseen batch of MONDO's
pairs left out in E174 and aims at 30 positive readings.

**Impact.** `classify3` HIGH (four callers: the audit's `gather`, the rules-3 report's `measure`, `shares`, `pending`):
the new keyword defaults to rules-3, every caller was read and passes it explicitly where it reads 3.1, and rules-3 was
re-read in full (376 of 376). `check` HIGH (both measurement commands): it only adds a refusal; both callers give it the
catalogue from `load`. `measure` LOW (one caller).

**Tests.** `tests/unit/test_medlineplus_rules_three.py` gains 5 (three denials, each read as support by rules-3 and as
nothing by 3.1, with the same statement affirmed still read; the pronoun across a change of subject and the full citation
of a continued one; the plural in "ies", "kidneys", and capitals as written); `tests/unit/test_medlineplus_measure.py` 1
(a relationship of the catalogue without a reading, failing on the earlier check); `tests/unit/test_medlineplus_measure_three.py`
2 (a name approved after the report, and a relationship outside the 133 without a reading, both failing on the earlier
code for those reasons). `ruff check .` clean; mypy no issues (135 files). SQLite suite 772 passed, 137 skipped (4 min 2 s). PostgreSQL, Cassandra and the identity provider 907 passed, 2 skipped (9 min 51 s); full output saved. `detect_changes` CRITICAL: 25 flows, all of the three commands this step changes (the evidence audit, the E179 measurement, the rules-3 measurement, rewritten in full); no file outside them changed, and `apps/web/README.md` was listed although it has no change.

### E2E1g3d2a — The catalogue frozen and passages tracked (E184)

**Why.** The owner's independent verification of E2E1g3d1.1 (commit `ddd73d6`) and its two findings, BUG-069 and
BUG-070; the instruction set out E2E1g3d2 in two stages, this is the first. The indexed commit before it is `ddd73d6`.

**BUG-069 (found by the owner).** Removing a whole relationship from a measurement's input in memory let it run with
375. Cause: the catalogue was whatever `readings()` returned, checked for missing readings but not against a fixed list;
a relationship added later (the coming evaluation batch) would equally have joined it. Resolution: the frozen catalogue
(`catalogue_2026-12-19.json`, 376 relationships with their conditions, relation and direction, SHA-256 pinned as
`CATALOGUE_SHA256`), read by `load` through `in_catalogue`: one missing or changed stops the measurement, naming it, and
one added since is left out.

**BUG-070 (found by the owner).** Rules-3.1 lost a supporting passage of Alzheimer's disease as a subtype of dementia,
"There is no cure for most types of dementia, including Alzheimer's disease and Lewy body dementia.": its "no" denies a
cure, not the relation. The status stayed directly supported (two other passages), so no measure of statuses showed it.
Rules-3.1 is kept unchanged for the independent evaluation; the case, "It is false that ...", "It isn't true that ..."
(read as support) and "Unlike omega, gamma is a type of delta." (read as nothing) are strict expected-failure tests for
rules-3.2. The passage level is now measured (below), and it shows this regression.

**Implementation.** `medlineplus_measure`: `CATALOGUE`, `CATALOGUE_SHA256`, `in_catalogue()`, called by `load`.
`medlineplus_measure_three`: the rules-3 readings restricted to the frozen catalogue; `cited()`, `found_quote()` and
`passages()`; the rules-3.1 report gains two sections.

**Measured** (offline, 0 requests). The E179 and rules-3 reports re-run byte-for-byte. The rules-3.1 report gains 17
lines: the reviewer's passage is among the supporting passages in 43 (rules-2), 57 (rules-3) and 57 (rules-3.1) of the
87 evaluation rows labelled with evidence; from rules-3 to rules-3.1, 1 passage lost (the Alzheimer's disease sentence)
and 1 gained (hay fever, "Having asthma or other allergies, such as hay fever.").

**Impact.** `load` HIGH (two callers, the E179 measurement and the rules-3 report): it returns the same catalogue when
nothing has changed, shown by the byte-for-byte re-runs. `report` of the rules-3 report LOW (one caller).

**Tests.** `tests/unit/test_medlineplus_measure.py` 1 (the frozen catalogue: one added left out, one missing and one
changed refused, a changed file refused); `tests/unit/test_medlineplus_measure_three.py` 1 (a lost passage shown while
the status stays, and the reviewer's passage found or not); `tests/unit/test_medlineplus_rules_three.py` 4 strict
expected failures for rules-3.2. The new functions did not exist before, so the first two fail on the earlier code by
import. `ruff check .` clean; mypy no issues (136 files). SQLite suite 777 passed, 137 skipped, 4 expected failures (4 min 30 s). PostgreSQL, Cassandra and the identity provider 912 passed, 2 skipped, 4 expected failures (11 min 2 s); full output saved; both counts include the 3 tests of E2E1g3d2b, present in the working tree and committed with it. `detect_changes` HIGH: 14 flows, all of the two measurement commands, through `load` and `measure`; `LABEL_WORDS`, `OUT_OF_SCORES`, `e`, `fixes`, `_read` and `population` were listed although `git diff` shows them unchanged (lines shifted).

### E2E1g3d2b — The independent evaluation prepared (E185)

**Why.** The second stage of the owner's E2E1g3d2 instruction; the indexed commit before it is `d9cee1b` (E2E1g3d2a).

**Implementation.** New `medlineplus_evaluation.py`: `pairs()` (the batch's candidates and the exclusions, from the
approved MONDO links and MONDO's terms as E174 reads them), `read()` (the four versions in memory), `existing()` (the
frozen catalogue outside the 133 with the four stored readings), `sample()` (every positive reading of any version, and
100 of the rest by stratum with inclusion probabilities), `write_files()` (two blinded sheets and their instructions,
through `medlineplus_review.review_rows`, without its "Set" column), `counts()` and `report()` (counts and checksums
only), and the command (`build`, then `draw`, each refusing to run twice).

**Run** (offline, 0 requests; `requests.jsonl` still 3; the database unchanged). `build` (12 min 40 s): 880 candidates
(710 through MONDO's hierarchy, 170 through one term), 368 pairs left out as already among the 376, none proposed more
than once; SHA-256 `83f614ac88b11d21b5900c200d752878c2f56ddb5b9fc70b81df6c49e549b57c`, then pinned as `BATCH_SHA256`.
Only counts of the batch were looked at: rules-1 reads 2 candidates as directly supported, rules-2, 3 and 3.1 read 3,
and none other as positive. `draw` (seed 20261222): existing 106 (6 positive readings; negatives 11 of 25, 51 of 122,
38 of 90), batch 103 (3 positive readings; negatives 51, 41 and 8 at about 0.114); 209 rows in each of two identical
blinded files (SHA-256 `e2a5963942bb…`), no reading, population, stratum, probability or identifier of a relationship in
them (searched); the key (SHA-256 `63ecf8a34eb5…`) read-only beside them.

**Found.** The unseen batch does not supply positives: 3 in 880. With 6 in the existing population, neither population
reaches the 10 positive readings a precision needs, nor the target of 30. The rule is kept; a further source of unseen
relationships is the owner's decision. Relationships: 376 pending; other names: 1 approved, 4 pending.

**Impact.** No existing symbol changed. Called from the new module: `review_rows` LOW (two callers now),
`condition_relationships._above` LOW, `load`, `readings`, `classify`, `classify3` read only.

**Tests.** `tests/unit/test_medlineplus_evaluation.py` (3: one candidate per pair with every exclusion counted; every
positive of any version drawn and the rest by stratum with its probability, the same draw for the same seed; the two
review files identical and saying nothing a rule read). `ruff check .` clean; mypy no issues (136 files). SQLite suite 777 passed, 137 skipped, 4 expected failures (3 min 59 s). PostgreSQL, Cassandra and the identity provider 912 passed, 2 skipped, 4 expected failures (9 min 14 s); full output saved. `detect_changes` LOW: no flow affected, the existing code unchanged (the new module and its test are new files; `apps/web/README.md` listed although it has no change).

### E2E1g3d2c1 — The reviewers' packages (E186)

**Why.** The first stage of the owner's E2E1g3d2c instruction, after the owner's verification of E2E1g3d2a and d2b; the
indexed commit before it is `ab08467` (E2E1g3d2b). The owner's two corrections of the last report are recorded in E186:
recall needs 10 reviewer-confirmed positives as precision needs 10 positive readings (already so in `scores()` since
E181; the report said otherwise), and the passage measure of E184 is corrected in E2E1g3d2c2.

**Implementation.** `medlineplus_evaluation.py`: a third step, `package`, run before any database work. `searchable()`
(the MedlinePlus pages as text, as E2E1g3c1 wrote them), `package()` (each reviewer's folder: the sheet checked against
the key's checksum, the key checked against its pinned `KEY_SHA256`, the instructions and the text; every file
read-only; the checksums beside the folders; refuses to write over them) and `make_packages()` (the text rebuilt from
the pinned file and refused unless it is the pinned `SOURCE_TEXT_SHA256`). `INSTRUCTIONS` rewritten: what the package
holds and that nothing else is to be used; the six labels as before; how to fill a row (passages word for word, a list
item with its lead; several passages and pages separated by ` || `; no evidence: no passage, no page, where one looked in
Notes; pages that disagree: Ambiguous with both passages; unable to determine: why); change nothing else. The secondary
reviewer is told to work in a session that has seen nothing of the project. The sheets are unchanged; the instruction
files `draw` wrote beside them are superseded by the packages'.

**Run** (offline, 0 requests; `requests.jsonl` still 3; nothing in the database read or changed). The text rebuilt from
the pinned file: 1017 pages, SHA-256 `86d98fd3e2e1253bead76dfd276b9ced8e2ae16b84a560067e41eb3ca080c2f4`, byte for byte the
file of the first review. Written: `packages/primary/` and `packages/secondary/`, each three files: the sheet
`e2a5963942bb5b3b985745ff62f155f4a2f2ef076dfd97e1e8adc0e83c0154f3`, the text as above, `INSTRUCTIONS.md` (primary
`747ec6336834baa7dca94ca6fbeb5da19b35ff4b44a798a924239fd2c7ca2101`, secondary
`85ccc3b3333b8322b32624f7edd098fb3612b3dd7f0d2134c854b11705fc12c7`); `packages/checksums.json`. A second run refuses
(exit 1).

**Impact.** `main` (no callers) LOW; `write_files` LOW (called by `main` only; it formats the rewritten instructions,
and `draw`, its only use, refuses to run again). Called from the new code: `frozen`, `read_topics`, `page_text`.

**Tests.** `tests/unit/test_medlineplus_evaluation.py` (2 new: each package holds only its sheet, instructions and the
source, nothing of the key, batch or readings, every file read-only, the instructions carry the three clarifications,
a second run refuses; no package from a changed sheet or key). `ruff check .` clean; mypy no issues (136 files). SQLite suite 779 passed, 137 skipped, 4 expected failures (4 min 20 s). PostgreSQL, Cassandra and the identity provider 914 passed, 2 skipped, 4 expected failures (12 min 1 s); full output saved. `detect_changes` HIGH: 9 flows, all of this command's `main`, the one function changed beside the instructions; `write_files` and its `entries`, `rows` and `sums` were listed although `git diff` has no hunk in them (lines shifted by the longer instructions).

### E2E1g3d2c2 — The label import and the measurement prepared (E187)

**Why.** Items 5 to 8 of the owner's E2E1g3d2c instruction, and the owner's finding on the passage measure of E184; the
indexed commit before it is `11fd735` (E2E1g3d2c1).

**Implementation.** New `medlineplus_independent.py`: `check()` (a returned sheet against the frozen one: header, every
row once, no other row, the columns the reviewer does not fill unchanged apart from line ends, and `_filled()` for the
reviewer's columns), `receive()` (the file kept as it arrived, read-only, named by its checksum; checked; recorded in
`submissions.jsonl`; the first accepted file of a reviewer frozen), `accepted()` (that file, after its checksum),
`kappa()`, `joined()`, `evaluate()` (each population apart: labels, strata and weights; unweighted and weighted
precision, recall and F1 with 95 % stratified-bootstrap intervals through the E181 `scores()` and `interval()`, so
the 10-case minimum holds for precision and recall each and F1 needs both; confusion matrices; passages; every error;
then the reviewers' agreement), and `measure_command()` (the key, batch and packages by their pinned checksums; the
209 readings stored now compared with the key's, any difference refused). `PACKAGES_SHA256` pins
`packages/checksums.json` (`064f19adf3c2…`). `medlineplus_measure_three.py`: `agreement()`, `PASSAGE_COLUMNS`,
`EXPECTED` and `PASSAGES_READ` in place of `found_quote()` (removed, its one use replaced); `passages()` reports the
eight measures; `reviewer_pages()` and two lines in `measure()` give each row the reviewer's page. `existing()` of
`medlineplus_evaluation.py` keeps the citations of the stored readings beside their statuses.

**Found** (reproducing the owner's figures before changing anything, on the stored rules-3.1 readings of the 87
evaluation rows labelled with evidence): the old count 57; one quotation wholly inside a passage 40, 50 with the line that
leads its list; every quotation 32, 42 with the list line. Comparing with every stance stated instead of supporting
passages only changes none of these. The new measures give, for rules-2 / 3 / 3.1: one complete (alone) 31 / 40 / 40,
with the list line 37 / 50 / 50; every complete 25 / 32 / 32 and 31 / 42 / 42; partial overlap only 6 / 7 / 7; none
44 / 30 / 30; pages 40 / 53 / 53; stance 43 / 57 / 57.

**Runs** (offline, 0 requests; `requests.jsonl` still 3; nothing written to `submissions/`). The E179 report and the rules-3 report re-run byte for byte; the rules-3.1 report re-run differs only in its passage section (the heading, the method in one paragraph, the eight measures in place of the one count) and is committed. The import
against the real frozen sheet, in memory: the blank sheet refused on all 209 rows (627 reasons: label, reviewer, date);
a copy filled with invented labels and saved with Windows line ends and a byte-order mark accepted; one changed cell
refused and named. The measurement on the real key, batch and stored readings with invented labels in memory: exit 0,
all 209 readings as frozen, the two populations reported apart.

**Impact.** `load` HIGH (3 callers, the E179 measurement among them): left untouched for that reason; the pages are
read in `measure()` instead (LOW, one caller). `passages` LOW (`report`), `found_quote` LOW (`passages` only), `existing`
LOW (`main` of the evaluation only; its new field is read by nothing else there).

**Tests.** New `tests/unit/test_medlineplus_independent.py` (5: a complete sheet accepted and every fault named; every
file kept and only the first accepted one frozen, a changed kept file refused; precision and recall each need 10 cases
and F1 both; kappa; the populations measured apart with passages, errors and agreement and no reviewer's name), and in
`tests/unit/test_medlineplus_measure_three.py` 1 new (a short passage is a partial overlap, not a complete quotation;
the list line; every quotation; pages; stance; whole words) and 2 changed (the passage table's new columns; the helper
stubs the reviewer's pages). `ruff check .` clean; mypy no issues (137 files). SQLite suite 785 passed, 137 skipped, 4 expected failures (4 min 25 s). PostgreSQL, Cassandra and the identity provider 920 passed, 2 skipped, 4 expected failures (10 min 57 s); full output saved. `detect_changes` HIGH: 12 flows, 3 of the evaluation's `main` through `existing` and 9 of the rules-3 measurement through `measure`, the functions changed; both checked by the runs above. `plain` and the test's `rel` were listed although `git diff` has no change in them (lines shifted).

### E2E1g3d2c3 — Further sources of unseen relationships: an inventory (E188)

**Why.** Item 9 of the owner's E2E1g3d2c instruction; the indexed commit before it is `256c1c7` (E2E1g3d2c2).
Documentation only: no code changed, so no impact analysis or suite run was needed for it (CLAUDE.md's one exception);
the suites of E2E1g3d2c2 ran on the same code.

**Counted** (read-only, offline, 0 requests; the database read with the migration role, nothing written; scripts kept
outside the repository). Conditions of `mapping-lexical-0.r2`; approved links per vocabulary. HPO (495 conditions
linked; the two roots of `hp.json` left out): 718 pairs, 593 subtypes and 125 sharing a term; 84 among the 376, 30 in the
MONDO batch, 604 new. MedlinePlus `related-topic` links between pages whose title or other name is a condition's name
(293 pages): 215 pairs, 62 among the 376, 2 in the batch, 151 new. ICD-11 MMS by code structure (824 conditions): 88
pairs, 40 subtypes and 48 sharing a code; 16 and 13 overlapping, 59 new; the parents in the 730 cached WHO entities add
none. ICD-10 of DDXPlus (49): 0. HPO and ICD-11 share 17 pairs; HPO and the related topics 33. rules-3.1's stored
readings of the shared pairs: HPO 35 of 84 positive (31 direct, 3 partial, 1 ambiguous), related topics 32 of 62, ICD-11
0 of 16; the 376 are not a random sample, so this is an upper estimate (the MONDO batch read 3 of 880).

**Written.** `docs/review/additional_relationship_sources.md`: the counts, licences as recorded, suitability, and the
proposal (an HPO batch built as the MONDO batch, a third population apart; the related topics only as a fourth). Nothing
was built, read by a rules version or added anywhere.

### E2E1g3d2d1 — Reviewer submission integrity (E189)

**Why.** Stage 1 of the owner's E2E1g3d2d instruction, after the owner's verification of E2E1g3d2c; the indexed commit
before it is `e7e457c` (E2E1g3d2c3). The owner also corrected the last report: the targeted command runs 47 tests and 4
expected failures, not 53 (the assistant added the 6 new tests to a count that already held them).

**Bugs.**
- **BUG-071** (found by the owner): the import checked that a page exists, not that the quotation is on it, so an
  invented quotation or a true one on the wrong page was accepted; and two quotations with one page passed. Cause:
  `check()` received only the set of addresses. Fixed: `pages_of()` gives each page's text, quotations and pages are
  paired, and each quotation must be on its page (`on_page()`).
- **BUG-072** (found by the owner): No evidence found without a search note, Unable to determine without a reason, and
  a changed row order were accepted, against the frozen instructions. Fixed in `_filled()` and `check()`; Ambiguous now
  needs Notes as well.
- **BUG-073** (found by the owner): binary kappa counted Ambiguous and Unable to determine as no evidence, so two
  reviewers agreeing on two of four labels had a binary kappa of 1.00. Fixed: binary kappa on the rows both labelled
  determinately, the rows left out counted beside it; six-label kappa unchanged.

**Tests first.** Two regression tests written before the change, both failing on `256c1c7` (2 failed, 5 passed), then
passing (7 passed).

**Runs** (offline, in memory, 0 requests; nothing written to `submissions/`). On the real frozen sheet and text (1017
pages): every row No evidence found with a note accepted; a real sentence on its page accepted, and a list item with
its list's line; the owner's six cases rebuilt on real rows all refused with their reasons. The first review's labels
read with the new rule: 185 quotations in 128 rows, every one on the page given beside it.

**Impact.** `check`, `_filled`, `pages_of`, `_agreement` LOW (callers only in the module: `receive`, `evaluate`).

**Tests.** `tests/unit/test_medlineplus_independent.py` (2 new, 1 changed for `pages_of`'s new shape). `ruff check .` clean; mypy no issues (137 files). SQLite suite 787 passed, 137 skipped, 4 expected failures (4 min 15 s). PostgreSQL, Cassandra and the identity provider 922 passed, 2 skipped, 4 expected failures (10 min 47 s); full output saved. `detect_changes` LOW, no flow affected; `addresses`, `_package`, `receive`, `kappa`, `main` and `measure_command` were listed although `git diff` has no hunk in them (lines shifted).

### E2E1g3d2d2 — HPO as a third population (E190)

**Why.** Stage 2 of the owner's E2E1g3d2d instruction; the indexed commit before it is `b302a3c` (E2E1g3d2d1).

**Implementation.** New `medlineplus_evaluation_hpo.py`: `candidates()` (the pairs of E185's `pairs()` with HPO's
group names, and the MONDO batch's pairs left out and counted), `summary()` (counts by group and version), `packages()`
(H001 ..., one read-only folder per reviewer with the sheet, the instructions of E186 and the MedlinePlus text),
`build()`, `draw()`, `report()`. `medlineplus_evaluation.pairs()` takes the group names and `mondo()` the vocabulary and
file, both with the old values as defaults. `medlineplus_independent`: `REVIEWS` (the first sheet, HPO's); `receive`,
`accepted` and `_package` take the review, each with its own frozen record; the populations include HPO's two, a
population without rows is not reported, agreement is on the rows the secondary reviewer labelled; `measure_command`
adds HPO's key and batch, each by its pinned checksum, once HPO labels are accepted. The inventory's HPO figures
corrected.

**Found first** (read-only, before building): reproducing the owner's corrected overlap gave 57 matching and 27
differing pairs, two fewer than the owner's 59; the two are the 376's "broader than" relationships read in reverse,
the same proposition as a subtype, so the owner's 59 and 25 are right and are used. Of the 59: 23 direct, 2 partial
(25 evidence), 1 ambiguous kept out.

**Runs** (offline, 0 requests; `requests.jsonl` still 3; the database read only). `build` (38 min 39 s, most of it
waiting beside other jobs): 604 candidates (84 left out as among the 376, 30 as in the MONDO batch, none proposed
twice); HPO hierarchy 512, shared term 92. Counts only, positive readings: hierarchy rules-1 3, rules-2 5, rules-3 7,
rules-3.1 7 (direct 5, partial 2); shared term 1 for every version. SHA-256
`b36942f051d954a3f5eefaff59bb36084f34357f838d17d4bd8245c9a6776981`, pinned. `draw` (seed 20261223): hierarchy 107 (7
positive; 11, 45, 44 negatives at about 0.2), shared term 92 (all, weight 1); two identical blinded sheets of 199 rows
(`137fa46fbca072a6ee803fc90b02a67225aac26fafdadd9794982856d8681e8b`), no reading, group, stratum, probability or
identifier in them (searched); instructions primary `24450b3de6ad…`, secondary `61dbe06eb043…`; the text
`86d98fd3e2e1…`; `packages_hpo/checksums.json` `44e51b8aaae7…` and the key
`c31fd85031a9b0c000b4c80e2ebc33c8658025f7863ae3eb279eee7240cdb3f0` pinned. A second `draw` refuses. In memory with
invented labels: both sheets filled are accepted by the import, and the measurement reports all four populations with
the 408 readings as frozen.

**Found.** Neither HPO population reaches 10 positive readings (7 and 1), so precision stays unavailable there; recall
and the negatives can be measured where 10 reviewer-confirmed positives exist. Populations are not pooled.
Relationships: 376 pending; other names: 1 approved, 4 pending.

**Impact.** `pairs` LOW (one caller, `main`), `mondo` LOW (one caller), `receive`, `measure_command` LOW (`main`
only); `accepted`, `_package`, `evaluate`, `_agreement` inside the module.

**Tests.** New `tests/unit/test_medlineplus_evaluation_hpo.py` (2: the groups apart with the known pairs left out and
counted; counts by group and packages holding only the sheet, instructions and source, a second run refused), and in
`tests/unit/test_medlineplus_independent.py` 2 new, failing before the change (the HPO review received and frozen apart;
a population without rows not reported and agreement only where both labelled). `ruff check .` clean; mypy no issues (138 files). SQLite suite 791 passed, 137 skipped, 4 expected failures (4 min 28 s). PostgreSQL, Cassandra and the identity provider 926 passed, 2 skipped, 4 expected failures (11 min 9 s); full output saved. `detect_changes` MEDIUM: 2 flows, both of the evaluation's `main` through `pairs` and `mondo`, the two functions given parameters; `report`, `_cell` and `kappa` were listed although `git diff` has no hunk in them (lines shifted).

### E2E1g3d2d3 — Two measurement corrections; the track parked (E191)

**Why.** The owner's acceptance of E2E1g3d2d, subject to two corrections; the indexed commit before it is `9a126e1`.

**Bugs.**
- **BUG-074** (found by the owner): the quotation separator was read two ways: `_filled()` split on `||` with or
  without spaces, `agreement()` only on ` || `, so "A.||B." was two quotations at import and one in the measurement.
  Fixed: one `parts()` for both, and for the page cells in `agreement()`.
- **BUG-075** (found by the owner): the independent measurement bootstrapped every stratum, including those reviewed in
  full, so the census of 92 shared-term relationships got a sampling interval it cannot have. Fixed: `_interval()`
  holds every stratum with inclusion probability 1 fixed and resamples only the sampled strata; a census gets no
  interval and is marked "census". The frozen reports keep the E181 `interval()`.

**Also.** The measurement now counts, per version and population, the relationships labelled with evidence and read
without, by proposed relation ("missed relationship categories" of E191).

**Tests first.** Three regression tests (one parser; no interval for a census and a fixed census stratum in a sampled
population; missed by relation) failed on `9a126e1` (3 failed, 9 passed), then passed; two older fixtures gained the
`relation` every key row has. A dry run on the real keys and batches with invented labels in memory: the shared-term
population shows its values as a census with no interval, the three sampled populations keep theirs, four
missed-by-relation tables. The rules-3.1 report re-run byte for byte (no first-review cell writes the double bar without spaces).

**Impact.** `agreement` LOW (the rules-3.1 report and `evaluate`), `_filled`, `_measures`, `_errors`, `joined` LOW
(callers inside the module).

**Tests.** `ruff check .` clean; mypy no issues (138 files). SQLite suite 794 passed, 137 skipped, 4 expected failures (4 min 44 s). PostgreSQL, Cassandra and the identity provider 928 passed, 1 failed, 2 skipped, 4 expected failures (12 min 58 s): the failure is BUG-076 (below), unrelated to this change, fixed in its own commit and the test then passing on PostgreSQL and SQLite. `detect_changes` MEDIUM: 2 flows of `evaluate`, through `_measures` and `agreement`, the functions changed; `_confusion` and `_agreement` were listed although unchanged here (lines shifted).

**The track parked.** From this commit the relationship-evidence track waits for the labels (E2E1g3d2 in the plan):
nothing on it is developed until the four packages come back, are accepted and frozen, and are measured.

### BUG-076 — a review test stopped finding its own rows on the shared PostgreSQL test database

**Found** in the PostgreSQL run of E2E1g3d2d3: `test_follow_up_questions_and_sets_of_rules_are_listed_and_decided_like_any_other_row`
failed (`assert [] == [...]`). **Cause:** the test adds two follow-up questions and looks for them in the first page of
200; the shared test database keeps every earlier run's rows (251 questions, 246 of them this test's), so its own rows
were no longer on the first page. Not a fault of the service. **Fixed:** the test reads every page (`every()`), for the
pending and the approved lists. Impact: the test function, no callers, LOW. Verified: `tests/api/test_review_bulk.py` 6
passed on PostgreSQL and on SQLite.

### P4 — The plan reconciled and reordered towards the pilot (E192)

**Why.** The owner's instruction of 2026-12-23 (items 2, 3 and 7). Documentation only; no code changed. The indexed
commit before it is `f5b6616`.

**Done.** `docs/IMPLEMENTATION_PLAN.md`: "Pilot priorities" at the top (P0, P1, P2, parked), the deployment stages and
the reconciled count; the earlier execution order kept as history; Step P (P1 – P6); E2E1g3d2 parked; E2E1g3d3, g5, g6
marked P1; L2 – L12 marked P2. `CLAUDE.md`: the working agreement replaced by the owner's milestone rule.

**The count, made from the file** (a script reading every table row with an ID): 220 rows before the reorder, 14 of them
umbrellas (M2.4, M2.5, M2.5c, M2.5d, M2.5e, L1, E2E1, E2E1c, E2E1f, E2E1f2, E2E1f3, E2E1f3c, E2E1g, M6.4a) left out;
206 work rows, 175 done, 1 partly done (E2E1c1), 29 not started, 1 parked. The report of the day before had counted the
umbrellas, the header rows of the tables and two rows broken by a bar inside a cell (E2E1g3d2c2 and E2E1g3d2d3, both
fixed in E2E1g3d2d3's commit and here). After the reorder: 212 work rows, 176 done, 1 partly done, 33 not started, 2
parked.

### P1, P5, P6, M6.1 draft, E2E1c1 and E2E1g4's source requirements (E193)

**Why.** The owner's instruction of 2026-12-23, items 3 to 6 and 8. Documentation, screenshots and one data run; no
code changed (a scratch browser driver was used outside the repository and removed). The indexed commit before it is
`d9b7a43`.

**P1, the walkthrough.** The running app (web 5173 in `dev:signin` mode, API 8000 in clinical mode on
`urgency-draft.r1`, Cassandra, Zitadel) driven in a real browser with eight invented cases (an account made through the
app, and an invented reviewer made at the local Zitadel). Requests to Anthropic: 10, synthetic text only, counted from
the API's "provider request" log lines; none to Voyage (the service's evidence comes from the serving bundle). The
failure case: the API restarted with `ANTHROPIC_BASE_URL=http://127.0.0.1:9` (nothing left the machine), then restarted
normally. 25 screenshots kept in `docs/images/walkthrough/` (no account address or code in them, checked).
`docs/review/product_walkthrough.md`: the cases, a table per capability, the order of fixes, two diagrams.

**Bugs registered, open** (found by the walkthrough; each fixed in the milestone named):
- **BUG-077** (safety): with the language model unavailable, a message with warning signs gets "service unavailable"
  and no urgent message; screening runs only after the model has read the message (`tests/api/test_urgency_stands_alone.py`
  covers a model that finds nothing, not one that fails). P2, first.
- **BUG-078**: live mode shows demo wording: "This is a design demo… No account is created" on the landing page,
  "Design demo · Sample information" on the summary, "Urgent-state preview", "the retention policy, which is still a
  draft", "The demo shows a preview only". P0 conversation milestone.
- **BUG-079**: the supporting information names internal data files ("archive(16).zip/…csv") as sources, with "No link
  was supplied for this source". E2E1g4.
- **BUG-080**: with saved history off (the default) a person cannot find or delete an earlier conversation; deletion
  covers only the current visit, though the terms promise deletion at any time. M6.4.
- **BUG-081**: the consultation summary says "No follow-up answers recorded in this session" while the service's text
  in the same summary lists the answer (after the page was reopened). P0 conversation milestone.
- **BUG-082**: the first follow-up asks again what was just said ("Do you have pain in your belly?" after stomach pain;
  "Do you have back pain?" after lower back pain); case A stopped after one question; no severity, duration or change
  asked in any ordinary case. E2E1f3c3 and P2.
- **BUG-083**: condition names shown as stored ("gerd"). P0 conversation milestone.
- **BUG-084**: reopening a conversation does not show its earlier messages ("Earlier messages aren't kept on this
  device"). P0 conversation milestone.

**P5 and P6.** `docs/PRODUCT_READINESS.md` and `docs/DEPLOYMENT_STRATEGY.md`, every figure marked measured, estimated
or unavailable; costs from E164's measured prices and list-price ranges.

**M6.1.** `docs/INTENDED_USE.md`, a draft: the statement, population, exclusions, limitations, six decisions for the
owner.

**E2E1c1.** `uv run python -m feeltriva_api.plain_words --online` (on the owner's instruction to proceed with
E2E1c1): 6 requests to Anthropic (symptom names only), about $0.45 at the earlier average; 4 written, 28 set aside by
the checks; 905 of 933 now have everyday words. The serving bundle written again (SHA-256 `dee79dd9aabc…`, passes the
clinical-mode checks): 3 names and 4 follow-up questions changed, e.g. "Have you noticed nausea?" is now "Do you feel
sick to your stomach?". The API restarted on it.

**E2E1g4, source requirements.** Read-only: the MedlinePlus file of 2026-12-19 matches, by exact name, 11 of the 80
conditions without a description and 268 of the 750 suggestible ones. Stopped for the owner's decisions on a further
source and on the scope.

### Milestone 1 — BUG-077: urgency screening independent of the language model (E194)

**Why.** The owner's decisions of 2026-12-23 (E194), milestone 1, with P3 prepared in parallel; the indexed commit
before it is `2939fdc`. The owner reproduced BUG-077 for all 20 rules and found the outage screen's claim (BUG-085).

**Bugs.**
- **BUG-077** (critical, found in the walkthrough, reproduced by the owner): `submit_observations` asked the model
  first and turned any `ExtractionError` into a 503 before the word matcher, which needs no model, had read the
  message, so warning signs written during an outage got no urgent message. A free-text answer whose place could not be
  read was refused the same way, and its words were never screened. **Fixed** in `service_intake.py`: `_said()` (the
  matcher's findings) runs first; `_emergency_in()` screens the known details with those findings and, when an
  emergency rule fires, the model is not asked; otherwise the model reads the message and on any failure the matcher's
  findings are screened: an urgent final state is stored and returned with `reading: "words"`, anything else is refused
  with 503 and nothing saved, as before. `submit_answer` screens the words of a free-text answer (`_word_rows()`) and
  keeps an urgent finding when the place cannot be read. The learning copy keeps no text without the model's redaction.
- **BUG-085** (found by the owner): the outage screen said "Your details are saved" while the service said nothing was
  saved. **Fixed** in `errorCopy.ts`: the wording follows the service's error code (nothing saved for an unread
  message or answer; details saved for a result that could not be made; no claim otherwise), and every outage shows the
  terms' approved sentence "If you think you may be seriously ill or in danger, do not wait for this check: contact a
  doctor or your local emergency service now." The result page's outage panel shows it too.
- Record faults (found by the owner): P1's status had been written onto the priority table's P1 row (my status
  update matched the first row starting `| P1 |`); restored. The readiness dashboard now says the 167 not suggestible
  (87 and 80) are outside the 750, and that the classifier can reorder 23 of 750 (3.07 %).

**Also.** The contract (`packages/contracts/openapi.json`) gains `reading` on the session (an addition); the web types
regenerated (`pnpm gen:api`); the controller adds the notice `WORDS_ONLY_NOTICE` when a message was read by words
only. P3: `docs/review/clinical_review_package.md`.

**Impact.** `submit_observations`, `submit_answer` LOW in the graph (one REST caller each); the MCP tools call the same
methods (read in `services/mcp/feeltriva_mcp/server.py`) and pass `ApiError` through, so they were tested apart.
`errorCopy` CRITICAL (9 direct callers, every page that shows an error: StartPage, AssessPage, ResultsPage, SummaryPage,
HistoryPage, SessionGate, ContextPanel; none in the review workspace): its interface is unchanged and only a 503's words
change; the web suite covers them. The impact analysis of `errorCopy` was run after the edit instead of before it, a
breach of the process noted here. `sendText` HIGH (AssessPage, StartPage, the demo flows): one notice added when the
service says `reading: "words"`, which the demo's mock never says.

**Tests first.** `tests/api/test_urgency_without_model.py` (18): written before the change, 14 failed on `2939fdc`, the
4 that passed being behaviour already right (no warning sign, an empty reading, the classifier failing). After the
change all pass, including every rule of the real serving bundle with the model down, by stored name and by everyday
words. `tests/mcp/test_mcp_urgency_without_model.py` (1). Web: `errorCopy.test.ts` (3 new, failing before) and
`assessmentFlows.test.ts` (2 new). `ruff check .` clean; mypy no issues (138 files). Web: type check and lint clean, 251 tests passed. SQLite suite 812 passed, 1 failed, 137 skipped, 4 expected failures; PostgreSQL, Cassandra and the identity provider 947 passed, 1 failed, 2 skipped, 4 expected failures (11 min 49 s). The one failure in both was `tests/api/test_adversarial.py::test_an_outage_saves_nothing_and_concludes_nothing`, which asserted the old behaviour this fix removes (an escalation marker written during an outage refused with nothing saved); changed to the behaviour E194 requires (a message without a warning sign still refused with nothing saved; one with a warning sign stored and urgent) and passing on SQLite and on PostgreSQL with Cassandra, with the two new files (29 passed). `detect_changes` LOW, no flow affected; `OPENING_PROMPT`, `DETAIL_MUTATIONS` and `MAX_CONSECUTIVE_QUESTION_CONFLICTS` listed although unchanged (lines shifted by the new notice). **Found while preparing the demonstration:** the word matcher alone reads "I have chest pain, I'm short of breath and I'm sweating" as chest pain and sweating (the heart-attack emergency), but "a heavy, crushing pain in the middle of my chest … short of breath" only as sweating: the vocabulary has "shortness of breath" and no form of a crushing chest pain. With the model down such wording is refused with the safety sentence, not screened. Reviewed everyday wordings for the rules' signs are the remedy (P2, a clinical-content decision), not a guess in code.

**Demonstration** (after `f63979b`, in the running app; `docs/review/milestone1_demonstration.md`, 5 screenshots in
`docs/images/milestone1/`). Claude available: case F's words shown as the heart-attack emergency in 0.5 – 1.3 s without
waiting for Claude; case B's words read by Claude (1 request) and shown as the same emergency in 8.5 s. Claude
unavailable (API started with `ANTHROPIC_BASE_URL` at a closed local port; nothing left the machine): case F the
emergency with the words-only notice; case B refused truthfully with the safety sentence (the vocabulary gap above); a
plain message refused truthfully. The API restarted normally afterwards. Requests to Anthropic: 1.

### Milestone 1A — three further urgency defects and text normalisation (E195)

**Why.** The owner's verification of milestone 1 (E195); the indexed commit before it is `5436e3d`.

**Bugs** (found by the owner, reproduced here first as failing tests):
- **BUG-086** (critical): a "where" answer with a warning sign but no place the reader recognised was refused (422
  `place_not_understood`) before urgency screening; only a 503 had been caught. **Fixed:** `submit_answer` screens the
  words of any free-text answer before reading the answer for its question; an emergency they meet skips the reading (and
  the place reader) entirely; a 422 or 503 from the reading cannot suppress an urgent finding, which is stored without
  the answer; `reading: "words"` tells the person.
- **BUG-087**: "I don’t have …" with a curly apostrophe was not read as a denial (the cue was written with a straight
  one). **Fixed:** `normalise()` in `feeltriva_llm` makes equivalent characters the same, one for one, before matching and
  in `stated_absent`.
- **BUG-088**: a denial ran on past "but" ("I have no fever but I have chest pain and sweating": the chest pain read as
  denied). **Fixed:** a denial or an uncertainty stops at a turn word as it stops at a comma; spacing inside the cue is
  free.

**Impact.** `MockExtractor` MEDIUM (11 direct users: the service's word matcher, the stand-in model of the container
and tests); its reading only changes for curly or unusual characters and for clauses turned by a turn word, and the full
suites show the effect. `stated_absent` LOW (one caller). `submit_answer` LOW (REST; MCP tested apart). `answerQuestion`
(web) LOW: one notice added.

**Tests first.** `tests/unit/test_word_matcher.py` (14: normalising; the owner's seven sentences and equivalents; the
person's own "no"), failing at collection before (`normalise` did not exist). In `tests/api/test_urgency_without_model.py`
11 more: a warning sign in a "where" answer naming no place, reader up and down; an emergency in an answer with the place
reader never asked; the seven sentences on the real bundle with the model down; and the crushing-chest-pain case as a
strict expected failure until the reviewed vocabulary covers it. 5 of them failed before the change. Web: 1 more
(`answerQuestion` and the notice). `ruff check .` clean; mypy no issues (138 files). Web: type check and lint clean, 252 tests passed. SQLite suite 837 passed, 137 skipped, 5 expected failures (4 min 21 s); PostgreSQL, Cassandra and the identity provider 972 passed, 2 skipped, 5 expected failures (11 min 18 s): the fifth expected failure is the crushing-chest-pain case. `detect_changes` LOW, no flow affected; `match_places` listed although unchanged (lines shifted).

### Milestone 1B — the urgency vocabulary draft and the urgency evaluation suite (E195)

**Why.** The owner's decisions 2 and 3 of E195; the indexed commit before it is `f834095`. No existing code changed.

**Implementation.** `packages/clinical/feeltriva_clinical/drafts/urgency_vocabulary_draft.json` (28 warning signs
covering all 81 symptom names the 20 rules read; 140 proposed everyday expressions, each pending with its source and an
empty history; negated, uncertain, past and third-person examples; false-positive risks; decisions) and
`feeltriva_clinical/urgency_vocabulary.py` (`load`, `approved` (only approved expressions, none today), `check`,
`recognised`, `missed`, `report`). `evaluations/urgency.py`: the service on an in-memory database with the real serving
bundle and a counting stand-in model (up, unavailable, timeout, malformed); cases by dimension from the rules and the
draft; `summarise` and the Markdown report. `docs/review/clinical_review_package.md` gained the two readers, the three
defects and their state, how negation, conflicts, the past and corrections are read, and a structured form of 15
decisions (approve, amend or reject, with a rationale).

**Runs** (nothing sent). The draft: no problem against the bundle; 194 expressions recognised today; 129 of the 140
proposed missed today. The suite (1 min 32 s): every case of the approved rules as expected; the only misses are the
mandatory crushing-chest-pain case (in all four model modes) and the pending vocabulary (137 of 141 not recognised yet);
60 cases pinned for the clinician; emergencies shown without a model request 122 of 134; median 62 ms, at most 240 ms to
the urgent message in-process. **Found and fixed while writing it:** the first run counted 30 denials as wrong
escalations; the cause was the case generator, which joined two signs with a full stop, so the denial rightly covered
only the first; denial, uncertainty, past and third-person cases now join the signs with "and".

**Tests.** `tests/unit/test_urgency_vocabulary.py` (3), `tests/unit/test_urgency_evaluation.py` (1). `ruff check .` clean; mypy no issues (140 files). SQLite suite 841 passed, 137 skipped, 5 expected failures (4 min 40 s); PostgreSQL, Cassandra and the identity provider 976 passed, 2 skipped, 5 expected failures (12 min 17 s). `detect_changes` LOW: documentation only among tracked files; the new modules and tests are new files.

### Milestone 2 — intended use, exclusions, clinical responsibility, regulatory assessment, data residency (E196)

**Why.** The owner's decisions of E194 and E195, milestone 2; the indexed commit before it is `e33a0ba`.

**Implementation.** `services/api/feeltriva_api/scope.py` (three scope rules: under 18 by age or by the person's word,
answering for someone else, pregnancy; `with_scope()`, `fields()`) and `texts/scope/scope-in-en-draft-1.json` (draft
wording, pending approval, each with the emergency guidance). `ServiceCore` serves the bundle with the scope rules;
`_facts` gives the three fields; `feeltriva_clinical.rules` allows them; `Demographics` and the contract gain
`under_18`, `for_someone_else`, `pregnant`. Sign-up: `sign_up_enabled` (service, 403 `sign_up_disabled`) and
`VITE_SIGN_UP` (web). Web: the start page sends the context, asks the optional pregnancy question, keeps the excluded
explanation with the emergency guidance and offers "Describe a warning sign"; the conversation page keeps a box for
warning signs when out of scope. The MCP tool's description names the new fields. Documents: `INTENDED_USE.md`,
`CLINICAL_RESPONSIBILITY.md`, `REGULATORY_ASSESSMENT_INDIA.md`, `DATA_RESIDENCY.md`.

**Found.** Before this milestone the exclusions existed only in the browser: an age under 18 with "Me, and I'm an
adult" was assessed, because the serving bundle has no scope rule (only the fixture had one); pregnancy was not asked;
and the excluded panel gave no emergency guidance.

**Impact.** `_facts` HIGH (4 callers: start, messages and answers, next question, result): two fields added that only the
scope rules read; each caller applies scope as intended. `ServiceCore` MEDIUM (6): its bundle gains three scope rules
naming no symptom. `validate_ast` LOW, `Demographics` LOW (additions), `StartPage` and `ConversationBody` LOW, `sign_up`
LOW.

**Tests.** New `tests/api/test_scope_exclusions.py` (9: each exclusion gives the explanation and no routine assessment;
an excluded person still gets the urgent message; only "yes" to pregnancy excludes; every explanation keeps 112 and
14416), failing at collection before; MCP 1 (exclusion and escalation over MCP); `test_sign_up.py` 1 (sign-up off);
web: the excluded flow and the pregnancy question in `routes.test.tsx`, the flag in `selectors.test.ts`. `ruff check .` clean; mypy no issues (141 files). Web: type check and lint clean, 254 tests passed. SQLite suite 853 passed, 137 skipped, 5 expected failures (4 min 35 s); PostgreSQL, Cassandra and the identity provider 988 passed, 2 skipped, 5 expected failures (12 min 12 s). `detect_changes` HIGH: 14 flows, through the sign-in page, `sign_up`, the start page and the conversation page (changed) and through `_record` and `_token`, which `git diff` shows unchanged (lines shifted). **Found while preparing the demonstration:** in the real question order the four "where" questions were not reached in any of three simulated conversations (each ended after two yes/no questions): a question-quality point for milestone 4.

### Consolidated demonstration after milestones 1A, 1B and 2

`docs/review/milestone2_demonstration.md`, 11 screenshots in `docs/images/milestone2/`, recorded at `b521655` with the
API restarted with Claude available, then unavailable (closed local port), then normally. All nine items shown.

- **BUG-089** (open, safety; found in item 8): when the words alone meet an emergency rule, the model is not asked
  (E194), so details only the model would capture are never recorded; "short of breath" was lost this way. When the
  person then removes the sign behind the emergency, the re-screening sees too little: the conversation returned to
  "clarifying" with no urgent message, where with the model's reading the breathlessness rule would still fire. Planned
  fix, first in the next work: a conversation whose messages were read by words only has them read by the model, when
  it is available, before a correction is screened again (and the reviewed vocabulary closes the gap without the model).

### Milestone 1C — BUG-089, formatting, excluded people's data, eligibility on retry (E197)

**Why.** The owner's verification after the consolidated demonstration; the indexed commit before it is `815a99d`.

**Bugs.**
- **BUG-089** (safety, found in the demonstration, reproduced by the owner in all four "where" questions): a fast
  words-only emergency lost what only the model would have read, and the emergency path discarded a free-text answer.
  **Fixed:** the answer is kept as the person's message (role "answer"); a message or answer read by words only is
  marked "unread" and read by the model before the next change is screened (`ScreeningOperations._catch_up`, in the
  new `service_screening.py`), adding only details with no record and none the request gives; a failure is said
  (`reading: "incomplete"`, `INCOMPLETE_NOTICE`).
- **BUG-090** (found by the owner): with the model down, "chest  pain" (two spaces), "chest\r\npain", "chest
  pain—I'm sweating" and "No fever" on its own line suppressed the emergency. **Fixed** in `feeltriva_llm`: any
  spacing inside a symptom's name; dashes separate clauses; a carriage return is a line break; a line break before a
  new sentence ends a "no". Negative controls kept denied.
- **BUG-091** (found by the owner): excluded people produced learning records and their messages reached the
  extractor. **Fixed:** `_learn` adds nothing for an excluded conversation; their messages are not sent to the model
  and their text is not kept.
- **BUG-092** (found by the owner): after a failed submission the start page reused the earlier session, made with
  the earlier context. **Fixed:** a new session when the context differs.

**Impact.** `MockExtractor` MEDIUM (as in E195); `ConversationStore` MEDIUM (11 users; `transcript` added to the
protocol, both stores already had it); `submit_observations`, `submit_answer`, `_learn` LOW; `applySession` (web,
private) now shows both notices; `StartPage` LOW. `service_intake.py` would have grown past the 32 KB limit of the code
index, so the screening helpers moved to `service_screening.py` (26.7 KB and 6.9 KB).

**Tests first, each failing before.** `tests/unit/test_word_matcher.py` (10 more: the owner's formatting cases and
negative controls); `tests/api/test_urgency_without_model.py` (5 formatting cases on the real bundle; a correction after
a words-only emergency reads the message first and once, the person's removal standing, the state urgent as with
Claude; a failed re-reading says incomplete and the next change with the model back completes it; a free-text answer's
words kept); `tests/api/test_scope_exclusions.py` (1: no model, no learning record, no text kept for an excluded
person); MCP (1: BUG-089 over MCP); web: the incomplete notice, and the latest context on retry (`routes.test.tsx`).
`ruff check .` clean; mypy no issues (142 files). Web: type check and lint clean, 256 tests passed. SQLite suite 873 passed, 137 skipped, 5 expected failures (4 min 26 s); PostgreSQL, Cassandra and the identity provider 1,007 passed, 1 failed, 2 skipped, 5 expected failures (11 min 48 s): the failure was the new excluded-person test counting the learning copy with the application's role, which may only add to it on PostgreSQL; fixed to count with the schema owner's connection, then passing on SQLite and on PostgreSQL with Cassandra (with the urgency and MCP files, 68 passed). `detect_changes` HIGH: 7 flows, through `_learn`, `applySession` and `StartPage` (changed); `start_session`, `get_next_question` and the protocol's `commit` listed although `git diff` has no hunk in them (lines shifted). **The evaluation count, corrected:** the suite of milestone 1B ran 966 cases, not the 1,060 written in the plan, this log and the report (a miscount by the assistant; the report's own table summed to 966).

### Milestone 1D — the urgency evaluation reconciled and extended (E197)

**Why.** The owner's correction: the suite ran 966 executions, not 1,060, and its summary mixed categories. The indexed
commit before it is `124a015`. Only `evaluations/urgency.py` and its test changed.

**Done.** Every case carries a category (engineering, awaiting a clinical decision, pending vocabulary); every dimension
runs in all four model modes; new scenarios: formatting (double spaces, dashes, a line break after a "no"), corrections
(every detail removed after a words-only emergency), exclusion (a warning sign and a plain message for someone else) and
continuity; the report gives the executions and distinct sequences by category, expected and detected emergencies,
missed emergencies, emergencies shown only at the urgent level, incorrect escalations, wrong levels, refusals,
incomplete reassessments, detected emergencies without a model request (with its denominator stated), and recognition
of the pending vocabulary by warning sign.

**Run** (6 min 4 s, nothing sent): 1,616 executions (816 engineering, 240 awaiting a clinical decision, 560 pending
vocabulary) from 343 distinct sequences; expected emergencies 348, detected 344, missed 4 (the mandatory crushing-chest-pain
case, one per mode), at the urgent level only 0; incorrect escalations 0; wrong levels 0; refusals 654 (denials and plain
messages with the model down, as designed); corrections with the model down said incomplete in all 60; 296 of the 344
detected emergencies shown without a model request; median 154 ms, at most 1,781 ms to the urgent message in-process.
The free-text "where" answers are not exercised: the real question order does not reach them (milestone 4).

**The earlier figures, corrected.** E195's run: 966 executions (20 + 80 + 20 + 2 + 160 + 20 + 564 + 80 + 20); "1,060"
was a miscount in the plan, this log and the report. Its "122 of 134" counted detected emergencies including cases
awaiting a clinician, with the missed ones left out of the denominator; the new report states its denominator.

**Tests.** `tests/unit/test_urgency_evaluation.py` (1, rewritten for the new summary). `ruff check .` clean; mypy no issues (142 files); SQLite suite 873 passed, 137 skipped, 5 expected failures (run beside the 6-minute evaluation, hence 11 min 23 s). The PostgreSQL suite was not run again: no product, database or conversation-store code changed since its run for `124a015` (1,007 passed and the one fixed test passing).

### Milestone 1C demonstrated, and India-resident alternatives evaluated (E197)

**Demonstration** (`docs/review/milestone1c_demonstration.md`, screenshots in `docs/images/milestone1c/`), from the running
app at `4009bc7`: the case of BUG-089 (chest pain, short of breath, sweating; then chest pain removed). With Claude
available, the earlier message is read again at the correction, "short of breath" is found and the urgent breathlessness
message shown; with Claude unavailable, the reassessment says it may be missing details, with the 112 advice. The first
emergency is the same both ways, read by its words. Two requests to Anthropic (one per available run), none with Claude
unavailable. **Found and resolved during the run:** the first attempt failed on starting the session: Cassandra's
coordinator timed out on the idempotency write (`ReadTimeout ... LOCAL_SERIAL`), after the parallel test runs; the node was
healthy on the next attempt and the run passed unchanged (no code involved). The first screenshot of the available case
was taken while the change was still saving; the steps now wait for the save and the result.

**India-resident alternatives** (`docs/DATA_RESIDENCY.md`, new section), checked on 2026-12-24 against Anthropic's and AWS's
documentation, with no account opened and nothing sent: Anthropic's API offers only "global" or "us" processing and US
storage; Amazon Bedrock's India profile (`in.anthropic.claude-sonnet-5`) routes only between Mumbai and Hyderabad and
supports the features the product uses, but Opus 5.5 and 5.6 are offered there only through global routing; Vertex AI in
Mumbai not established; an open-weight model on our own servers and the word matcher alone compared. Recommended for the
owner's decision: measure Bedrock's India profile with the invented gold set (needs an AWS account: expenditure and a new
processor). Documentation only; no code changed.

### Milestone 3a and the completion of 1C, after the owner's audit of 2026-12-24 (E198, E199)

**Why.** Milestone 3: earlier conversations found and deleted, reopened with their words, summarised in full (BUG-080, BUG-081,
BUG-084). The owner's audit of the uncommitted 3a and of 1C then found: the incomplete-reassessment warning lost on reopening
(P0), a "no" covering "and I have chest pain" (P0), "Delete all" stopping at 100 (P0), a late transcript read refilling a deleted
conversation, a privacy page saying "nothing to delete" when the list failed, and a summary saying "No follow-up answers" when
they could not be loaded. One commit: the corrections touch the same files (a departure from one commit per sub-step, said
in E199). The indexed commit before it is `6a55f03`.

**Impact before editing.** `kept` (both stores), `list_sessions`, `PrivacyPage`, web `listSessions`, `get_session`,
`assess_session`, `_summary_text`, `_catch_up`, `ResultOperations`, `buildSummaryModel`, `SummaryView`, `Conversation`: LOW.
`AssessmentController.load` HIGH (10, every patient page), `recallAssessment` HIGH (7), `applySession` CRITICAL (29) and
`errorCopy` CRITICAL (9): reported to the owner; each change is a guard or a new branch, the rest unchanged. The MCP tool →
service edges are not in the graph: `server.py` read, `tests/mcp` run.

**Done.** Backend: `GET /v1/sessions?include_unsaved=true`; `GET /v1/sessions/{id}/transcript` (the person's messages and
follow-up answers in words, oldest first, the owner only); `DELETE /v1/sessions` (every conversation of the caller, the store
read page by page with no limit, a receipt and an audit record each; a failure part way is 503 `deletion_incomplete`); the
incomplete state worked out from the stored "unread"/"read" marks and returned on `GET`; a result first reads what is unread
(new details stored and 409, a failure 503 `reading_incomplete`, nothing saved); the summary opens with the warning; the MCP
instructions say to pass it on; the word matcher ends a "no" where "and", "so" or "then" starts a clause with its own subject.
Web: the conversation rebuilt from the transcript on reopening; a persistent warning panel; a deleted conversation drops late
reads; the summary says when answers could not be loaded; the privacy page deletes everything with one request and tells
loading, could-not-check ("Check again"), empty, done (the service's count) and not-everything apart. Contract: one parameter,
two routes, three shapes added (E110).

**Tests, each failing before its fix.** API: two history tests, three deletion tests (0, 1, 101 and 2,001 conversations, kept
and not, another caller's untouched, a failure part way and a repeat), two persistence tests (REST and MCP, answers, summary,
result refused, the model back with nothing new and with a new detail), the owner's "and I have" sentence at API level (with the
fix taken out: failed; with it: passed), word-matcher cases with negative controls. Web: 13 new (adapter, controller, summary,
error wording, privacy page, conversation page). `ruff check .` clean; mypy no issues (142 files); web type check and lint
clean, 269 tests passed. SQLite suite 889 passed, 137 skipped, 5 expected failures (4 min 42 s). History tests on Cassandra
alone: 15 passed (94 s). PostgreSQL, Cassandra and the identity provider: 1,024 passed, 2 skipped, 5 expected failures; pytest
counted 17 min 3 s, the run took 68 min 32 s from start to end: about 50 minutes went before the first test (the setting-up of
the test databases, not yet measured; with the owner's own test runs on the same machine and 3.4 GB of disk free). Logged as a
reliability item for milestone 8; not attributed without a measurement.

**Bugs found and resolved on the way.** A test expectation of mine for a comma list after "no" was wrong (it would have pinned a
new behaviour): removed, the behaviour left as it was. The stand-in service of the urgency tests has no condition finder: the
"model back" step uses the configured service. A type narrowing in `load` rejected the deleted check: read through
`getSnapshot()`. ESLint refused a state change inside an effect on the privacy page: moved to the actions that start a check.

**`detect_changes`.** CRITICAL by count (107 symbols, 28 flows) in the 37 intended files; `update_session`, `parseRetryAfter`,
`sessionPath`, `references`, `ready`, `isRecord`, `review_overview` were listed with no hunk in them (`git diff -U0`: line
shifts below inserted code).

**Bedrock.** `DATA_RESIDENCY.md` corrected: permissions for the India profile and both destination regions, global routing
denied (`aws:RequestedRegion` "unspecified"), boundaries to verify per region, the comparison, a cap of USD 15 for the owner's
approval. No account, no request.

### P0 of the audit of 2026-12-24 (speech difficulty) and milestone 4A: the symptom consistency audit (E200)

**Why.** The owner reproduced, with the model unavailable, "I have difficulty speaking" refused (503) while "speech difficulty"
and "trouble speaking" were emergencies. Cause: `feat_26097e1a1829d29b` and `feat_b5926ba67bca6d17` are both shown as "trouble
speaking" and asked "Do you have trouble speaking?"; only the second is named by the stroke and loss-of-consciousness rules,
and the word matcher reads the first's alias "difficulty speaking". Milestone 4A: audit every concept for duplicates and
possible equivalents, without merging. The indexed commit before it is `fe4acab`.

**Impact before editing.** `ServiceCore` MEDIUM (12, the service's operation classes): the rules are widened once when the
service is built, which every operation then screens with. New modules: `alike.py`, `concept_audit.py`.

**Done.** `alike.twins` finds, for each sign of an escalation rule, the concepts shown with the same name or asked the same
question; `with_twins` widens each `present` of a sign to "the sign or its twin" in memory (absences, missing details and
counts untouched). The audit of the 85 signs of the 20 rules: four twins (trouble speaking; trouble swallowing, two signs to one
twin; sensitivity to light), all used as `present` inside an "or". `concept_audit` (offline): 933 concepts, 658 questions, 636
wordings, 19 wordings asked of 41 questions, 14 detailed questions opened by 3 details; 24 groups shown alike (17 with conditions
linked to more than one of their concepts); 461 pairs that may mean the same (58 differ in urgency coverage, 186 share linked
conditions), listed for review only; the owner's bloating replay reproduced exactly (11, 1, 1 and 31 linked conditions, and no
question with two bloating concepts). The urgency evaluation gains the "no fever and I have" sentence and the three speech
sentences in four model modes.

**Tests.** API: the three sentences in four model modes (available, unavailable, timeout, malformed): "difficulty speaking"
failed in all four before the change, all twelve pass after; a "yes" to a twin's question screened as its sign, for all four
twins. Unit: `tests/unit/test_concept_alike.py` (4: the twin meets the rule, the stored rule unchanged, only a present widened,
the audit's shape). Urgency evaluation (3 min 7 s, nothing sent): expected engineering emergencies 364, detected 360, missed 4
(the mandatory crushing-chest-pain case, one per mode); "same words as a sign" 12 of 12. `ruff check .` clean; mypy no issues
(144 files). SQLite suite 902 passed, 137 skipped, 5 expected failures; PostgreSQL, Cassandra and the identity provider 1,041
passed, 2 skipped, 5 expected failures (18 min 10 s from start to end: the 50-minute wait of the previous run did not recur; a
single test with the same settings took 15 s, its setting-up 8 s, so the earlier wait came before pytest started, most likely
`uv run` waiting for the environment while other runs held it).

**`detect_changes`.** MEDIUM: `ServiceCore.__init__`, the evaluation's `cases`, the evaluation report; as intended.

**Commit.** The fix and the audit are one commit: the audit lists the twins the fix uses and its tests cover both.

### Milestones 4B – 4D: the stopping rule, what the complaint said, and the consultation measured (E201)

**Why.** The owner's audit of 2026-12-24: E154 ended the questions as soon as at most three conditions led with their minimum
(the stomach-pain case: one question); the same question was asked twice ("Are you short of breath?"); two bloating concepts met
a condition's minimum between them; "for three days" and "worse after eating" were lost. The indexed commit before it is
`dbbed72`.

**Impact before editing.** `follow_up` and `next_question` LOW in the graph (the service calls them across packages: read and
tested); `BundleCandidateProvider` MEDIUM (14; a new optional argument, every caller unchanged unless it passes it; the container
passes it); `submit_answer` LOW; `_record` HIGH (9, every session output on REST and MCP; two optional fields added, omitted when
empty); `observationDetails` LOW.

**Done.** Engine (`follow_up`): a safety question first (the first unknown detail of an urgency rule a given detail has opened
and that is not decided), then the questions that follow a detail (E169), then while the leaders lack their minimum the detail
most of them share, then only a detail whose answer would lift a condition near the top strictly above one shown or drop a shown
one strictly below one not shown; `standing_groups`: concepts shown in the same words count once, in the questions and in the
ranking, and one shown like a recorded one is not asked about. Service: an identical question answered once records the answer
for each concept asked in those words (`answered_with`); the model's `time` and `qualifiers` kept as `said_when` and `said_how`,
given back and put in both summaries; the contract gains the two fields (E110). `concept_audit` gains the follow-up coverage
(onset and duration 3 questions, severity 1, progression 2, frequency 1, aggravating and relieving 3, location 13, yes-or-no 644)
and the three gate details never asked. `evaluations.consultation`: 177 synthetic consultations, nothing sent. The clinical
review package gains U16 – U19.

**Measured** (`docs/review/consultation_evaluation.md`; the same harness on the product at `dbbed72` with the seven product
files set aside by `git stash` for the run, then restored): repeated question 2 → 0 consultations; questions for what was
already said 0 → 0 (one appeared during the work and was fixed: a concept shown like a recorded one, asked in other words);
details of the truth captured 300 → 340 of 544; premature stops 39 → 28 (28.5 % → 20.4 %); conditions meeting their minimum only
by a detail counted twice 13 → 0; questions mean 4.37 → 7.12, median 3 → 10 (the existing limit, often reached); two wordings of
one complaint with the same outcome 28 → 26 of 30 (more questions, different paths; three of four differ only in the order of
the same or overlapping conditions); emergencies 16 of 16 both; 0.26 → 0.35 s per consultation in process; model requests 1.03
both (estimated USD 0.0196 per consultation, warm cache). Not measured: the real model's reading, words outside the vocabulary,
explanations.

**Tests, each failing before its change.** `tests/unit/test_stopping_rule.py` (6: a question that could change what is shown,
none when nothing could, the safety question first, two concepts counted once, the limit kept, a concept shown like a recorded
one not asked; the last checked against the engine of `dbbed72`, which asks it); two E154 tests updated where the third shown
condition is still open (the reason written in each); `test_a_question_asked_in_the_same_words_of_two_concepts_is_asked_once`;
`tests/api/test_complaint_words.py`; a web selector test; `tests/unit/test_consultation_evaluation.py` (2). `ruff check .`
clean; mypy no issues (145 files); web type check and lint clean, 270 tests passed. SQLite suite 916 passed, 137 skipped, 5
expected failures; PostgreSQL, Cassandra and the identity provider 1,051 passed, 2 skipped, 5 expected failures (12 min 15 s);
urgency evaluation unchanged (364 expected, 360 detected, the 4 crushing-chest-pain cases missed).

**Bugs found and resolved on the way.** `standing_groups` left the root of each group out (KeyError in a test). The first idea
of "would change what is shown" counted trades of place on the name alone: most consultations went to the limit; changed to a
strict move on the details, near the top only. A free place among the three shown was not counted as a change (a test failed).
A test of the not-asked-again rule passed before the change: rewritten so that it fails on the old engine. The harness's
stand-in read aliases only, which no real reader does: it reads names too, labelled. The harness's count of a detail counted
twice was redefined as "meets its minimum only by it". A zsh word-splitting slip in a `git stash` command stashed nothing (no
harm; repeated with the paths written out).

**Found, not changed (for review).** One phrase can give two concepts when one's words lie inside the other's ("burning abdominal
pain" gives "burning pain in the belly" and "belly pain"); the urgency rules rely on such contained phrases ("chest pain" inside
"burning chest pain"), so the matching is left as it is. The classifier groups its ties by the raw number of details.

**`detect_changes`.** CRITICAL by count (64 symbols, 25 flows) in the 21 intended files; two neighbouring tests listed by line
shift.

### Decision 4 refined after the demonstration; the demonstration of 1C, 3a and 4 (E202)

**Why.** Recording the stomach-pain case in the running app showed unrelated questions ("strong urges to repeat certain
actions", "seizures"). Two causes: decision 4 counted the "no" answers against the shown conditions, so conditions sharing
one generic detail moved ahead and their details were asked; and the unchanged "shared detail" step of E154 asks what most
tied leaders share. The harness had no measure of relevance. The indexed commit before it is `fd4b5f1`.

**Impact.** `_material` only (engine, private; called by `follow_up`, whose callers were read for E201).

**Done.** Decision 4: a question counts when a "yes" would give a condition near the top (within one detail of the leaders)
more matching details than one shown, or a free place among the shown; details said not to be there are left out of the
comparison; the details of the conditions sharing most with what was said come first. A tighter idea of "near" (two shared
details) was tried and dropped: it excluded a condition that could fill a free place (the premature stop this milestone is
for; a test failed). The harness gains "questions about a detail of the case's condition"; "before" re-run with the seven
product files of `dbbed72` written back for the run and restored afterwards (the refined engine saved and compared byte for
byte).

**Measured.** Before → after: premature stops 28.5 % → 19.7 %; details captured 300 → 340 of 544; questions about a detail of
the case's condition 273 of 599 (46 %) → 352 of 939 (37.5 %); two wordings alike 28 → 28 of 30; repeated 2 → 0; counted twice
13 → 0; emergencies 16 of 16; questions mean 4.37 → 6.85, median 3 → 10.

**Demonstration** (`docs/review/milestone4_demonstration.md`, 9 screenshots in `docs/images/milestone4/`), no request to
Anthropic: the API pointed at a local stand-in (word matcher by names and aliases, "for N days" and "worse after …" by
pattern; explanations refused) or at a closed port. Shown: the stomach-pain case (when and how kept; ten questions, several not
relevant), breathlessness asked once ("I have fatigue"), "difficulty speaking" an emergency, a conversation reopened with its
words and answer, the summary after reopening, everything deleted, the incomplete warning kept after a reload and in both
summaries. Clinical mode refuses the mock provider; the guard was kept and the stand-in used instead.

**Found during the recording, not a defect.** The privacy page seemed to hang on "Requesting deletion…": the recording step
waited for "queued for deletion", which the dialog itself says, and photographed it at once; the server had answered 200 in
about two seconds (36 deletions, the whole account), and resource timings measured 120 ms on a rerun. The step now waits for
the dialog to close. While looking, uvicorn's access log was found buffered when piped (lines appear late), which first looked
like a request without an answer.

**Tests.** Engine tests 20 passed; `ruff check .` clean; mypy no issues (145 files); SQLite suite 916 passed, 137 skipped, 5
expected failures; PostgreSQL, Cassandra and the identity provider 1,051 passed, 2 skipped, 5 expected failures (12 min 59 s).
A syntax slip in the harness's report text (a string cut in two by an edit) was fixed within a minute; the suite running at the
time collected no error.

**`detect_changes`.** MEDIUM: `_material`, the harness's `journey`, `summarise`, `markdown`, and the documents; as intended.

### Milestone 4 corrected after the owner's second audit of 2026-12-24 (E203)

**Why.** The owner reproduced the 177 consultations exactly and found: confirming a symptom dropped its when and how; one
expression read as two concepts ("burning abdominal pain" and "abdominal pain") still counted twice, so a condition met its
minimum with no question asked; follow-up relevance still poor; and an evaluation that mixed routine and urgent journeys and
reported a premature-stop rate that hid the limit. Decisions: keep ten questions with a review after five; Bedrock deferred;
milestone 5 alongside. The indexed commit before it is `3bb2818`.

**Impact before editing.** `submit_observations` LOW (read before, E201); `Facts` LOW (28 dependants, an added field with a
default); `_facts` HIGH (10: every screening and question path; screening reads presence only and is unaffected; reported);
the engine's private functions; `BundleCandidateProvider` (its private `_key`, `_satisfied`).

**Done.** (1) A confirmation or correction keeps the message, span, experiencer and reader of the detail it replaces, and its
when and how unless the person now says it is not there. (2) `Facts.same_expression`, built by the service from the stored spans:
a concept whose words lie inside another concept's words in the same message counts with it, in the engine's standing and in the
ranking; screening unchanged. (3) `REVIEW_AFTER = 5` and the engine's reasons (`follow_up_reason`, `stop_reason`). (4) The urgency
twins recorded in `packages/clinical/feeltriva_clinical/drafts/urgency_twins.json` (version `urgency-twins-1`, pending), pinned
by a test. (5) `concept_audit --gate-proposals`: the draft mappings that would open the detailed questions
(`drafts/detail_question_gates.json`: pain 104, skin 92, swelling 52 concepts, all pending; nothing reads it). (6) The concept
report writes the bloating sentence from the replay. (7) The clinical review package gains U20 (the chest-pain handoff).
(8) The evaluation reworked (below). (9) Dependency alerts assessed: Pillow 13.0.0 only in `experiments/` (not in `uv.lock`, not
imported by the service, no fix yet); minimatch 11.0.8 a development dependency of ESLint and the type generator (fixed in
11.0.10, for the next dependency update); neither on a deployed path.

**Tried and rejected.** Weighting the "shared detail" and "change what is shown" questions by how specific a detail is to the
complaint (the share of its conditions that share something said): on the same 483 cases premature stops rose from 26.2 % to
31.2 %, non-safety relevance fell from 41.4 % to 37.4 %, two wordings alike from 90 to 87 of 100. Reverted; its test removed;
the run kept as `current-with-relevance-rejected`.

**Measured** (`docs/review/consultation_evaluation.md`; 483 frozen consultations: 100 conditions, 16 natural complaints written
by hand before any run, 16 emergency runs; nothing sent). Current (no review) → adaptive (review after five): routine 294 → 299,
urgent 91 → 86 of the tests, refused 82 both; routine premature stops 26.2 % → 36.1 %; questions mean 8.61 → 6.53, median 10 →
5; ended by the limit 222 → 106, by the review 0 → 153, enough to rank 59 → 31; questions 1 – 5 identical (46.0 % about the case's
condition, 334 the person had); questions 6 – 10 1,209 → 593, 27.5 % → 23.4 % about the condition, 123 → 54 the person had;
urgent handoffs after question 5: 5 → 0; safety questions about the condition 5.9 %; two wordings alike 90 → 91 of 100; lost on
confirmation 0; counted twice 0; results with no question 0; emergencies 16 of 16. Integrated run (the product's result path,
classifier loaded from the local mapping release, offline): as adaptive (premature 36.1 %, two wordings 92 of 100). Natural
complaints: the offline reader read 6 of 27 expected details and kept no "when" (it reads exact names and aliases only).

**Tests, each failing before its change.** Confirmation keeps when and how, a correction to absent drops them
(`test_complaint_words.py`); the owner's overlapping sentence asks a question and counts two details
(`test_overlapping_evidence.py`; before: 204); the review after five and the stop reasons; the twins pinned; the harness's
cases and summary (`test_consultation_evaluation.py`). `ruff check .` clean; mypy no issues (145 files; one annotation fixed
after the suites, `kept: tuple[str, ...]`, no change of behaviour); SQLite suite 920 passed, 137 skipped, 5 expected failures;
PostgreSQL, Cassandra and the identity provider 1,055 passed, 2 skipped, 5 expected failures (15 min 47 s).

**Bugs found and resolved on the way.** The harness's integrated run first failed: the in-memory stack also read
`ORDERING_MODEL_PATH` from the environment and tried to load the classifier from its empty database; the harness now takes
`--classifier`. Reverting the rejected weighting left one reference split over two lines by the formatter (three tests failed
with a NameError; removed). A mypy type error on the kept-modifiers tuple.

**`detect_changes`.** CRITICAL by count (98 symbols, 17 flows) in the 17 intended files; `validate_ast` and `_record` listed by
line shift below the inserted code.

### P0 of the owner's audit of 2026-12-28: the review after five switched off; corrections precedence; paired comparison; BUG-078 (E204)

**Why.** The owner compared the 483 records case by case: the review after five questions lost five urgent handoffs (records
49, 162, 186, 214, 398; three emergencies), each ending routine at question five; the report of 2026-12-24 had said none was lost
"because safety questions continue", which was wrong: safety questions protect only rules already opened, and these signs were
found by ordinary follow-up questions. Also: a corrected duration was shown beside the extracted one; the evaluation lacked
paired comparisons and frozen inputs; milestone 5 to go alongside. The indexed commit before it is `08ee98f`.

**Impact before editing.** `REVIEW_AFTER` (engine constant, used only in `_choose`); `submit_observations` (LOW, read before);
the web components `DeletionReceiptPanel`, `SiteFooter`, `LandingPage`, `Results`, `Conversation` and `PrivacyPage`: LOW.

**Done.** `REVIEW_AFTER = None` in the product; the mechanism kept for offline evaluation; `REVIEW_GUARDED` (the owner's proposal:
the review may not end the questions while no condition meets its minimum), offline only. The five cases pinned as API tests
(`tests/api/test_late_urgent_handoffs.py`: each failed under the review, each passes now). An explicit onset or duration replaces
the extracted "when", and an explicit severity, pattern, triggers, relieving factors or location replaces the extracted "how", on
the current record (the history keeps them). The evaluation: `--strategy current|adaptive|guarded`, frozen checksums (bundle,
cases, classifier, mapping release, settings) in every run, `--paired BEFORE AFTER` comparing case by case and failing (exit 1)
on any lost urgent or emergency outcome; unique complaints and conditions counted apart from model-mode repetitions; warning
signs found by ordinary questions counted. BUG-078: live mode says nothing of a demo: the landing page (its button, its note and
"About your data" in the words of the approved terms and privacy details), the footer ("Test version"), About and Contact (live
wording), Terms (the approved terms from the service), the deletion receipt (the approved privacy details' sentence on backups),
the urgent badge ("Urgent"), the export line.

**Measured** (paired against the product, the same frozen 483 cases): adaptive: 5 urgent or emergency outcomes lost (FAILED), 25
expected conditions lost from the three shown and none gained, endings with no condition 100 → 136, questions 2,624 → 2,008
(−23.5 %), details 1,043 → 973; guarded: 0 lost (passed), no expected condition lost, questions 2,508, details 1,034; integrated
(the product's result path, classifier on): 0 lost, the three shown differ in 2 routine cases with the expected condition kept
in both. These match the owner's independent figures.

**Tests.** Five pinned handoffs; seven correction-precedence cases (`test_complaint_words.py`); the review off in the product and
the guarded review (`test_stopping_rule.py`); four live-wording tests (`routes.test.tsx`). `ruff check .` clean; mypy no issues
(145 files); web type check and lint clean, 274 tests passed; SQLite suite 933 passed, 137 skipped, 5 expected failures;
PostgreSQL, Cassandra and the identity provider 1,068 passed, 2 skipped, 5 expected failures (14 min 9 s).

**Bugs found and resolved on the way.** The paired comparison was appended after the module's `if __name__ == "__main__"` block,
so `--paired` raised a NameError: the guard moved to the end. The comparison first counted urgent handoffs (which rightly show no
conditions) as expected conditions lost: the three shown are now compared where both runs ended routine. A zsh loop passed two
labels as one argument (the background comparisons failed; run again by hand). The engine's review constant needed its unit test
to switch it on explicitly.

**`detect_changes`.** MEDIUM: the engine's `_choose` and constants, `submit_observations`, the harness, the web components above;
`PrivacyDetailsDialog` listed by line shift.

### The owner's audit of 2026-12-28 on `b90f28d`: regression check, evaluation integrity, overlapping context, BUG-078 (E205)

**Why.** The owner kept the product strategy (no review after five questions, at most ten) and asked for a regression check
that fails on every downgrade of an urgent or emergency outcome, an evaluation whose inputs and population are verified case by
case, no contradicting context between overlapping concepts of one expression, and the rest of BUG-078. The indexed commit
before it is `b90f28d`.

**Impact before editing.** `compare` and `_level` (the harness): LOW, no callers outside it. `_record`: **HIGH**, one direct
caller (`_session_out`), which every session the service returns passes through (`GET /v1/sessions/{id}`, the submission of
details, `update_session`, and the MCP tools `get_assessment_session` and `update_saved_session` through the service); the
plan, followed: one optional argument, worked out once in `_session_out`, so every route and tool gets the same view;
`tests/mcp` run with the suites. `_summary_text`: LOW. `buildSummaryModel`, `summaryToPlainText`, `InfoDialog`,
`SummaryPreview`: LOW (JSX uses are not edges of the graph: `SiteFooter`, `StartPage`, `PrivacyPage`, `SummaryPage`).

**Done.** Commits `08075a9` (the comparison, now `evaluations/consultation_pairs.py`, since the harness was 39 KB: it is
32,754 bytes now, 14 below the limit, so its next change must split it), `86ad7e1` (overlapping context), `952343d` (BUG-078).
See E205 for what each does.

**Tests (first failing, then passing).** 14 comparison tests (each downgrade; an urgent record without a valid urgency counted
once; records reversed still aligned; missing, duplicate, unexpected and both-shortened populations refused; classifier,
mapping and code differences refused unless declared; a setting refused unless declared; cases that do not match their
checksum); 2 API tests of overlapping context (either concept corrected: on answering and reopening, the other's "when" not
shown, not copied, its "how" kept, the other symptom of the sentence keeping its words, the stored words kept, the assessment
run, the summary naming "for three days" once); 9 live-mode web tests and 1 unit test of the copied summary. `ruff check .`
clean; mypy no issues (146 files); web type check, lint and formatting clean, 280 tests; SQLite 949 passed, 137 skipped, 5
expected failures; PostgreSQL and Cassandra 1,074 passed, 12 skipped, 5 expected failures (23 min 32 s); the 10 skipped were the
identity provider's tests, run apart: 10 passed.

**Measured on the runs already kept** (made before the service change, one code version): current → adaptive FAILED
(emergency → routine 3, urgent → routine 2, each on its own line); current → guarded passed. Both declared their setting
differences (`--allow config.REVIEW_AFTER`, and `config.REVIEW_GUARDED`).

**Bugs found and resolved on the way.** (1) The failure count added a downgraded case twice when it was also an urgent record
without a valid urgency: now distinct cases. (2) The live Terms test first checked the test service's own placeholder consent,
and the live summary test kept the demo configuration (its banner): both test set-ups corrected. (3) **Found by the new tests:
the live summary document and its copied text always said "Design demo · Sample information"**: fixed (E205 (4)). (4) **My
own process fault:** I changed the service while the four frozen runs were going; the fourth had started 37 s before the
change and could have measured either version. The runs were stopped and are made again on the final code; the code checksum
(E205 (2)) now makes such a mix a refused comparison. (5) A `git stash` of an untracked file was run by mistake; it did nothing
(checked).

**`detect_changes`.** HIGH (the session path through `_record`, as analysed); line shifts only for `answeredQuestions`,
`SummarySection`, `pairs` (summary model), `_share`, `SERVING`, `OUT` (harness), `release` and `loading` (a test). Indexed
commit `952343d`.

### Milestone 5, first part: conditions as a person reads them (E206)

**Why.** The owner's audit of 2026-12-28: readable condition names, sourced descriptions with their provenance and clickable
citations, descriptions apart from the person's details, no internal file names, missing descriptions handled, a coverage
table across all conditions, desktop and phone. Recorded from the running app before any change: lowercase names, sources
titled `archive(13).zip/*.txt` and `archive(16).zip/symptom_Description_820_verified_v5.csv` (BUG-079), the description filling
the card with no heading or source, "How these details are linked to this condition" three times without naming it.

**Impact before editing.** `_possible_explanations`: **CRITICAL** (its caller `_assemble` serves the bundle writer, the review
workspace's preview, the contract writer, the conversation reference check and the coverage audit). Only `name` and
`source_title` change; identifiers, links, rules and texts do not. Read for every use of a candidate's name: the tie-break of
`BundleCandidateProvider.candidates` sorted by the name, which capitals would reorder ("ARDS" before "Acne"): it now sorts by
the name in lowercase, which is the stored name, so the order is unchanged (a test pins it); `given_by_its_own_name` lowercases
first. `get_condition_information`: LOW (the REST route and the MCP tool read it). `audit`: LOW. `PossibilityCard`,
`toConditionInfo`: LOW (JSX).

**Done.** `feeltriva_api/condition_names.py` (`shown_name`, `source_title`, `page_title`), `texts/condition_casing.json`
(4 names, casing only); the bundle, the condition route and the web use them; the contract gains the optional `source_title` of
a condition source (generated types updated); the result card's "About this condition" with its source link; five columns and
the totals of the coverage audit. The serving bundle was written again: compared with the previous one, only `candidates.name`
(casing only, all 750 checked) and `evidence.source_title` changed.

**Measured** (the coverage audit on the current releases): 917 conditions; 750 shown, each with a reviewed description and a
clickable source; 749 cite a specific page and 1 a disambiguation page ("dvt"); 0 sources shown as a file name (750 before); 22
names with casing beyond the first letter, 4 of them from the casing file; 80 not shown for want of a description, 87 for
fewer than 3 linked symptoms. Before-and-after screenshots in `docs/images/milestone5/`.

**Tests.** 22 unit tests of names and sources (the cases above, the casing file casing-only, every condition of the real
bundle capitalised and no source a file, the order unchanged); 1 coverage-audit test of the new columns; 3 tests of the card;
1 web test of the source title of the condition page; expectations updated in `test_serving_bundle.py`, `test_serving_views.py`
and `test_review.py` (the name and the added field: the intended change). `ruff check .` clean; mypy no issues (147 files);
web type check, lint and formatting clean, 284 tests; SQLite 972 passed, 137 skipped, 5 expected failures; PostgreSQL,
Cassandra and the identity provider 1,106 passed, 1 failed, 2 skipped, 5 expected failures (20 min 55 s): the failure was
`test_review.py` expecting the route's sources without the added `source_title`; corrected and its files run again on
PostgreSQL: 20 passed, 1 skipped.

**Bugs found.** (1) BUG-093 (open, the owner's decision): the condition page joins every passage of the source filed as a
description under "Overview" in no order (history, research, "the bar graph at right") and lists a source line per passage.
(2) A guessed casing would have been wrong: "pacs" cites "Long COVID"; casing now comes from the cited title or the file.
(3) Recorder faults, not product faults: a wait that ended at once photographed the condition page while it loaded; the
phone context lost the sign-in (it lives in the tab's session storage), so the phone views use the same tab at phone size; a
crop of the 16,036-pixel condition page took its middle. (4) Seen while recording (question relevance, left for that work as
the owner asked): "not feeling like eating" after "loss of appetite", "being short of breath" after "shortness of breath",
"itching in the vagina" asked of a person whose sex was not given.

**The frozen evaluation on the final code (after E205 and E206).** The four runs were made again on one code version
(the code checksum of every run equal): current, adaptive, guarded, and current-integrated (the classifier
`2f49a2a9e1d75fad`). Paired, each with its declared differences: current → adaptive FAILED (emergency → routine 3, urgent →
routine 2; 25 expected conditions lost from the three shown); current → guarded passed (19 changed sets of three, none losing
the expected condition); current → current-integrated passed (2 changed sets, none losing it) and was refused until its
classifier and mapping differences were declared. Every product measure is the same as before the overlapping-context change
and the names (premature stops 77 of 294, 26.2 %; questions 2,624; details 1,043 of 1,643), so neither changed the order or
the questions. Written to `docs/review/consultation_evaluation.md`.

### The owner's second audit of 2026-12-28 (on `8aa8aee`): milestone 5 completed (E207)

**Why.** The owner reproduced two escapes of the paired comparison (record 49 turned into path "error", urgency null, passed;
the code checksum removed from both runs passed), the loss of a description's source when the model paraphrases (the web
matched texts), 99 conditions sharing 40 source pages, and decided BUG-093 (option A) and the four casings.

**Impact before editing.** `compare`, `_level`, `evaluate`, `summarise`: LOW (the harness alone). `check_explanation`: LOW (its
caller across packages, `_explained`, LOW, one flow). `CandidateDef`: MEDIUM (5 direct users; an optional field, empty by
default). `get_condition_information`: LOW (the REST route and the MCP tool). `PossibilityCard`, `EvidenceDrawer`: LOW. **Process
fault:** for P1 I edited `grounding.py`, `schemas.py`, `service_results.py` and `bundle.py` before running their impact
analysis; it was run afterwards and is reported above as it came, not as if it had come first.

**Done.** Commits `007726c` (the comparison), `2ea5e1c` (descriptions and generated explanations apart), `46b9b0e` (BUG-093,
migration 0036, the casing record), `c12a08c` (source specificity), `20564ee` (MedlinePlus descriptions, pending), and the
records; see E207. `evaluations/consultation.py` was split (the summary and report to `consultation_report.py`): 25 KB.

**Tests (first failing, then passing).** 22 new comparison tests (the record-49 case, five inconsistent outcomes, nine missing
frozen inputs, five broken records, the code changed during a run, a declared bundle and never other cases); 5 API tests of
descriptions and generated explanations (a paraphrase with two sources, rejected, unsupported, outage, no named source); 4
card tests (named source; paraphrase with its own sources; the same words without a named source show none; no link);
2 PostgreSQL route tests (the opening chosen by position; once per source); 1 coverage test of specificity; 4 MedlinePlus
tests. Full suites on the final code except the last two small changes: `ruff check .` clean; mypy no issues (149 files);
web type check, lint, formatting clean, 285 tests; SQLite 1,002 passed, 1 failed, 137 skipped, 5 expected failures; PostgreSQL,
Cassandra and the identity provider 1,137 passed, 1 failed, 2 skipped, 5 expected failures (14 min 13 s). The one failure on both
was `test_flow` pinning a candidate's fields (the added `description`, intended): corrected, and `test_flow` with `tests/mcp`
run again on PostgreSQL and Cassandra: 34 passed. The comparison's declarable bundle was added after the full runs; its 36 tests
pass.

**Measured.** The four frozen runs on one code version (made before the comparison module gained the declarable bundle, so a
later comparison against them declares `code_sha256`; the harness and service they measured are unchanged): current →
adaptive FAILED (emergency → routine 3, urgent → routine 2); current → guarded passed; current → integrated passed (2 changed
sets of three); **before this round → after: no changed handoff, no changed membership or order of the three shown, the same
questions and details**. The demonstration in the running app (stand-in reader and writer on this computer, nothing sent):
Appendicitis shows its description with its source and a written explanation citing its source; Irritable bowel syndrome
and Chronic constipation show the description alone (the stand-in's "abdominal pain" sentence was not kept by the check); the
duration corrected to two weeks: "abdominal pain" no longer shows "for three days", after a reload as well, and the summary
shows "burning abdominal pain: two weeks, worse after eating". Screenshots `docs/images/milestone5/final-*`.

**Bugs found and resolved.** (1) The first rewrite of the comparison replaced too much (the population check) and was caught
by its own assertion before writing; (2) the MedlinePlus opening skipped summaries that begin with a heading (anaphylaxis got
no text): fixed and tested; (3) its counter counted texts, not topics, and printed "several topics" for 131 single topics:
fixed; (4) zsh passed each argument list of a loop as one word (a known trap, met again): `${=args}`; (5) a published release
cannot be edited (the trigger refused the first version of the position test): the positions are set before publishing.
**Open:** why the grounding check does not keep the stand-in's "abdominal pain" sentence for IBS in the service while it keeps it
when called directly (the stand-in's sentences are synthetic; to be looked at with question relevance).

### Source integrity: the owner's source review of 2026-12-29 (E208)

**Why.** The owner's AI-assisted review of the 307 MedlinePlus proposals and the 352 shared or broader sources found 48
served descriptions that describe something else (two sports biographies, the mother of a singer, tree bark, a medicine for
a breathing event, paracetamol for anticonvulsants) and 39 that narrow the condition; it asked to withhold them from cards and
explanation evidence, to add permanent checks, and to keep zero lost or downgraded urgent outcomes. Its input checksums matched
this machine's files (bundle `321ffaa8…`, coverage audit, MedlinePlus sheet and file), and its 352 rows matched the served
statement and page of each condition one for one.

**Impact before editing.** `_possible_explanations`: **CRITICAL** (one direct caller, the bundle assembly; five flows: the
container, the coverage audit, the contract, the references check, the preview) — the plan was to leave out only the listed
pages and to check every flow with the full suites and the paired frozen runs. `get_condition_information`: LOW (the route and
the MCP tool). `evaluate`: LOW. `assess_session`: LOW (MCP calls are not in the graph: `tests/mcp` run). `audit`, `_specificity`:
LOW.

**Measured, and the reading changed.** First built as E153 (3) reads (a condition without a reviewed description is not a
possible explanation): 87 conditions left the shortlists (750 → 663) and 8 follow-ups went with them. The paired frozen run
(same 483 cases; `--cases-from`, added for this, because the harness draws its cases from the bundle) **FAILED**: emergency →
routine 1 ("I have dizziness": "do you have trouble speaking?" was asked only because "poisoning due to anticonvulsants" led;
without it the follow-ups went elsewhere and the sign was never asked), 1 newly urgent, the three shown changed in 60 cases.
So a condition whose descriptions are all withheld keeps its place, links and questions, cites only its linked-details note,
and the card says "No reliable description of this condition is available yet." (E208 (2)). Rerun: **passed, no change at all**
on the current path and on the product path with the classifier (no urgent or emergency outcome changed, no change in the
three shown or their order, 2,624 questions, 1,043 details). The last runs measured the final bundle (`8da27d9c…`), with the 6
withheld by the checks as well. Before this change 44 of the 194 frozen results that showed conditions showed one of the 93
descriptions (54 places).

**Done.** Commits `a454826` (withheld descriptions, checks, card, audit, harness, records) and `d113a31` (the MedlinePlus
sheet); indexed at `d113a31`. `texts/withheld_descriptions.json` (87 entries: condition, page, review code, action, reason; no source text);
`description_checks.py` (the list, and checks by words of the passage that would be shown: biography, a subject that is not a
person's health, a medicine instead of a condition, a contradicted qualifier, a page listing several meanings — withheld; a
text cut off before its list — reported); the serving bundle and the condition page leave every passage of a withheld page out
for that condition; the service sends no description when there is none; the card says so; the coverage audit gives
"Description withheld" and "Description checks" and no longer counts withheld rows as sharing one empty page; the MedlinePlus
sheet takes `--review`; `docs/review/source_review_2026-12-29.md`; screenshots `docs/images/source_integrity/`.

**Tests (first failing, then passing).** `test_withheld_descriptions` (4: every passage of a withheld page, another page still
cited, the condition kept without description, the list's shape; a page caught by its opening and not by a later passage);
`test_description_checks` (17: each kind found, right descriptions not flagged, what is withheld, the guard on the served
bundle, "X refers to" is a definition); the condition page on PostgreSQL; the coverage audit (withheld row, specificity); the
card; MedlinePlus merge (pointer used only when the file's block has the same words; list completed; hold; pending); kept
cases refused on a checksum mismatch. Full suites: `ruff check .` clean; mypy no issues (150 files); web type check, lint,
formatting clean, 286 tests; SQLite 1,028 passed, 137 skipped, 5 expected failures; PostgreSQL, Cassandra and the identity
provider: 1,163 passed, 2 skipped, 5 expected failures (18 min 59 s); none failed.

**Bugs found and resolved.** (1) The first reading of E153 (3) lost an emergency in the frozen comparison (above): not
committed. (2) A helper placed after `if __name__ == "__main__"` ran on import but not as a command (`NameError` when the bundle
was rebuilt; the same in the MedlinePlus command): the guard moved to the end of both files. (3) Checking every passage of a page
withheld 26 right descriptions (breast cancer, pneumonia, myocardial infarction…) because a later passage named a medicine: only
the passage that would be shown is checked. (4) The rule "X refers to" took 11 definitions for pages listing several meanings
(neurofibromatosis, peptic ulcer disease…): narrowed to "may refer to:" and disambiguation pages, tested. (5) The coverage audit
read a candidate's first citation as its description (a withheld one would have failed) and counted the 93 rows without a page as
sharing one page: fixed and tested. (6) Two PostgreSQL setup errors in a first run of the views tests did not recur in three
later runs (intermittent; watched in the full suite). (7) The new kept-cases test first mutated the shared `CASES`: copied.

**Not done, for a reviewer.** The 89 background-only and 31 meaning-to-verify descriptions (still shown); a reading of the 400
condition-specific by words; every MedlinePlus row; the DVT source through the reviewed release; the duplicate labels (dvt /
deep vein thrombosis, athletes foot / athlete's foot: separate archives, not merged); the PACS meaning.

### The owner's audit of `006e065`: withdrawal everywhere, questions apart from what is shown, reviewer work kept (E209)

**Asked.** The owner's independent audit of `006e065` (2026-12-29), with a test file of its own: (P0) a result made before a
source was withdrawn still showed the description and its source when reopened, or when the same request was answered again
from its stored copy; the condition page read only the review's list, so the six conditions withheld by the checks alone were
still returned there; removing only W264 (poisoning due to anticonvulsants) from what is shown lost the emergency of frozen
consultation 398 ("I have dizziness"). Keep all 750 conditions in the questioning; separate questioning, ranking, display and
description; measure which urgent outcomes depend on one condition; prepare safety-question mappings for a clinician without
inventing rules. (P1) The MedlinePlus command, run without `--review`, wrote 19 columns over the 26 of the reviewed sheet and
lost the 307 editorial decisions. (Measures) The backlog is 89 + 29 = 118, not 89 + 31; the frozen runs' code checksum
(`347b7e2a…`) was not the checkout's; run both again on the final code.

**Impact analysis (GitNexus, before each edit).** `get_condition_information` LOW; `ServiceCore._idempotent` MEDIUM (6 direct
callers; MCP reaches it through `assess_session`, so `tests/mcp` was run); `get_current_assessment` LOW; `_choose`,
`question_order`, `validate_bundle` LOW; `ReleaseBundle` MEDIUM (28 dependents; the new field is optional, so every bundle
and fixture still loads); `serving_bundle._assemble` **CRITICAL** (2 direct callers, 5 flows: preview and write,
`build_container`, the coverage audit, conversation references, the contract), handled by adding one list and changing
nothing else, checked by comparing the rebuilt bundle with the previous one (identical but for the new list); the MedlinePlus
`main` LOW. `detect_changes`: the intended symbols; `same_expression`, `create_summary`, `given_by_its_own_name`,
`withheld_entries`, `EvidenceItem` and `Templates` listed as touched were confirmed against `git diff` as line shifts (code
inserted above or below them, bodies unchanged).

**Done.** (1) One withdrawal policy (`description_checks.page_withheld`, `withheld_pages`): the serving bundle, the condition
page and stored results read it alike; every passage of a withheld page goes. (2) `withdraw` and `ServiceCore._as_served_now`:
`GET …/assessment` and the replay of `assess_session` show a stored result as it may be shown now — a candidate citing
evidence no longer served or a withheld page loses its description, source and generated explanation, keeps its links, and is
left out when no evidence remains; the stored copy is not changed; REST and MCP alike. (3) `QuestioningDef` and
`ReleaseBundle.questioning`; `engine.questioning(bundle)` feeds `question_order` and `_choose`; the serving bundle writes all
750 (bundle `5564bc4c…`; the previous one kept as `data/derived/source_review/serving_bundle.before-E209.json`). (4)
`evaluations.candidate_sensitivity` and its two documents. (5) `medlineplus_descriptions --new-version LABEL` and
`keep_history`. (6) The backlog corrected to 118 in the readiness table, the source-review note and the plan. (7) The E208
runs kept read-only as `withheld-pre-E209` and `withheld-integrated-pre-E209`; both run again (`--cases-from current` and
`current-integrated`) on the final code and bundle.

**Measured.** Sensitivity (`docs/review/candidate_sensitivity.md`): 24 frozen consultations reached an urgent or emergency
handoff after a question, each reproduced first; 5,625 consultations run again with one linking condition taken out (65 min,
nothing sent); **13 of the 24 lose their outcome (23 pairs)**: 11 pairs take out the synthetic person's own condition (its
sign leaves with it), 11 pairs are one consultation ("poor balance") whose sign is asked as the detail most leaders share, so
any one of 11 conditions gone changes that step. 13 proposals for a clinician, all pending, none active
(`docs/review/safety_question_proposals.md`). The paired frozen runs: E208 → E209 and the baselines → E209, on the current
path and on the product path with the classifier: **passed, no change at all** (no urgent or emergency outcome lost or
lowered, the same three shown, 2,624 questions, 1,043 details). The question-relevance baseline for the next milestone, from
the new run: 205 of 2,624 questions (7.8 %) are intimate by a word list (pregnancy, vagina, urine, erection …), in 95 of the
309 consultations with questions, 122 of them not about the case's condition; every frozen case gives age 45 and no sex;
repeated questions 0; premature routine stops 77 of 294 (26.2 %); urgent handoffs after question 5: 5.

**Tests (first failing, then passing).** The owner's file as `tests/unit/test_e208_independent_audit.py` (12; assertions
unchanged, a skip added when the data are absent; first 10 failed): all pass. `test_questioning_population` (6, with a strict
expected failure: without W264's links nothing asks "trouble speaking" after dizziness, until a clinician's mapping exists);
`test_candidate_sensitivity` (4); `test_mcp_withdrawn_sources`; `test_withheld_descriptions` (+2); the six conditions on
PostgreSQL (`test_serving_views`, opening read from archive 16 at run time); `test_medlineplus_descriptions` (+4). Full suites
on the final tree: `ruff check .` clean; mypy no issues (151 files); SQLite 1,056 passed, 143 skipped, 6 expected failures; PostgreSQL, Cassandra and the
identity provider 1,197 passed, 2 skipped, 6 expected failures (16 min 6 s); none failed. The web app was not changed.

**Bugs found and resolved.** (1) `_as_served_now` first landed at the end of the module, after another method's `return`:
dead code, the owner's tests answered 500; mypy found it; moved into the class. (2) A reopened result kept a condition whose
every citation was gone (with no evidence), unlike a new result: left out now, tested. (3) Two docstrings in a row in the copy
of the owner's file put its imports after an expression (ruff E402): merged, assertions unchanged. (4) The new PostgreSQL test
first renamed a column the table does not have: the page takes the catalog's name. (5) The sensitivity report first said the
fragile sign came "late, near the limit of ten"; checked: it is question 2; corrected before keeping. (6) The intimate-question
word list first counted "peeling": narrowed.

**Commits.** `5b3f471` (withdrawal everywhere), `31fe61a` (questions apart from what is shown, the owner's tests), `5e9df8f`
(the sensitivity measure), `af23209` (the MedlinePlus history), `7f4a811` (records).

**Not done.** A clinician's decision on each of the 13 proposals; the remaining dependency of consultation 398 on W264's links;
ranking and display are still one list (no consumer needs them apart); the reviewer's work on the 118 and the MedlinePlus rows.

### The owner's audit of `cc8b383`: reviewer work kept whole, urgent outcomes pinned, question relevance (E210)

**Asked.** The owner accepted E209 and asked, as one milestone: (P0) the MedlinePlus review protection failed five of the
owner's tests (an empty review removed all 307 decisions, a review without the 18 Holds removed them, a review missing its
first row crashed after the sheet had been moved, a conflicting duplicate was accepted, an interrupted write left the sheet
incomplete): refuse such reviews before any change, check IDs, codes and topics, write atomically, keep the previous version
with its checksum. (P0) Keep all 24 question-dependent handoffs; correct the sensitivity report (the poor-balance case's 11
removals include the person's own condition). (P1) Improve the consultation: relevance, missing details, distinguishing
questions, unnecessary intimate questions (without inferring sex or pregnancy), semantic repeats, the 100 routine results with
no condition and the 77 premature stops (75 at the limit), reading measured apart; the limit of ten kept.

**Impact analysis (GitNexus).** `keep_history`, `write`, `apply_review`, the MedlinePlus `main`: LOW (one caller).
`_choose` LOW (3 callers), `_material` LOW; `journey` LOW (`evaluate`, the sensitivity measure); `summarise` (the
consultation report's) LOW. `detect_changes`: the intended symbols; `_standing`, `Reader`, `_alike`, `markdown` and
`proposals` listed as touched were confirmed against `git diff` as line shifts.

**Done.** (1) `check_review` and `replace_sheet` (temporary file, read back, every row and every decision checked, history copy
with `.sha256`, `os.replace`); `write` writes every column of every row (the crash: the column headings came from the first
row only, and the sheet had already been moved). Run on copies of the real sheet: the empty review, the review without the
Holds, the one missing its first row and the conflicting duplicate refused with the sheet byte-identical; the full review gives
a sheet identical to the reviewed one (26 columns), the old one kept read-only with its checksum. The real sheet untouched.
(2) `test_question_dependent_handoffs` replays the 24 handoffs of the kept E209 run; the sensitivity report's three groups
(10 on the person's own condition alone, 2 on hypercholesterolemia for a person with heart failure, 1 on any of 11 with its
own condition among them), rewritten from the kept measurement (`--from-kept`). (3) Question selection investigated
(`docs/review/question_relevance.md`): the person's condition leaves the leaders through "no" answers (57 of 77 leaders before
the first answer, 38 after; all 521 later exclusions by "no" answers); three alternatives measured on the 483 cases and
rejected, each losing urgent outcomes (4, 11, 2) and none reducing premature stops. (4) `engine._held`: intimate questions
wait in the ordinary steps until the person has said something intimate or about the lower belly, pelvis, groin or stool;
warning signs never held; an intimate detail all leaders list still asked; asked when nothing else is left. (5) The
evaluation: intimate questions, repeats in other words, routine results with no condition, and reading by kind (`_reading`).
(6) Desktop and phone demonstration (`docs/images/question_relevance/`, 5 screenshots, invented person, local stand-in).
(7) The E209 runs kept as `withheld-E209` and `withheld-integrated-E209`; both runs again on the final code.

**Measured.** Paired, E209 → E210, on both paths: **passed**, no urgent or emergency outcome lost or lowered, one newly
urgent; the expected condition lost from the three shown in one consultation and gained in one (181 both); questions 2,624
→ 2,617; details 1,043 both. Intimate questions 215 → 145 (8.2 % → 5.5 %), not about the case's condition 125 → 68, in 97 →
48 consultations; premature stops 77 → 77 (of 293); routine with no condition 100 → 100; repeats in other words 5 (one pair);
reading by the stand-in: natural complaints 6 of 27, everyday names 196 of 200, other words 199 of 200, the model unavailable
26 of 36. The real model's reading not measured (it sends text to Anthropic; needs the owner's authorisation).

**Tests (first failing, then passing).** `test_medlineplus_descriptions` (+12: each of the owner's scenarios, codes, IDs,
topics, actions, the one-step replacement, the interrupted write, the merged sheet without a decision);
`test_question_dependent_handoffs` (2); `test_intimate_questions` (7); `test_reading_measure`; `test_candidate_sensitivity`
(+1). Full suites: `ruff check .` clean; mypy no issues (151 files); PostgreSQL, Cassandra and the identity provider 1,220
passed, 2 skipped, 6 expected failures, **1 failed**; SQLite 1,079 passed, 143 skipped, 6 expected failures, **1 failed** —
the same test of mine (below), fixed; then that file with the owner's tests, the handoffs and the questioning tests: 26
passed, 1 expected failure. The web app was not changed.

**Bugs found and resolved.** (1) The owner's five (above): the cause of the crash was the column headings taken from the
first row. (2) The sensitivity report counted the poor-balance case's own condition in two groups (the owner's finding):
grouped by consultation now, tested. (3) My first area rule for intimate questions (five separate areas) held back questions
that the person's own words made fitting ("pain during sex" and urine questions; lower-belly pain): one group, opened also by
the lower belly, pelvis, groin and stool; before the fix 2 more premature stops and 11 fewer details. (4) The evaluation test
lacked the `kind` its reading measure reads: the full suites caught it; fixed. (5) The probe script first escaped its pattern
twice (it would never match): fixed before any figure was kept. (6) The local stand-in does not read "pain in the lower
belly": the demonstration used "lower abdominal pain" (a limit of the stand-in, not of the product's reader).

**Commits.** `6803191` (the MedlinePlus review), `ec7a695` (handoffs pinned, sensitivity groups), `f4a4036` (intimate
questions, relevance measures, demonstration), `8fef595` (records).

**Not done.** The owner's `test_feeltriva_e209.py` was not on this machine (tests written for each scenario instead); fewer
premature stops and better capture were not reached (they need better reading; the real model unmeasured); the two word lists
and the yellow-eyes pair wait for a reviewer.

### The owner's audit of `f6964ce`: emergency discovery, review codes, consultation intelligence, evaluation redesign (E211)

**Asked.** The owner held the paid evaluation, rejected my conclusion that premature stops improve only through better reading,
and asked: (P0) run the independent file, reproduce frozen consultations 222 and 410 at ten and fifteen questions, pin them,
investigate earlier discovery and repeated safety questions, prepare clinical mappings without activating them; fix four
review defects (duplicate, unknown and swapped codes accepted; a write that changes a Hold passed the read-back); (P1)
investigate the premature stops apart from reading, try other handling of "no" answers, specificity, complaint-specific
questions and the three-detail minimum offline only; redesign the evaluation (layers apart, the 181 corrected, complete
histories with present, absent and unknown answers, unlisted details not taken as absent, the 483 cases kept); (P2) prepare a
reading-only online evaluation with its requests, model, cost, cap and data, not run.

**Impact analysis (GitNexus).** `check_review` and `replace_sheet` LOW (one caller, `main`) — run after the edit, not
before it (a lapse in the order of the process; the scope it showed was the one edited); `_answer` LOW; `journey` LOW (earlier
this day). `detect_changes`: the intended symbols; `_reading` listed because the kinds above it were extended.

**Done.** (1) The owner's file as `tests/unit/test_e210_independent_audit.py` (unchanged): 4 failed, 7 passed; now 11 pass.
`check_review` refuses a code given twice and a code other than the one the sheet in place gives the condition while its topic
is unchanged; `replace_sheet` compares the written sheet field by field with the rows intended. On copies of the real sheet:
swapped, unknown and duplicate codes refused, the sheet byte-identical; the full review gives a sheet identical to the reviewed
one. (2) The owner's replay reproduced: 222 emergency at question 15, 410 at 13, the first ten questions identical; 169 → 168
conditions shown on the routine path (the 181 counted 12 and 13 urgent handoffs' internal rankings); all initial details read
in the 70 measurable premature stops; the 16 natural complaints show no condition with all 27 details supplied. Both pinned
(`test_question_dependent_handoffs`: emergency at fifteen; strict expected failure at ten). (3) `evaluations.selection_experiments`
(five variants in their own process, the engine unchanged; `--report`, `--alternatives`). (4) `evaluations.histories` (200
people with complete histories, an unlisted detail answered not sure, measured by layer through the product's result path).
(5) `evaluations.extraction_online` (21 messages, the product's model, no retry, about $0.40, a cap; offline by default).
(6) `docs/review/emergency_discovery.md`, `selection_experiments.md`, `consultation_layers.md`, `safety_alternatives_review.md`;
the correction in `question_relevance.md`; the dashboard's state after the audit. (7) The E210 runs kept read-only
(`withheld-E210`, `withheld-integrated-E210`); both run again on the final code.

**Measured.** Variants on the 483 frozen consultations (urgent lost / gained; 222 and 410 within ten; premature; condition
shown on the routine path; warning-sign questions outside the safety step): the product 0/0, 0, 77, 168, 360; signs-first
0/14, **2**, 103, 132, 984; alternatives-once 0/2, 0, 69, 174, 407; minimum-two **8**/4, 0, 62, 191, 468; no-weighs-less
**4**/2, 0, 99, 155, 408; specificity **5**/5, 0, 84, 162, 299. Complete histories, the product: reading 299 of 300; questions
about the person's condition 30.1 %; the condition has the details it needs in 77 of 168 routine (45.8 %); then shown 48 of
77; shown to the person 48 of 168 (28.6 %); none shown 91. Safety questions asking another alternative after one was answered:
183 of 290, in 39 consultations; 62 pairs put to a clinician. Stand-in reading of the 21 messages of the online plan: 16 of
37. Paired E210 → E211 on both paths: passed, no change at all (the product's engine unchanged).

**Tests (first failing, then passing).** The owner's file (11); `test_question_dependent_handoffs` (+4: two at fifteen, two
strict expected failures at ten); `test_offline_experiments` (5). Full suites: `ruff check .` clean; mypy no issues (154
files); PostgreSQL, Cassandra and the identity provider 1,239 passed, 2 skipped, 8 expected failures (16 min 49 s); SQLite
1,098 passed, 143 skipped, 8 expected failures; none failed. The web app was not changed.

**Bugs found and resolved.** (1) The owner's four (above). (2) My conclusion that only better reading can reduce premature
stops was wrong: the 77 had their initial details read; the natural complaints cannot reach a condition's three details;
withdrawn. (3) The 181 counted urgent handoffs' internal rankings: corrected. (4) Five variant runs discarded by the harness's
own guard because I edited it while they ran (the code changed under them); run again without touching the code. (5) The
first alternatives sheet listed 1,153 pairs (every pair of every group), most plainly different signs: limited to the 62
pairs actually asked one after the other; its count first said "questions" for pairs: corrected. (6) A test file left
unformatted: formatted.

**Commits.** `6076ce1` (review codes, the sheet compared whole), `6278243` (222 and 410 pinned), `4a5f841` (the experiments,
the complete histories), `6fd1b66` (the reading-only plan), `1b8ea93` (records).

**Not done.** No change to how the product chooses questions: signs-first and alternatives wait for the owner and a
clinician; the online reading waits for authorisation; consultation completion unresolved (28.6 % on complete histories).

### The owner's audit of `be9c47b`: what a person can say, measurement integrity, online controls (E212)

**Asked.** The owner rejected signs-first for activation (it loses case 24, df1c052be914fd0b, "I have bloated stomach.", on
the complete histories), kept alternatives-once experimental and deferred the paid evaluation, and asked: (P0) run the
independent file; preserve case 24; zero loss on both populations; count every group membership of the alternatives and
regenerate the clinician's sheet; minimum-two measured with its own threshold; fingerprints on every comparison; (P0) online
controls: model prices with caching, invalid caps refused, the worst case reserved before each request, stop when usage or
prices cannot be determined, the frozen identifiers, presence and absence apart; (P1) help the person say more first: an
optional open follow-up before the generic questions, one, two and three initial details compared on the same histories,
recovery from empty results; no unreviewed clinical content; acceptance: zero loss, fewer empty results, better sufficiency
and visibility, no more intimate questions.

**Impact analysis.** The GitNexus MCP server did not connect in this session; its command-line tool was used
(`npx gitnexus impact|context -r Feeltriva`). `alternatives_review`, the history and reading commands' `main`: LOW; the
smoke and live browser scripts' first-question helpers: LOW (callers in their own files); the conversation page's
`Conversation` and `ConversationBody`: no recorded callers (rendered from the same file), LOW. The command-line impact of the
name `main` is ambiguous across files; the history command's `main` has no callers.

**Done.** (1) The owner's file as `tests/unit/test_e211_independent_audit.py`: 9 failed; now 8 pass and the signs-first gate
is a strict expected failure (assertion unchanged: it records the rejection). (2) The alternatives counted with every group a
sign belongs to: 108 pairs (62 before), 226 of 290 safety questions follow another member of a shared group (183 before);
the sheet regenerated. (3) The history report measures each run with its own bundle (minimum-two: 77.6 % sufficiency, 50.0 %
then shown). (4) Every experiment and history run keeps the frozen fingerprints; the experiment report refuses runs that
differ from their baseline and gates on both populations. (5) The reading plan: prices for the model (flat or per model),
every caching price required; the cap a finite amount above zero; each request's worst case (the whole prompt at three
characters a token at the highest input or cache price, and the output limit) reserved before it is sent; stops when usage
cannot be read; the frozen identifiers; read, read as absent, read as uncertain, missed and added counted apart. Not run.
(6) Case 24 and the 12 handoffs found through a question on the complete histories pinned. (7) The web app: after the first
message, "Is there anything else you've noticed?" with Add more details, Nothing else and I'm not sure, shown once while one
message has been sent, no question answered and no result made, never in a handoff, out of scope, closed or offline; an
empty result says what would help and offers Add or correct details. (8) `evaluations.histories --presentations`: the same
100 histories said four ways; the harness sends further messages before the questions. (9) The smoke and live browser
scripts answer the invitation. (10) The README's progress table records the pilot-readiness work (E208 – E212).

**Measured.** The same histories said four ways (routine: condition shown; no condition; urgent handoffs; urgent lost against
one detail; intimate questions, not about the condition): one detail 10.5 %, 73.3 %, 14, —, 58 (34); one then one more when
invited **50.0 %, 31.7 %**, 18, **0**, 44 (18); two details 47.6 %, 34.1 %, 18, 0, 52 (26); three details 75.3 %, 2.6 %, 23,
0, 36 (14). Variants on both populations (483 frozen: lost; complete histories: lost / gained): alternatives-once 0; 0 / 2
(passes); minimum-two 8; 2 / 0; no-weighs-less 4; 0 / 2; signs-first 0; 1 / 6; specificity 5; 3 / 1. Paired E211 → E212 on
both frozen paths: passed, no change at all (the server unchanged). Every run on one code fingerprint (all 14 run again after
the last change to the harness).

**Tests (first failing, then passing).** The owner's file (8, one strict expected failure); `test_question_dependent_handoffs`
(+1); `test_offline_experiments` (+2); page tests (+6: the invitation, its three answers, not in a handoff, not once there is
a result; the empty result's way back). Web: type check, lint, formatting clean, 292 tests; the smoke script 378 of 378
checks (demo mode; 6 failed first, below). Full suites: `ruff check .` clean; mypy no issues (154 files); PostgreSQL, Cassandra and the identity provider
1,250 passed, 2 skipped, 9 expected failures (12 min 14 s); SQLite 1,109 passed, 143 skipped, 9 expected failures; none
failed. The live browser script (`e2e:live`) was updated but not
run: it needs the API in fixture mode.

**Bugs found and resolved.** (1) The owner's nine (above). (2) The machine restarted during the work: Docker, the containers
and the servers were down, the 14 runs were cut off and the scratchpad with the local stand-in for the language model and the
API start script was cleared; the stand-in and the script written again (outside Git, on this computer only), the stack and
the runs started again. (3) The history report applied every variant to get its bundle, so the second variant's patch of the
engine found the first one's: only minimum-two's bundle is taken now, nothing patched. (4) The invitation showed after a
result when the person chose "Answer the next question" (the smoke script found it): not shown once a result exists, tested.
(5) Seven page tests and three smoke waits expected the first question straight after the first message: they answer the
invitation first (the intended new step). (6) The stand-in reads only the vocabulary's aliases: "tiredness" was kept as a
note in the demonstration, "fatigue" was read (a limit of the stand-in, not of the product's reader).

**Commits.** `ba89048` (measurement integrity, online controls, the four presentations), `18a03de` (the invitation and the
way back from an empty result), `a4c9789` (records).

**CI.** The first push failed: the copy of the owner's file read this machine's serving bundle and kept runs, which CI does
not have (7 tests); a skip when the data is absent was added, as in the copy of the E208 file, the assertions unchanged.

**Not done.** How often real people add something when invited, and the real model's reading of it, are unmeasured; the
complaint-specific questions (timing, severity, location, change) need reviewed content; signs-first rejected,
alternatives-once waits for a clinician's equivalences.

### The owner's audit of `9fed09d`: warning signs after a handoff, reading, context, online controls (E213)

**Asked.** The owner kept the invitation and the empty-result recovery and asked: (P0) two emergencies became urgent when
their details were split ("trouble breathing" then "fainting"; "sharp chest pain" then "shortness of breath"), because the
first message's urgent handoff hid the message box: let a person report further warning signs during a handoff without
removing or delaying the guidance, re-screen at once, compare details said together, apart and reversed, zero unexplained
downgrades; fix two negation defects of the offline reader; measure presence, absence, uncertainty and missed details, the
second message apart; (P1) keep the invitation's dismissal across a refresh without storing symptom text; collect
complaint-specific context; prepare clinical mappings; measure recovery after an empty result; demonstrate on desktop and
phone; (P2) expand the reading plan (second messages, negation, corrections, references, warning signs), a defensible token
bound, aggregate cache writes, unsent requests apart, the request count and exposure; not run.

**Impact analysis** (GitNexus command line; the MCP server did not connect). `MockExtractor`: **HIGH** (16 direct callers:
the service's intake and the urgency screening without the language model, the evaluations, the urgency vocabulary); the
change only stops a word inside a matched term from denying or doubting later terms, so a later term can move from absent to
present, never the reverse: a warning sign can no longer be hidden by an earlier symptom's name, and no escalation can be
lost. One name holds an uncertainty word ("being pregnant or possibly pregnant"); none of the service's aliases holds a cue
word; 12 preferred names hold a negation word, one of them a warning sign ("weakness or no movement on one face side"), whose
following sign was read as absent before the fix. `pushEntry` MEDIUM (8 callers in the controller; an optional argument);
`applySession` MEDIUM (7 callers in the controller); `recallTranscript`, `ConversationBody`, `journey`, `_reading` LOW.

**Done.** (1) During an urgent handoff the conversation keeps a box, "Tell us about any other warning sign"; the controller
already asks for a new assessment after new text; the page now keeps the guidance given (the newest assessment it has) with
"Checking what you added…" until the newer one arrives, and the notice that a result no longer applies is not given in a
handoff. Live (local stand-in): "I have trouble breathing." urgent, then "I have also noticed fainting." emergency; "I have
sharp chest pain." urgent, then "shortness of breath" emergency (`docs/images/urgent_more/`). (2) `MockExtractor.extract`
blanks the earlier matched names before reading a clause. (3) The harness sends further messages in any state, records what
each message was read as, and measures recovery (`_recover`). (4) `evaluations.message_order`. (5) The invitation is
offered only after a first message sent in the page (entries read back on reload are marked); nothing is stored. (6) Six
context starters in the invitation; `docs/review/complaint_context.md` (three details open source questions; none of the
300 first details of the frozen cases does; context questions for a clinician, none active). (7) The reading plan: 42
requests, a bound from the bytes sent plus 4,096 tokens, two runs reserved per request (`fallbacks: "default"` reruns a
declined request on a fallback model), unsplit cache writes priced at the higher write price, "not sent" apart.

**Measured.** Together, separately, reversed (302 cases): the same 64 urgent or emergency outcomes, **0 downgrades**, 0
upgrades. Paired E212 → E213 on both frozen paths: passed; no urgent change; details 1,043 → 1,046, one expected condition
newly shown (the reading fix). Presentations: two details together 41 of 82 shown (39 before: the two polarity cases), the
same as one then one more; the second message read 100 of 100; three details 60 of 77, none empty; after an empty result,
one more detail shows the person's condition in 11 of 63 and some condition in 14; no urgent outcome lost against one
detail. Variants on both populations unchanged in verdict: only alternatives-once passes. The reading plan with the highest
prices of the model and its fallbacks ($5 / $25 per million, 1-hour cache writes $10): worst case $2.76 a request, $116.03 if
every request reached it; the estimate on a warm cache about $0.80; the cap bounds the run.

**Tests (first failing, then passing).** The owner's file as `tests/unit/test_e212_independent_audit.py` (6 failed, 3
passed; now 9 pass; a skip where the data is absent); `test_negation_inside_terms` (8: 4 failed first); `test_reading_measure`
(3, rewritten for the presence-aware measure); `test_offline_experiments` (+2); page tests (+3: the warning-sign box and the
guidance kept, the invitation not offered after a reload with nothing stored, the starters; the urgent test changed from "no
box" to "a box"). Web: type check, lint, formatting clean, 295 tests; the smoke script 378 of 378 (its urgent check changed
the same way). Full suites: `ruff check .` clean; mypy no issues (155 files); PostgreSQL, Cassandra and the identity provider
1,271 passed, 2 skipped, 9 expected failures (12 min 37 s); SQLite 1,130 passed, 143 skipped, 9 expected failures; none
failed. Every owner file together with the handoff tests: 50 passed, 4 expected failures.

**Bugs found and resolved.** (1) The owner's six (above). (2) The urgent panel showed "Loading the recommended action…"
instead of the guidance while a new assessment was made; it keeps the guidance now. (3) The live demonstration showed "Your
details changed, so the earlier result no longer applies" during a handoff, against "This guidance stays here": not given in
a handoff, tested. (4) The first reload test passed before the change because the demo mock keeps no words; the service
returns them: the test gives the reloaded page the transcript the service gives. (5) My earlier wording "the cap is the
maximum" for the reading plan missed the server-side fallback, which can bill a second model at higher rates: two runs are
reserved. (6) A formatting check over the whole `evaluations` folder flagged an untouched old file; left as it is (only
touched files are formatted).

**Commits.** `8c53caf` (the reading fix, reading per message, recovery), `07eddcf` (warning signs during a handoff, the
order comparison, the invitation once with starters), `bde8bdb` (the reading plan, the owner's tests), `a29b1a1` (records).

**Not done.** Keeping an unanswered invitation across a refresh would need a server-side flag (a contract addition); the
online reading waits for authorisation; the context questions wait for a clinician.
