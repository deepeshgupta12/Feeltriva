# Contracts

`openapi.json` is the contract of the assessment API as the product serves it: the contract the handoff
supplied (`specs/openapi.json`, which is not edited) with the product's additions. A test
(`tests/api/test_contract.py`) checks that every supplied operation and field is in it unchanged, that every
operation in it is served under the same `operationId`, and that real answers of the service match its shapes.

Additions so far:

| Since | Addition |
|---|---|
| M3.12 | `ObservationRecord.display_name` and `value_label`: the item's name and the stored answer in words, beside the internal values |
| M3.12 | `location`, `pattern`, `triggers`, `relieving_factors` on an observation, sent and returned |
| M3.12 | `GET /v1/sessions/{session_id}/assessment` (`getCurrentAssessment`) |
| M3.12 | `GET /v1/conditions/{disease_id}` (`getConditionInformation`), served since M2.9 and now in the contract |
| M3.16 | `GET /v1/consent` (`getConsent`); `SessionCreate.training_consent`; `consent_version`, `consent_accepted_at` and `training_consent` on a session; a session is started only with the current consent version (409 `consent_version_not_current`) |
| M3.10 | `GET /v1/sessions` (`listSessions`): the conversations the caller chose to keep; `PATCH /v1/sessions/{session_id}` (`updateSession`): keep or take out, set or remove the title; `SessionCreate.saved`; `saved` and `title` on a session. A kept conversation can be read after it has ended, not changed |
| M5.8 | `Session.reply`: in the answer to a message the person wrote, what the product understood, in words, for the person to check; absent in an urgent state (E152) |
| M5.8d | `GET /v1/release` (`getRelease`): whether what the service serves is sample content (the synthetic fixture), so that the app labels sample content and nothing else |
| L1a | `Consent.training_included`: improving the product is part of the terms, agreed by continuing (version 2 on, E156); a session started under them is recorded with `training_consent` true |
| M6.4a7 | `POST /v1/auth/sign-up` (`signUp`): a person creates their own account (email and password, the address not confirmed, E157) and is signed in; 409 `account_exists`, 400 `password_not_accepted` or `address_not_accepted` |

`openapi.internal.json` lists the routes of the review workspace (`/internal/v1/review/…`) as the service itself
describes them. It is written by `uv run python -m feeltriva_api.contract` and a test checks that it is current.
These routes are for reviewers only; their answers carry no declared shape yet.

The web app's types are generated from `openapi.json`:

```bash
cd apps/web
pnpm gen:api
```

Nothing in a user-facing shape carries a code of an outside vocabulary (decision E63).
