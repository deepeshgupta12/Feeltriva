# Data residency in India: the complete data flow (milestone 2)

> Prepared on 2026-12-23 for the owner (decision E196). India-based data residency is the preferred architecture for
> the pilot (E194). Choosing the AWS Mumbai region alone does not satisfy it: this document lists every place personal
> or health data goes, including what would be processed outside India. Nothing has been provisioned.

## What data exists

| Data | Personal or health | Where it is created |
|---|---|---|
| Account: email address, password (hashed), roles | Personal | Identity provider (Zitadel) |
| Consent records and terms version | Personal | Service (PostgreSQL) |
| Conversation: messages (encrypted), details, answers, results | Health | Service (Cassandra) |
| Audit records (counts and identifiers, no health text) | Personal (pseudonymous) | Service (PostgreSQL) |
| Anonymised learning copy (consented; identifiers removed, age as a range) | Health, de-identified | Service (PostgreSQL) |
| Knowledge base, rules, releases | Neither | PostgreSQL, serving bundle file |
| Logs (redacted; no health text by design) | Personal (request metadata) | Service, web server |
| Backups of PostgreSQL and Cassandra | As their sources | Backup storage |

## Where each processing step happens, in the proposed pilot architecture

| Step | Component | Location (proposed) | Data | Leaves India? |
|---|---|---|---|---|
| Browser | The person's device | Wherever the person is | Session token in session storage | — |
| Web app delivery | Static files on AWS (S3 and CloudFront) | Mumbai origin; CDN edges worldwide | No personal data in the files | Static files only |
| Sign-in | Zitadel container | Mumbai | Email, password hash, roles | No |
| Assessment service and MCP server | Containers | Mumbai | All conversation data in transit | No |
| PostgreSQL | Managed database | Mumbai | Consent, audit, learning copy, accounts (Zitadel's own database) | No |
| Cassandra | Nodes or managed service | Mumbai | Conversations | No |
| Backups | Object storage | Mumbai (a second Indian region, Hyderabad, for disaster recovery is an option) | Copies of both databases | No, if kept in Indian regions |
| Monitoring and logs | CloudWatch or equivalent | Mumbai | Redacted logs and metrics | No, if kept in Mumbai |
| **Language model: reading messages, explanations, everyday words** | **Anthropic API** | **Anthropic's infrastructure (outside India unless arranged otherwise)** | **The person's message text, the vocabulary, the condition evidence and the person's details for explanations** | **Yes** |
| Embeddings (retrieval index) | Voyage AI | Outside India | Knowledge text only; not called during a consultation | Knowledge only |
| Source code | GitHub | Outside India | No personal data | Code only |

## What is processed outside India today

1. **Every free-text message and explanation request goes to Anthropic's API.** This is the main gap. Options for the
   owner:
   - keep the Anthropic API and record the cross-border processing, with its terms (data retention, use for training,
     sub-processors) checked against Anthropic's current commercial terms and the Indian law of personal data;
   - use Claude through a cloud provider's service available in an Indian region (verified on 2026-12-24: see
     "India-resident alternatives" below);
   - run without the language model, with the deterministic reader only, which today misses much everyday wording.
2. **Content delivery edges** serve only static files; no personal data.
3. **Voyage AI** receives only knowledge text when the retrieval index is built, never a person's data.

## Third-party processors (pilot)

| Processor | What it receives | Location |
|---|---|---|
| AWS (hosting, databases, storage, monitoring) | All stored data | Mumbai (Indian regions) |
| Anthropic (language model) | Message text and explanation requests | Outside India unless arranged |
| Zitadel (software, self-hosted) | Runs inside our infrastructure; no data leaves | Mumbai |
| GitHub | Code only | Outside India |

## India-resident alternatives to the Anthropic API (milestone 1C, decision E197)

> The owner's decision of 2026-12-23: Anthropic processing outside India is **not approved for real patient data**;
> evaluate India-resident alternatives. Checked on 2026-12-24 against the providers' official documentation (sources at
> the end); nothing was provisioned, no account opened, no request sent to any of them. Prices are list prices in USD.
> INR will be given at the day's rate in milestone 7's cost comparison.

### What the current provider offers

The Anthropic API lets a request choose where the model runs (`inference_geo`), but only `"global"` or `"us"`. Data at
rest (workspace geo) is `"us"` only. **There is no India option on Anthropic's own API**; the same holds for Claude
Platform on AWS and Anthropic-managed Claude on Google Cloud, whose stored data is also US-only.

### The alternatives

| Option | Stays in India? | Feasibility | Cost, compared with today | Limitations |
|---|---|---|---|---|
| **A. Today: Anthropic API, Claude Opus 5.5** | No (global routing; "us" at 1.1x) | Running | Measured: about $0.019 a message on a warm cache, $0.32 for the first in an hour (cache write) | Not approved for real patient data |
| **B. Amazon Bedrock, India profile, Claude Sonnet 5** (`in.anthropic.claude-sonnet-5`, also listed for Sonnet 5.6) | **Yes**: AWS routes the request only between Mumbai and Hyderabad. Model providers have no access to prompts or completions (AWS) | High. The product already uses Anthropic's SDK, which Bedrock accepts at its own address. The features the product uses (structured outputs; explicit prompt caching with a one-hour lifetime) are listed as supported. Mostly a change of settings (address, key, model name) plus an AWS account | Estimate, assuming the same token counts as measured: about $0.015 a message warm, about $0.18 for the first in an hour. List $2 / $10 per million input / output tokens plus the 10 % regional premium; billed by AWS | **Not Opus**: Opus 5.5 and 5.6 are offered in Mumbai only through global routing, which leaves India. Reading quality must be measured again: extraction was 91.1 % on Opus 5.5 (M5.5). AWS marks the India profile as "limited model selection": newer models may not come to it. An AWS account is paid infrastructure. Bedrock's gateway failover must stay off, because it can send a request to an outside endpoint |
| C. Google Cloud (Vertex AI), Mumbai | Not established | Low for now: sources conflict on whether Claude is offered in Mumbai, and Google's own page lists the region without partner models | — | Not verified; not recommended until Google's model-and-region table shows it |
| D. An open-weight model run by Feeltriva in Mumbai (on our own GPU servers) | Yes, within our own account | Medium to low. It needs a new adapter (the product speaks Anthropic's interface), a GPU server, and operation and updates by us | A GPU server is billed by the hour whether used or not; price it with the AWS calculator in milestone 7 if chosen | Quality unknown until measured on the gold set; the most engineering and operations work; safety behaviour (instructions hidden in messages) to be tested again |
| E. No language model: the word matcher alone | Yes, nothing leaves | Running today as the fallback | None | Misses much everyday wording: of the 140 proposed urgency expressions, 129 are not recognised today. No explanations written; the reviewed texts only |

### Recommendation (for the owner's decision)

Option **B** is the only one that keeps processing in India with a Claude model and little engineering. The owner's
decision of 2026-12-24: it is the preferred candidate; **offline preparation only** until the product defects of the audit
are resolved: no AWS account, no expenditure, no real patient data, no global fallback. The preparation:

1. **Permissions** (corrected after the owner's review): a geographic profile needs the India profile
   (`in.anthropic.claude-sonnet-5`) in the source region **and the model in every destination region of the profile**,
   Mumbai and Hyderabad; restricting everything to Mumbai alone would break it. Global routing is denied explicitly:
   AWS marks a global request with the region value `unspecified`, so a deny on that value (and no global profile in any
   policy) keeps every request in India. The exact policy is checked against AWS's documentation before any account
   exists.
2. **Boundaries to verify per region** (Mumbai and Hyderabad): Bedrock's data retention and abuse-monitoring storage,
   invocation logging (off, or into our own Indian storage), prompt caching (where the cache lives and for how long),
   backups, and that no gateway or failover can route outside India.
3. **The comparison**, the same invented cases on Opus 5.5 (today) and Sonnet 5 in India: extraction (the gold set of 61
   messages, items by precision and recall), emergency recognition (the engineering cases of the urgency evaluation with
   the model available), explanation quality (the 15 of M5.5, the check of M5.3), median and slowest response, and cost
   per completed consultation from the measured tokens.
4. **Maximum proposed expenditure, for the owner's approval before any paid run:** about 200 requests on each model
   (61 extraction, about 100 urgency sentences, 15 explanations, about 20 walk-through consultations), estimated at
   USD 3 – 6 per model with the vocabulary cached; **proposed cap USD 15 in all** (Bedrock and the Anthropic API together),
   stopped automatically when reached. Nothing is sent until the owner approves the cap.

Real patient data stays off every external model until a decision is recorded (E197).

Sources: Anthropic, [Data residency](https://platform.claude.com/docs/en/manage-claude/data-residency) and
[Pricing](https://platform.claude.com/docs/en/about-claude/pricing); AWS,
[Claude Sonnet 5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5.html),
[Regional availability by models](https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html),
[Data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html),
[Geographic cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/geographic-cross-region-inference.html)
and [Global cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html); Google,
[Locations for machine learning services](https://docs.cloud.google.com/vertex-ai/docs/general/locations).

## Decisions for the owner

1. Whether processing message text by Anthropic outside India is acceptable for the pilot, and on which terms; or which
   alternative to pursue. Since E197 it is not approved for real patient data; option B is the preferred candidate
   (2026-12-24), prepared offline; the cap in step 4 is for the owner's approval.
2. Whether backups may use a second Indian region.
3. The retention of logs (proposed 30 days) and of backups (deleted within the retention policy, M6.4).
