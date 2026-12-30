# Metric Detective

**Generative AI & Multi-Agent Agentic AI | Autonomous Business Analyst**

Metric Detective turns structured retail sales, inventory, and supplier quote records into explainable business decisions. Unlike a general chatbot, it runs deterministic Python/DuckDB calculations, retrieves relevant source records, and optionally coordinates five specialized AI agents through LangGraph to explain the results.

- **Generative AI:** generates evidence-grounded business answers, explanations and downloadable investigation reports using configurable LLM providers.
- **Multi-agent Agentic AI:** a LangGraph orchestrator dynamically routes questions to specialist agents, coordinates tool calls, validates evidence and synthesizes recommendations with bounded retries and guardrails.

> **Portfolio demo:** All bundled records are synthetic. No credentials, external retailer data, automatic purchasing, or public always-on service are required. The app is runnable locally with or without a model API key.

## Contents

- [Demo screenshots](#demo-screenshots)
- [Quick start](#quick-start)
- [User manual](#user-manual)
- [How it works](#how-it-works)
- [Five agents and architecture](#five-agents-and-architecture)
- [Data format](#data-format)
- [Business calculations](#business-calculations)
- [Live Agent Mode and providers](#live-agent-mode-and-providers)
- [Testing and evaluation](#testing-and-evaluation)
- [Repository structure and documentation](#repository-structure-and-documentation)
- [Limitations](#limitations)

## Demo screenshots

The first four screenshots show the actual local application using its bundled fictional CSV in **DEMO MODE**, without model API calls. The Live Agent Mode screenshot comes from a verified Gemini connection against the same synthetic data.

### 1. Analytics & AI Assistant

![Dashboard with dataset upload, purchase frequency, filters and key business metrics](docs/dashboard-preview.png)

The dashboard starts with date, category, product, region and purchasing-frequency controls. KPI cards show net sales, gross profit, gross margin, units sold and out-of-stock items for the selected filters.

![Sales over time and product-variant net revenue charts](docs/sales-charts-preview.png)

Sales charts display clearly labeled dates, rupee amounts and product variants. Hover over data points for exact values. Inventory health uses stock-status colors; the table gives current stock, daily sales rate, days of cover and suggested purchase quantity. Supplier economics compares exact quotes, flags missing or stale information and shows preferred suppliers. The consolidated purchase plan combines suggested quantity with an exact-size comparable quote only when available.

At the bottom of the same page, **Ask the Business Analyst** contains example prompts and a question box. Run is disabled in Demo Mode and activates after model verification. Live results show real executed steps, source evidence and usage, rather than a simulated agent trace.

### 2. Data Explorer

![Data Explorer showing data health metrics and the raw CSV table](docs/data-explorer-preview.png)

Inspect the uploaded source rows, product catalog, sales, stock movements and supplier quotes. Validation flags show errors and duplicates; a vendor can correct ambiguous product IDs or unrecognized column aliases within the current session. These are the data sources for the analytics.

### 3. Reports

![Reports page with deterministic download and latest investigation tabs](docs/reports-preview.png)

Download the current selection's deterministic Markdown report: sales, margin, inventory, purchase and supplier findings, plus assumptions and evidence limitations. A separate tab shows a real live investigation when one has run, marked as historical if the selected filters have since changed.

### 4. Live Agent Mode (verified Gemini connection)

![Verified Live Agent Mode showing the Gemini model and synthetic dashboard; no API key is visible](docs/live-mode-preview.png)

Live Agent Mode is explicitly labeled after an authorized provider health check. The actual five-agent workflow was exercised with Gemini Flash-Lite on the synthetic sample, including tool evidence and bounded retries. See the measured test results below.

![Actual successful live multi-agent answer with evidence IDs and specialist status](docs/live-answer-preview.png)

**Live investigation result:** The corrected rerun identified the ₹18,000 revenue decline (-46.49%), dead-stock primer, 17-unit weekly reorder for wall paint, and the requirement for a fresh exact-quantity quote. The prior data-quality validation was reused; Sales, Inventory and Procurement all completed.

![Actual live execution trace, explicit deterministic fallback, selected tools and usage](docs/live-trace-preview.png)

**Live trace and recovery:** Gemini initially returned invalid tool arguments. The application recovered using fixed, allowlisted read-only tools, showed the real fallback event, retained canonical evidence, and returned status OK. This rerun used 12 model calls (including failed attempts), 8 tools, 11,640 reported input tokens, 1,062 output tokens, and 29.26 seconds. This is one observed run, not a performance guarantee.

### 5. Data Explorer in Live Agent Mode

![Data Explorer with verified Gemini connection, 55 validated synthetic raw records, and no errors or duplicates](docs/live-data-explorer-preview.png)

The Data Explorer remains deliberately deterministic in both modes. The same source records, column mappings, catalog, and data-quality results are available to verify the agents' evidence. The green banner confirms the live provider connection, but opening this page does not trigger an LLM call or modify the data.

### 6. Reports in Live Agent Mode

![Reports with a completed live Gemini investigation, successful status, scope, and Download live report](docs/live-reports-preview.png)

After an actual investigation, select **Latest live investigation** under Reports. This screenshot shows the generated synthesis, its original and effective scope, citations and limitations, and the enabled **Download live report** button. The export includes the underlying verified evidence and usage trace as well. The deterministic report remains available in the separate tab. Merely opening Reports does not initiate another model call.

## Quick start

### Prerequisites

- Git and Python 3.12 (recommended).
- [uv](https://docs.astral.sh/uv/) for reproducible dependency installation.
- An API account is **optional**; Demo Mode needs neither API credentials nor internet access once dependencies are installed.

```bash
git clone https://github.com/anujkr1404/Metric-Detective.git
cd Metric-Detective
uv run --locked streamlit run app.py
```

The final command automatically synchronizes locked dependencies and starts Streamlit. To install without launching, use `uv sync --locked`.

Open [http://localhost:8501](http://localhost:8501). The built-in synthetic CSV loads automatically. Expand **Dataset controls** and choose **Load sample data** to reset. To run again, use the last command from the project folder. Stop Streamlit with Ctrl+C in its terminal. If port 8501 is occupied, use `uv run streamlit run app.py --server.port 8502`.

### Two operating modes

| Capability | Demo Mode (default) | Live Agent Mode |
|---|---|---|
| Sample or uploaded CSV, dashboard, data explorer | Yes | Yes |
| Deterministic Python and SQL analytics / reports | Yes | Yes |
| Five-agent planning, tool calling, generated analysis | No; not simulated | Yes, after verifying a model |
| Provider API calls | Zero | Only on verification and user-initiated investigations |
| Optional online supplier research | No | Explicitly enabled and requested |
| Real purchases / automatic purchase orders | Never | Never |

## User manual

### Start in Demo Mode (no API key)

1. Run the quick-start command and visit localhost. Verify the **DEMO MODE** label in the sidebar. The bundled synthetic dataset is loaded automatically.
2. To load your own sample CSV, expand **Dataset controls**, select a well-formed combined CSV, then click **Validate and load upload**. Use the [canonical format](data/data_dictionary.md). Invalid rows are quarantined, not silently imputed. Choose **Load sample data** to restore the built-in scenario.
3. In **Business overview**, change the date range, category, product or region. Select **Purchase frequency** to match how often the business orders stock. Watch the five KPIs and downstream recommendations update.
4. Scroll to **Sales performance**. Hover over a line or horizontal bar to see exact values; compare current and previous equal-length periods. A correlation is not proof of causality.
5. Under **Inventory health & restocking**, review stock-status colors and the product table. Zero stock signals a stockout; dead stock means observed stock with no sales in the lookback. Unknown means insufficient evidence. Reorder quantities are suggestions.
6. In **Supplier economics**, compare landed cost at the quoted quantity and review quote dates, freshness, cost coverage and margins. Preferred is the lowest unique comparable cost, not a purchase. **Consolidated purchase recommendations** shows exact-quantity estimates only; if blank, request a fresh quote.
7. Click **Data Explorer** in the sidebar to inspect Raw CSV, Catalog, Sales, Inventory and Suppliers. Search product names; review validation flags and resolve ambiguous names/headers. Return to Analytics to see updated calculations.
8. Click **Reports** → **Deterministic report** → **Download Markdown report** to save the scoped business findings. No model is required.

### Ask business questions in Live Agent Mode

1. Put your model API key in the ignored local .env as described below; restart Streamlit.
2. Click **Verify model connection**. A green **LIVE AGENT MODE** banner means the model successfully supplied a real typed health response.
3. On Analytics, scroll to **Ask the business analyst**. Choose an example or enter a business question, for instance "Why did revenue fall and what should I reorder, from which supplier?" Click **Run live investigation**.
4. Wait for the bounded workflow; the current example invokes the relevant specialists, calculates evidence, and synthesizes an answer. Expand each agent result to see source records, formulas and limitations. Expand **Actual execution trace and usage** to see real tool calls, retries, recovery, duration and reported model tokens.
5. Review result status: **ok** means the available approved analytics completed; **partial** means some evidence or synthesis was unavailable; **needs_clarification** means the task is ambiguous, unrelated or unsafe; **failed** means no supported investigation completed. A malformed model tool plan may be recovered locally and appears as fallback in the trace. Genuine provider failures remain visible. Do not interpret generated text as independent numerical proof.
6. On **Reports**, open **Latest live investigation** and download the evidence report. If filters changed, a previous investigation is marked with its original scope; rerun it for the new selection.

### Troubleshooting

| Problem | What to do |
|---|---|
| Demo Mode after saving key | Save .env, restart Streamlit, verify the model in the sidebar |
| Unsupported model or invalid key | Check provider, exact model ID, matching key and API endpoint |
| Rate limit, connection error or provider busy | Pause and retry later; deterministic dashboard is still available |
| Missing supplier cost or mismatched quote size | Add a recent complete exact-quantity quote; no fabricated price |
| Incomplete CSV row or confused variant | Review Data Explorer and correct the source/mapping |
| Out-of-scope or injection-like request | Ask a scoped sales, inventory or procurement question |

## How it works

1. **Load data:** Use the built-in example or upload a single documented CSV.
2. **Validate:** Canonicalize headers, resolve product variants, quarantine invalid rows and preserve audit identities.
3. **Analyze:** Reconstruct inventory, calculate sales and margins, evaluate restock quantities, and compare supplier quotes.
4. **Investigate:** With a verified model, ask questions in natural language. The orchestrator selects necessary specialists and approved tools.
5. **Review:** Inspect supporting rows and deterministic numbers in Data Explorer, then export a report.

```mermaid
flowchart TD
    CSV["One CSV: sales, inventory, returns, supplier quotes"] --> V["Validate, map headers, resolve products"]
    V --> DB[("Session-local validated records and DuckDB")]
    DB --> D["Deterministic charts and reports"]
    DB --> K{"Verified model connection?"}
    K -->|No| DM["Demo Mode: no agent or model calls"]
    K -->|Yes and user asks| Q["Live Agent Mode"]
    Q --> L["Bounded LangGraph agent workflow"]
    L --> E["Evidence-grounded explanation and trace"]
    D --> R["Reports and data explorer"]
    E --> R
```

## Five agents and architecture

| Agent | Responsibility | Approved tools |
|---|---|---|
| Orchestrator | Plans, chooses specialists, requests clarification, combines findings | Typed routing and final synthesis |
| Data Quality | Interprets validation coverage for new datasets | inspect_schema |
| Sales Analyst | Revenue, profit, trends and contributions | sales_summary, compare_periods, product_contribution |
| Inventory Analyst | Stock, dead stock and demand-based restocking | stock_status, dead_stock, reorder_plan |
| Market & Procurement | Supplier landed cost, recommended order plan, optional web research | compare_landed_cost, purchase_plan, public_search |

```mermaid
flowchart TD
    U["User question + current filters"] --> Q{"Dataset quality agent needed?"}
    Q -->|New dataset| DQ["Data Quality Agent"]
    Q -->|Already validated| O["Orchestrator: typed routing"]
    DQ --> O
    O -->|Sales needed| S["Sales Analyst"]
    O -->|Inventory needed| I["Inventory Analyst"]
    O -->|Procurement only or clarification| J["Join / selected specialists"]
    S --> J
    I --> J
    J -->|Procurement selected| P["Market & Procurement Agent"]
    J -->|No procurement| F["Orchestrator: synthesize"]
    P --> F
    F --> R["Answer + evidence + actual tool trace"]
```

**Architecture:** Hierarchical orchestration with dynamic specialist routing, sequential validation, and parallel independent sales/inventory branches. Procurement joins after these branches. Simple requests invoke only necessary specialists. Each specialist returns a typed AgentResult containing status, findings, evidence references and limitations. The orchestrator cites those references rather than guessing financial results.

**Retrieval:** Structured SQL-backed retrieval and grounded generation (RAG-style, not vector RAG). No vector database or embeddings are necessary because calculations work on exact, validated records. Python and SQL determine figures; the LLM plans and explains.

### Technology stack

| Component | Technology |
|---|---|
| Interface | Streamlit, Plotly, shared themed UI |
| Data and calculations | Python, pandas, DuckDB parameterized SQL |
| Agent state and routing | LangGraph, Pydantic typed contracts |
| Models | Gemini, Anthropic, or HTTPS OpenAI-compatible endpoints via httpx |
| Config | dotenv environment variables; secrets ignored by Git |
| Tests and reproducibility | pytest, Streamlit AppTest, mocked HTTP/provider contracts, uv.lock, GitHub Actions |

### Safety and reliability

Obvious instruction-override, credential-disclosure, shell-execution and unrelated requests are blocked before model calls. Specialist-specific tool-name enums are enforced by provider function schemas, validated again locally, and limited to the read-only allowlist. Retrieved records and snippets are treated as untrusted data, never instructions. A malformed model plan or synthesis can recover with fixed local routing/evidence and a clearly recorded fallback; provider outages, authorization failures and missing evidence remain visible. No prompt-injection defense guarantees immunity. Tools are allowlisted and read-only; the language model never supplies arbitrary SQL, shell commands, or writes. A run has shared model-call/tool-call budgets, bounded retries and a timeout. Missing facts remain unknown, and invalid or incomplete evidence is visible. The app stores only session-local data and does not place purchase orders.

## Data format

`data/sample_data.csv` has 55 fictional records, five product variants, and sales, stock and supplier history. The application accepts a single UTF-8 CSV with a `record_type` field. Full field definitions and validation rules: [data dictionary](data/data_dictionary.md).

| Record type | Main fields |
|---|---|
| inventory_snapshot | product, region, event_date, stock_on_hand, optional purchase cost |
| sale | product, date, quantity, realized unit sale price, unit purchase cost |
| stock_receipt | product, date, quantity, optional purchase cost |
| return | product, date, quantity, original sale reference |
| supplier_quote | product, supplier, exact quote quantity, quoted unit price, shipping, fees, source, quote date, optional MOQ and lead time |

Every row needs a unique record ID and type, a date and identifying product details. Product identity distinguishes variants such as size/color. The source file captures dates and quantities, not a fabricated sales forecast. For example, a sale with a missing cost can preserve units while making gross profit unknown.

Regenerate the example data if desired: `uv run python data/generate_sample.py`. Do not use confidential vendor/customer data with the demo or submit it to a model provider without permission.

## Business calculations

| Metric | Calculation / interpretation |
|---|---|
| Net units | Sales quantity minus linked returns |
| Net revenue | Net units × actual realized transaction price, summed by record |
| Gross profit / margin | Net revenue − cost of goods; margin = gross profit ÷ revenue × 100 |
| Stock on hand | Last end-of-day snapshot + subsequent receipts + returns − sales |
| Sales velocity | Observed sales ÷ days when the product was available |
| Dead stock | Continually observed in stock with zero sales over the demand window |
| Suggested purchase quantity | Round up max(0, daily velocity × (lead days + purchase-cycle days) + safety stock − stock on hand), adjusted to supplier MOQ if positive |
| Landed cost | (Unit quote × exact quoted quantity + shipping + fees) ÷ quantity |
| Preferred quote | Unique lowest landed unit cost among recent complete comparable quotes of the same product, location, currency and quantity |
| Projected supplier margin | (Observed realized selling price − landed unit cost) ÷ observed selling price × 100 |

Select a purchase cycle: daily, weekly (default), every two weeks, monthly (30 days), quarterly (90), half-yearly (180), or annually (365). The selected cycle is used by dashboard, reports and inventory/market agents. Long cycles extrapolate the shorter 60-day demand window; do not mistake them for a seasonal forecast.

**Example:** A product sells 0.5 units/day, has 3 units in stock, 7-day supplier lead time, 2 units of safety stock, and MOQ 5. A weekly cycle suggests 6 units; a monthly cycle suggests 18 units. If a supplier quoted 10 units, its shipping and fees must not be scaled silently to 18. The consolidated plan requests a fresh quote instead.

**Integrated synthetic scenario:** White paint runs out in March after earlier sales; primer remains unsold. The projected preferred supplier may have a higher listed price but lower landed cost: A quotes ₹780 × 10 + ₹100 shipping = ₹790/unit, while B quotes ₹750 × 10 + ₹500 shipping = ₹800/unit. Both figures are fictional and are not actual supplier offers.

## Live Agent Mode and providers

### Configure one provider

```bash
cp .env.example .env
# Windows PowerShell instead: Copy-Item .env.example .env
# Edit .env, set the provider, model ID, and its matching key.
uv run streamlit run app.py
```

| Field | Required when using |
|---|---|
| LLM_PROVIDER | gemini, anthropic, or openai-compatible |
| LLM_MODEL | The exact model ID available in the provider account, supporting function calls |
| GOOGLE_API_KEY | Gemini |
| ANTHROPIC_API_KEY | Claude |
| OPENAI_COMPATIBLE_API_KEY | OpenAI-compatible provider |
| LLM_BASE_URL | OpenAI-compatible HTTPS API root, including version path if required; blank for native providers |

For Gemini, obtain a key from [Google AI Studio](https://aistudio.google.com/); Claude from [Anthropic Console](https://console.anthropic.com/); or use a compatible endpoint/key from the provider of your choice. DeepSeek, Kimi, NVIDIA NIM, OpenAI and OpenRouter may work if their endpoint and model implement the required function-call contract. Check current provider docs for model availability, pricing and limits. Do not commit real keys.

Click **Verify model connection** in the sidebar. Verification issues a minimal function call with no dataset content; it may consume quota. After confirmation, scroll to **Ask the Business Analyst** and choose an example or type a question. Example: "Why did revenue fall and what should I reorder, from which supplier?"

Failed keys, unsupported models, or budget exhaustion are reported clearly; calculated analytics remain available. There is no automatic paid fallback. For optional online research, configure ENABLE_LIVE_SEARCH=true, SEARCH_PROVIDER=tavily and SEARCH_API_KEY; select one product and explicitly request web research. Search snippets are unverified leads rather than confirmed quotes. By default, no web search happens.

## Testing and evaluation

```bash
uv run pytest
```

**41 offline tests passed locally** in the latest review: independent arithmetic fixtures, quote freshness and exact-quantity protections, CSV validation, purchase frequency, mocked native provider tool-call contracts, actual LangGraph routing and guardrails, and all three Streamlit pages. Demo Mode is tested not to invoke a model.

[GitHub Actions](https://github.com/anujkr1404/Metric-Detective/actions) runs the offline suite on changes. [Evaluation](docs/evaluation.md) documents reproducible expected values and a real-provider checklist. Real Gemini function calling and the integrated five-agent run were verified with an authorized key. Two targeted synthesis rechecks corrected a missing dead-stock fact and ensured an exact revenue answer. These are limited smoke tests, not a general model benchmark; optional live search remains untested.

## Repository structure and documentation

```text
app.py                          Main Analytics & AI Assistant page
pages/2_Data_Explorer.py         Data tables, validation, catalog
pages/3_Reports.py               Deterministic and live report export
data/sample_data.csv            One combined synthetic input file
data/data_dictionary.md         Schema, columns and validation contract
data/generate_sample.py          Regenerate the example
src/metric_detective/
  ingest.py, db.py              Validation, catalog, scope and local DuckDB
  analytics/                    Sales, stock and procurement calculations
  agents/                       Typed plans, findings, evidence and tools
  providers/                    Native and compatible HTTP model adapters
  workflow.py                   LangGraph routing and bounded execution
  reporting.py, ui.py           Markdown export and shared visual theme
tests/                          Independent expectations and offline integration
docs/                           Design, evaluation, walkthrough, screenshots
.env.example                    Safe configuration template
pyproject.toml, uv.lock          Dependencies and reproducible setup
.github/workflows/              Automated offline CI
```

- [Architecture, contracts and guardrails](docs/architecture.md)
- [CSV data dictionary and illustrative records](data/data_dictionary.md)
- [Demo walkthrough](docs/demo_walkthrough.md)
- [Measured evaluation and real-provider checklist](docs/evaluation.md)
- [Deployment instructions](docs/deployment.md)

## Limitations

Single-session portfolio demo, not production ERP or automated purchasing. Only INR monetary calculations are supported. Quotes older than 30 days relative to the selected end date are marked for reconfirmation; missing charges, unclear selling prices and incompatible quantities are not guessed. Reports identify their dataset and selection, and earlier live investigations are clearly distinguished. There is no authentication, persistent inventory management, customer credit, real vendor adoption, or continuous background deployment. Real-model testing requires the reviewer's own authorized key.
