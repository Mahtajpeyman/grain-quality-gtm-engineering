# HubSpot read-only connection — live verification

**Verification date:** 2026-12-17. **Runtime:** self-hosted n8n 2.50.15, locally executed.

The companion workflow, `HubSpot_Readonly_n8n.json`, demonstrates a cloud CRM connection through an n8n HTTP Request node and a least-privilege HubSpot Service Key (`crm.objects.companies.read`). The key was configured in the private n8n credential store. No credential references or values are included in this public workflow export.

| Check | Result |
|---|---|
| Direct authenticated REST request | HTTP 200 |
| Execution through native n8n | Passed |
| Company record retrieval | Non-empty response |
| Distinct record validation | Passed |
| CRM writes | 0 |
| External paid services purchased | 0 |

## Reproduction

Import the workflow into a self-hosted n8n instance. Configure a **Header Auth** credential privately: header name `Authorization`, value `Bearer YOUR_SERVICE_KEY`. Assign that credential to `Read company page`. Execute manually. The workflow retrieves up to 100 company IDs on the first page and emits aggregate validation only; the `morePages` flag indicates whether another page exists. It does not collect contacts or deals, send messages, modify CRM records, or perform a scheduled or production-wide sync. The workflow is intentionally inactive and execution data saving is disabled.

No company names, record identifiers, account identifiers, API key, or private response payloads are published. Clay's separate authenticated integration has not yet been verified. This is connection proof, not a claim of full two-way automation or continuous hosting.
