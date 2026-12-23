# Deployment strategy (P6)

> A proposal for the owner's decision, 2026-12-23 (decision E193). Nothing has been provisioned, exposed or paid for.
> Costs are list-price estimates in US dollars, to be replaced by quotes before any purchase. No paid infrastructure,
> public exposure or real patient consultation without the owner's explicit approval.

## The components to deploy

| Component | Today (local) | What it needs |
|---|---|---|
| Web app | Vite dev server, port 5173 | A static build behind HTTPS (no server code) |
| Assessment service | uvicorn, port 8000 | A container, 1 – 2 vCPU, 2 – 4 GB, the serving bundle and classifier file mounted read-only |
| MCP server | port 8100 | A container, small; only if AI-assistant access is part of the pilot |
| PostgreSQL 16 | Docker, port 5440 | Managed database with daily backups and point-in-time recovery; row-level security as today |
| Cassandra 5 | Docker, port 9043, one node | One node for staging; three nodes (or a managed Cassandra-compatible service) for the pilot, with the backup scripts of step C |
| Zitadel | Docker, port 8085 | A container with its own database on the same PostgreSQL |
| Secrets | `.env` on this machine | A secret manager: Anthropic key, session encryption key (today the development key is in use), database and Zitadel credentials |
| Anthropic API | from this machine | The same account; data handling terms recorded (`LLM_DATA_TERMS_RECORD`) |

## The six stages

| Stage | Purpose | Who reaches it | Data | Exit criterion |
|---|---|---|---|---|
| 1. Local development | Build and test | The developer | Invented only | Every suite passes; walkthrough repeats |
| 2. Private staging | The same build as the pilot, on cloud infrastructure | The owner and the team, behind a private network or an allow-list | Invented only | Images (M0.10) and monitoring (M0.9) work; restore drills pass; threat model (M6.6) has no open high finding |
| 3. Internal testing with synthetic cases | Product quality | The team | Invented cases, a written case set | Readiness dashboard measured: question quality, urgency on the case set, latency under load (M6.5) |
| 4. Independent clinical and safety evaluation | Clinical safety | A qualified clinician, with the external case set | The held-out cases (M6.2, M6.3) | The clinician's review of the urgency rules and behaviour returned and acted on (P3) |
| 5. Controlled pilot | Real use, bounded | Authorised users only (invited accounts), adults in India, English | Real, under the consent and retention terms | The owner's recorded go-live decision (M6.7); incident and rollback plan rehearsed |
| 6. Production readiness assessment | Decide on wider use | — | Pilot results | Regulatory position for India (M6.1), clinical sign-off, cost and reliability within budget |

## Architecture per stage

- **Staging and internal testing (stages 2, 3).** One virtual machine (4 vCPU, 16 GB) running every component in
  containers from the existing `infra/docker-compose.yml`, plus HTTPS through a reverse proxy, reachable only through a
  private network or an IP allow-list. Cheapest way to run the exact pilot build; one machine is a single point of
  failure, acceptable for staging.
- **Pilot (stage 5).** Containers for the web app, service, Zitadel and the MCP server on a managed container platform
  with at least two instances of the service; managed PostgreSQL with backups and recovery; Cassandra on three nodes or a
  managed Cassandra-compatible service; a secret manager; logs, metrics and alerts (M0.9); one region in India for data
  residency (the owner to confirm the requirement, M6.1 and M6.4).

## Environment configuration

| Setting | Local | Staging | Pilot |
|---|---|---|---|
| `CLINICAL_MODE_ENABLED` | true for the walkthrough | true, synthetic users | true only after M6.7 |
| `AUTH_MODE` | jwt (local Zitadel) | jwt | jwt |
| Accounts | self sign-up | invited only | invited only (self sign-up off) |
| `SESSION_ENCRYPTION_KEY` | development key | from the secret manager | from the secret manager, rotated |
| `LLM_PROVIDER`, model | anthropic, Opus 5.5 | same | same, with a spending limit on the account |
| Retention | 30 days | 30 days | 30 days, deletion including backups (M6.4) |
| Logs | console | redacted, kept 30 days | redacted, kept 30 days; no health data in logs or tracing |
| Exposure | this machine | private network or allow-list | HTTPS, authorised users; no public listing |

## Estimated monthly cost

| Item | Staging (stages 2 – 3) | Pilot (stage 5) | Basis |
|---|---|---|---|
| Compute | $100 – 200 (one 4 vCPU / 16 GB machine) | $150 – 400 (containers, two service instances, Zitadel, MCP) | list prices of common cloud providers, India region |
| PostgreSQL | included in the machine | $60 – 200 (managed, small, backups) | as above |
| Cassandra | included in the machine | $300 – 700 (three nodes) or a managed service by use | as above |
| Storage, backups, transfer | $10 – 30 | $30 – 100 | as above |
| Monitoring, logs, alerting | $0 – 30 | $30 – 150 | as above |
| Secrets, domain, certificates | $0 – 10 | $5 – 20 | as above |
| **Infrastructure total** | **about $110 – 270** | **about $575 – 1,570** | estimates, not quotes |
| Anthropic (see the readiness dashboard) | $10 – 50 (testing) | $35 for 100, $150 – 250 for 1,000, $550 – 750 for 10,000 consultations | measured prices (E164) |

## Decisions for the owner

1. The cloud provider and region (data residency in India, M6.1 and M6.4).
2. Approval to provision staging (stage 2) at the estimated cost.
3. Whether the MCP server is part of the pilot.
4. Invited accounts only for the pilot, and who may invite.
5. A spending limit on the Anthropic account.
