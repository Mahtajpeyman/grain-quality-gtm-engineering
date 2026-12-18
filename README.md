# Industrial B2B GTM Engine

**An evidence-driven revenue operations portfolio for industrial machine vision.**

[![CI](https://github.com/Mahtajpeyman/grain-quality-gtm-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/Mahtajpeyman/grain-quality-gtm-engineering/actions/workflows/ci.yml)

[Case study](V2_CASE_STUDY.md) · **[Open interactive live demo](https://mahtajpeyman.github.io/grain-quality-gtm-engineering/)** · [Static benchmark HTML](DEMO_DASHBOARD.html) · [Test evidence](V2_TEST_RESULTS.txt) · [HubSpot integration evidence](HUBSPOT_CONNECTION_TEST.md)

## Business problem

Industrial AI teams need to identify the right manufacturing accounts, evaluate buying signals and prepare discovery without wasting sales capacity or corrupting CRM data. This portfolio models a grain-quality inspection venture's workflow with fictional accounts only; it is not the venture's actual commercial dataset or production system.

## What the system does

```mermaid
flowchart LR
 A[Account discovery fixture] --> B[Enrichment + evidence]
 B --> C[Fit scoring and research]
 C --> D[(SQLite CRM upsert)]
 D --> E[Human review queue]
 E --> F[Simulated reply triage]
 F --> G[Pipeline analytics]
 N[n8n webhook template] --> D
```

| Demonstrated | Measured synthetic run |
|---|---:|
| Intake events processed | 12 |
| Unique fictional accounts | 10 |
| Tier A / B | 5 / 5 |
| Duplicate event replay / account update | 1 / 1 |
| Automated v2 tests | 11 passing |
| Live campaign sends / CRM writes | 0 / 0 |

## Execution status

- **Verified locally:** authenticated API, event replay protection, account upsert, score ranges, draft review, suppression, reporting and eleven automated v2 tests.
- **Verified separately in v1:** read-only HubSpot connection, Clay prospecting activity, and native n8n webhook workflow execution.
- **Explicitly simulated:** Sales Navigator-style input, Clay-style enrichment, campaign replies, CRM write/export preview, and Lemlist-style draft handoff. No external send or write.
- **Optional:** Claude research adapter; structured response contract tested with a mock, not live API billing. The default demo uses offline research templates.

## Run and inspect

```bash
python test_engine.py
python test_gtm_v2.py
python gtm_v2.py demo --db demo_v2.db --out demo_output
```

Open `demo_output/demo_dashboard.html`. A new database path is required for every demo run. Python 3.10+; no paid services or pip requirements for the default demo.

| Inspect | File |
|---|---|
| Architecture, trade-offs and limits | [V2_CASE_STUDY.md](V2_CASE_STUDY.md) |
| Actual local benchmark and counts | [DEMO_METRICS.json](DEMO_METRICS.json) |
| CRM mapping and review exports | [CRM_UPSERT_PREVIEW.csv](CRM_UPSERT_PREVIEW.csv), [CAMPAIGN_DRAFTS_PREVIEW.csv](CAMPAIGN_DRAFTS_PREVIEW.csv) |
| Workflow import | [n8n_v2_intake.json](n8n_v2_intake.json) |
| Implementation and tests | [gtm_v2.py](gtm_v2.py), [test_gtm_v2.py](test_gtm_v2.py) |

All public data is synthetic. No actual customer names, contacts, CRM IDs, credentials, agreements or commercial figures are published. AI-assisted implementation; decisions and validation evidence are inspectable.

<details>
<summary>Original v1 architecture, runtime evidence and reproduction guide (preserved)</summary>

## Architecture

```mermaid
flowchart LR
 A[Public prospect research] --> B[Evidence review / AI-assisted enrichment]
 B --> C[Webhook intake]
 C --> D[Validation + idempotency]
 D --> E[(SQLite CRM)]
 E --> F[Fit score + discovery stage]
 F --> G[Draft approval queue]
 H[HubSpot and Clay] -. Separate live connector workflow .-> B
 N[n8n workflow template] -. Optional orchestration .-> C
```

Dotted paths distinguish the separate SaaS work and the orchestration path. The n8n webhook-to-local-CRM path was executed successfully on n8n 2.50.15; no continuously running SaaS synchronization is claimed. See [Case study](CASE_STUDY.md) and [test results](TEST_RESULTS.txt).

## Run locally

Requires Python 3.10+; no paid services and no dependencies from pip.

```bash
python test_engine.py
export GTM_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python engine.py --seed
```

The service listens on localhost:8765. In another terminal, set the same token privately, then:

```bash
curl -H "Authorization: Bearer $GTM_TOKEN" http://127.0.0.1:8765/api/metrics
```

To test an event, use the same token in that terminal:
```bash
python -c 'import json; print(json.dumps({"event_id":"demo-1","lead":json.load(open("leads.json"))[0]}))' > /tmp/gtm-demo-event.json
curl -X POST -H "Authorization: Bearer $GTM_TOKEN" -H "Content-Type: application/json" --data @/tmp/gtm-demo-event.json http://127.0.0.1:8765/webhook/leads
```

## Design and engineering

- Lead schema validation, bearer authentication, event replay protection, transactional persistence and normalized company/crop deduplication.
- Evidence-weighted fit score range and coverage: 35% crop match, 25% intake, 25% quality, 15% scale (illustrative, not predicted purchase probability).
- Research, qualification, discovery, pilot review and closure; a crop-specific example gate.
- Human review of generated drafts: **no email sending**.
- Native n8n workflow tested on a local n8n 2.50.15 runtime. Actual HTTP authorization, webhook, CRM persistence and replay tests passed. No tokens or actual lead data are included. See [runtime evidence](N8N_TEST_RESULTS.txt).
- Prototype security: single local token, no TLS, no production deployment. Never expose as-is to the public internet.

## Privacy boundary

No actual customer names, contacts, emails, CRM identifiers, private company URLs, credentials, agreements, pilot results, internal economics, device design, optical specifications, or proprietary machine-vision implementation are included. This project publishes a generic GTM reference architecture, not the underlying venture technology.

AI assistance was used for implementation and development. Separate live HubSpot and Clay operations are documented at an aggregate level; do not infer a production automated connection or independent manual coding experience.

## Reproduce the n8n workflow

Import n8n_intake.json into a self-hosted n8n instance. Configure one local Header Auth credential using Authorization: Bearer [your randomly generated GTM_TOKEN], assign it to both the webhook and the outgoing HTTP request, and publish the workflow. Start engine.py on localhost:8765; when n8n is in a separate container, change its target URL to the reachable engine host. Start n8n on localhost:5678. With GTM_TOKEN set in the test terminal, run python test_n8n_runtime.py from the repository folder. The test expects an initially empty demo database and uses only synthetic data.

</details>
