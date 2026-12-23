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
   - use Claude through a cloud provider's service available in an Indian region, if available for the models needed
     (to be verified; it would change the provider settings, not the product's design);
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

## Decisions for the owner

1. Whether processing message text by Anthropic outside India is acceptable for the pilot, and on which terms; or which
   alternative to pursue.
2. Whether backups may use a second Indian region.
3. The retention of logs (proposed 30 days) and of backups (deleted within the retention policy, M6.4).
