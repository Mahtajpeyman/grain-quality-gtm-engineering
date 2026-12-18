# Industrial AI | End-to-end B2B GTM reference workflow (v2)

**Problem:** A small industrial AI venture needs to prioritize manufacturing accounts, validate whether a use case merits discovery, and prepare evidence-grounded outreach without creating duplicate CRM records or exposing confidential commercial data.

**Scope:** A reproducible, local reference implementation using fictional data. It complements—not replaces—the earlier validated webhook-to-SQLite workflow and separate live, read-only HubSpot connection. This is not a production deployment or a claim of campaign performance.

## Workflow

```mermaid
flowchart LR
 A[Sales Navigator-style synthetic account fixture] --> B[Clay-style synthetic enrichment]
 B --> C[Evidence and fit scoring]
 C --> D[Local CRM upsert by domain]
 D --> E{Tier A?}
 E -->|Yes| F[Draft generation and review]
 E -->|No| G[Discovery / research queue]
 F --> H[Simulated reply classification]
 H --> I[Reporting and suppression]
 J[n8n authenticated webhook template] --> D
 K[Optional Claude API research] --> C
```

| Capability | Evidence / status |
|---|---|
| Account discovery | Synthetic export-style fixtures; no Sales Navigator account connected |
| Clay enrichment | Synthetic source labels and enrichment fixtures; v1 separate Clay activity documented |
| ICP prioritisation | Deterministic evidence-weighted score range, unknown evidence preserved; tested |
| CRM upsert | Real local SQLite transactional upsert by normalised fictional domain; no live HubSpot writes |
| HubSpot | Separate v1 authenticated read-only n8n workflow; v2 CSV is a mapping preview, not live sync |
| Research agent | Offline template by default; optional Claude Messages adapter with strict response validation; mocked transport test, not a live paid API test |
| Outreach | Tier-A draft queue, human review and suppression rules; CSV preview only, no Lemlist connection or sending |
| Reply triage | Rule-based classification of explicitly simulated replies; not a trained classification model |
| n8n | v2 importable template, HTTP endpoint tested locally; template has not been executed in n8n for v2 |
| Reporting | Self-contained HTML dashboard and JSON/CSV outputs generated from local demo database |

## Run the demo

Python 3.10+; no pip packages or API accounts required. Run from repository root.

```bash
python test_engine.py
python test_gtm_v2.py
python gtm_v2.py demo --db demo_v2.db --out demo_output
```

Use a new database path on each run; the CLI refuses to overwrite an existing DB. Open `demo_output/demo_dashboard.html` in a browser. The demo also exports a CRM upsert mapping and campaign-review CSV. Do not import them into real outreach systems. The committed sample dashboard and JSON metrics are snapshots from a successful run.

## Optional Claude research adapter

Only use a deliberately configured API account and model with billing permission. The optional CLI sends a **synthetic fixture only** to the Claude Messages API. It does not send emails or write CRM records. No API credentials are stored in the repository. Output must be inspected by a human; prompt and evidence are in `gtm_v2.py`. The default path is a deterministic offline template, not an LLM.

```bash
# Set ANTHROPIC_API_KEY privately and ANTHROPIC_MODEL to a supported model.
python gtm_v2.py research --provider claude --index 0
```

## n8n workflow template

Start the local service with `GTM_TOKEN` set privately: `python gtm_v2.py serve --db v2.db`. Import `n8n_v2_intake.json`, configure Header Auth for the incoming and outgoing request, and use the correct service address if n8n runs in a separate container. Send synthetic JSON `{ "event_id": "demo-1", "account": ... }` using the output of `source_accounts()`. `GET /api/metrics` is authenticated. The HTTP tests verify authorization, replay and record persistence; no v2 n8n runtime test is claimed. Never expose this local HTTP reference service publicly.

## Measured demonstration

The committed sample run processed 12 intake events: 10 newly created fictional accounts, one update, and one replay. Five accounts reached tier A and five tier B. Five drafts were created; two fictional replies were simulated. See `DEMO_METRICS.json` for actual local timing and audit counts, `V2_TEST_RESULTS.txt` for the eleven passing tests. Timing varies by environment and does not establish production throughput or saved staff hours.

## Production gaps / next iteration

- Add authorised sandbox CRM write and association tests; reconcile source IDs and field mappings before any live sync.
- Connect a permitted enrichment export and measure missing fields, accuracy and cost per account; avoid scraping or unapproved data sources.
- Add authorised campaign sandbox, verified reply webhooks, opt-out enforcement, delivery observability and retry/backoff; do not activate real outreach by default.
- Add real-world evidence validation, access controls, TLS, secure secret storage, monitoring, rate limits and data-retention controls.
- Benchmark manual versus automated work only with comparable measured runs; never present synthetic replies as conversion or revenue.

AI-assisted implementation and documentation; decision logic, tests and trade-offs are inspectable.
