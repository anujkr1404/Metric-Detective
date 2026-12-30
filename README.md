# Metric Detective
**Autonomous Business Analyst · Agentic AI · Multi-Agent Systems · Generative AI**

An evidence-grounded Streamlit application for investigating the sales, profitability, inventory and supplier economics of a small business. It combines deterministic SQL/Python tools with a five-agent LangGraph workflow, rather than asking an LLM to guess at financial numbers.

> **Portfolio demonstration:** The bundled data, retailer, products and supplier quotes are fictional. No real purchase, account, customer, stock write or continuous deployment is performed.

## Dashboard preview

![Metric Detective dashboard in Demo Mode with synthetic data](docs/dashboard-preview.png)

![Sales trend and product variant chart using synthetic data](docs/sales-charts-preview.png)

## Quick start (no API key or hosting required)

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Git.

```bash
git clone https://github.com/anujkr1404/Metric-Detective.git
cd Metric-Detective
uv sync --locked
uv run streamlit run app.py
```

Visit [http://localhost:8501](http://localhost:8501). The app loads the bundled synthetic CSV automatically; expand **Dataset controls** and use **Load sample data** to reset. It starts in **DEMO MODE** without credentials. All dashboard figures, reports and recommendations are computed locally. The AI question box is gated and no agent trace is invented.

Choose **Purchase frequency** (daily through annually) on Analytics to calculate reorder quantities for your purchasing cycle. The report and live Inventory Agent use the same setting. Longer cycles extrapolate short historical demand and are clearly flagged.

### Unlock Live Agent Mode (optional)

```bash
cp .env.example .env
# Open .env and fill ONE provider's credentials.
uv run streamlit run app.py
```

Verify model connection in the sidebar. This submits a minimal function-call health check without data, which may consume quota. Once verified, use a question in Analytics & AI Assistant. All investigators use the same model adapter. The provider must support tool/function calls and the selected model; merely supplying a key is not proof of compatibility.

| Provider | LLM_PROVIDER | Model/key |
|---|---|---|
| Google Gemini | gemini | Set a supported Gemini model ID in LLM_MODEL, GOOGLE_API_KEY |
| Anthropic Claude | anthropic | Set supported Claude model ID, ANTHROPIC_API_KEY |
| OpenAI-compatible | openai-compatible | Set LLM_MODEL, OPENAI_COMPATIBLE_API_KEY, and trusted HTTPS LLM_BASE_URL (e.g. the provider's API root ending in /v1 where required) |

The generic compatible adapter may work with OpenAI, DeepSeek, Kimi/Moonshot, NVIDIA NIM or OpenRouter if their particular endpoint and model implement the required function calls. Offline wire-contract tests exist for all three native/generic adapters; this release does not claim live compatibility or free-tier eligibility without a credentialed smoke test. Consult your provider's current pricing and quotas. **Never commit or share your API key.** Native providers use their official endpoints; generic endpoints must be explicitly configured.

Optional public supplier research: set ENABLE_LIVE_SEARCH=true, SEARCH_PROVIDER=tavily, SEARCH_API_KEY to your authorized key; select one product and explicitly ask for online research. Search results are unverified leads with URLs/date, not comparable quotes. The default workflow uses only fictional local quotes. Network costs depend on your provider.

## What it does

| Page | Functionality |
|---|---|
| Analytics & AI Assistant | Sample/upload, date/category/product/region filters, purchase-frequency selector, revenue trend, product contributions, stock health, reorder and supplier comparison, question box, real agent trace |
| Data Explorer | Raw and normalized tables, searchable product catalog, canonical header mapping, ambiguity resolution, validation warnings and references |
| Reports | Deterministic and live evidence reports; downloadable Markdown |

**Five agents:** Orchestrator, Data Quality, Sales, Inventory, Market & Procurement. Validation is sequential, independent sales/inventory tasks can execute concurrently, procurement runs after their join, and the orchestrator synthesizes validated specialist results. Simple questions select just the appropriate specialist. The graph is bounded by shared call, tool, retry and timeout limits.

The model selects an allowlisted tool plan via native function calls, and the application executes the typed Python/DuckDB tools. Structured records and source row IDs ground generated interpretation (**SQL-backed retrieval / RAG-style**, not vector RAG). Deterministic results are authoritative; generated prose is labeled and never treated as numeric ground truth.

## Scenario to try

The fictional retailer begins with five product variants. Popular white wall paint sells out in March; a primer remains continuously stocked but unsold. Compare equal-length recent vs prior periods, ask a question about revenue and restocking, examine the supplier quotes, verify the source rows, and download a report. Supplier A's paint has a higher listed unit quote than B but lower landed cost once delivery is included.

## Testing

```bash
uv run pytest
```

Tests are offline and never spend API credits. See [measured evaluation](docs/evaluation.md). The no-key app and HTTP adapter contracts are tested; live model semantic accuracy has not been measured because no authorized real credential was supplied. To evaluate a real provider, follow the documented checklist in the evaluation file.

## Architecture and docs

- [Architecture, contract and guardrails](docs/architecture.md)
- [CSV data dictionary](data/data_dictionary.md)
- [Demo walkthrough](docs/demo_walkthrough.md)
- [Measured evaluation and live test checklist](docs/evaluation.md)
- [Deployment guide](docs/deployment.md)

```text
app.py                       Analytics & AI Assistant
pages/                       Data Explorer and Reports
data/                        Single reproducible CSV and dictionary
src/metric_detective/
  ingest.py, db.py            Validation, catalog, session-local DuckDB
  analytics/                  Deterministic read-only business computations
  agents/                     Typed plans, findings and evidence; tool allowlist
  providers/                  Native and compatible model HTTP adapters
  workflow.py                LangGraph routing and execution budgets
  reporting.py, ui.py         Export and shared UI
tests/                       Independent fixtures, contract tests and app smoke tests
docs/                        Design, evaluation, walkthrough and deployment
```

## Limitations

Single-session synthetic demo only. No authentication, customer credit or real inventory writes. Only INR monetary totals are supported. Inventory recommendations rely on verified historical stock, lead time and explicit assumptions; they are not guarantees. Missing costs and incomplete quotes remain unknown. The app never places orders. It does not claim actual vendor adoption, monetary savings or verified LLM accuracy.
