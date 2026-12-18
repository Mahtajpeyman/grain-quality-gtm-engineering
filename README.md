# AI-assisted GTM Engineering | Grain Quality Control

A public, privacy-preserving reference project for machine-vision venture development. This repository demonstrates account-based market discovery for wheat, rice and maize inspection; it does not disclose the venture's actual customer list, technical design, deal status or private data.

**Public demo data is synthetic.** The source code is an AI-assisted reference implementation, not a production CRM. All company names, URLs, hypotheses and account scores in the fixtures are fictional.

## Version 2 — Industrial B2B GTM engine

The new local demo extends the original proof of concept with account upserts, tier-based routing, research output validation, a human-review queue, simulated reply classification, and an interactive pipeline dashboard. The original implementation and evidence remain below.

- [V2 case study and reproducibility guide](V2_CASE_STUDY.md)
- [V2 test results](V2_TEST_RESULTS.txt) · [Measured demo metrics](DEMO_METRICS.json)
- [Dashboard HTML](DEMO_DASHBOARD.html) (download and open locally) · [CRM preview](CRM_UPSERT_PREVIEW.csv) · [Campaign drafts preview](CAMPAIGN_DRAFTS_PREVIEW.csv)
- [n8n v2 template](n8n_v2_intake.json) · [Verified v1 HubSpot read-only connection](HUBSPOT_CONNECTION_TEST.md)

```bash
python test_gtm_v2.py
python gtm_v2.py demo --db demo_v2.db --out demo_output
```

**Implementation boundary:** no live campaign, Sales Navigator, Clay-to-HubSpot write sync, or live Claude API call is claimed. The optional Claude adapter was tested with an injected mock transport. The local demo uses synthetic fixtures and offline research by default. No actual customer data or credentials are included.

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
