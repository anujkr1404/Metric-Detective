# Architecture

## System overview

```mermaid
flowchart TD
    A[Streamlit: upload or built-in CSV] --> B[Deterministic validator and catalog]
    B --> C[(Session-local DuckDB and validated data)]
    C --> D[Charts and deterministic report]
    C --> E{Verified model?}
    E -->|No| D
    E -->|Yes, user question| Q[Data Quality when dataset changes]
    Q --> O[Orchestrator: typed routing plan]
    O -->|Sales scope| S[Sales agent + SQL tools]
    O -->|Stock scope| I[Inventory agent + Python tools]
    O -->|Procurement only or clarification| J[Join]
    S --> J
    I --> J
    J -->|When selected| P[Procurement agent + quote tools]
    J -->|Otherwise| F[Orchestrator synthesis]
    P --> F
    F --> R[Answer, evidence, executed trace, Markdown]
```

`workflow.py` builds a typed LangGraph StateGraph with conditional branches. Sales and inventory branches execute in the same superstep when selected; graph joins before procurement, and procurement gets the same validated dataset and scoped sales-price comparator. Quality validation is deterministic on upload; its live specialist interprets validation facts once per dataset. Orchestration planning, specialist tool selection/interpretation and final synthesis use real provider function-call responses. No agent runs in DEMO MODE. Health verification is explicit and performed without dataset content.

## Agent contract and evidentiary retrieval

Each `AgentResult` contains agent name, version, task ID, scope, status (ok/partial/needs_clarification/failed), canonical findings, evidence, optional recommendations, limitations and an error code. Each evidence reference identifies the tool, scope, dataset version, formula, actual result, source row count and up to 100 record IDs. Large record lists are bounded, reproducible with version and scope. Model explanation is separate from canonical findings; it must cite valid evidence IDs, but claim-level semantic correctness still needs real-model evaluation.

Tools are fixed in code, parameterized DuckDB templates and typed deterministic calculations. Models may select known tools only, never submit SQL, shell commands or writes. The native provider schema restricts each specialist's allowed tool names; Pydantic and the executor allowlist revalidate. Deterministic input guards reject recognizable injection/credential requests and unrelated requests before any model call. The guards are defense in depth and do not claim universal prompt-injection immunity. Malformed model tool selection can recover using the specialist's fixed read-only local tools; malformed routing or synthesis can recover using the current scope and canonical evidence. Every fallback is recorded in the trace. No implicit web search or paid provider fallback. The model sees bounded results and catalogs rather than unrestricted file access. Uploaded cells are untrusted data. Branches never alter source records. Session upload replacement clears previous incompatible results. Saved live reports identify original filters and effective investigation scope; changed filters are labeled. Structured output is validated, repeated tool calls deduplicated, and status/error and timing are recorded in actual execution trace. No hidden reasoning traces.

## Analytics

- Sales: realized price × net units after linked returns; historical cost, gross profit and gross margin; incomplete coverage abstains from incorrect totals. Equal-length previous period with dataset coverage checks, by-product/region contributions; temporal stockout correlation is not proof of causality.
- Stock: last known snapshot anchor plus strictly subsequent movements; end-of-day inclusive; negative reconstruction unknown. Configured 60-day lookback (tool supports 1–365); in-stock velocity; days of cover; dead stock requires continuous observed availability and zero sales.
- Reorder: expected demand = in-stock daily velocity × (supplier lead days + selected purchase-cycle days (weekly 7 by default)); max(0, ceil(expected + 2 safety − on-hand)), then MOQ. Cycles longer than 60 days extrapolate from shorter history and are illustrative, not seasonal forecasts. Zero-demand dead stock gets zero; not enough known history/lead gets no numeric recommendation. On hand used as inventory position because inbound/reserved fields absent. Unit quantities represent sellable packs. Historical acquisition cost is a valuation proxy, not full FIFO accounting.
- Procurement: exact quantity/variant/region/currency; landed cost = (quoted unit price × quantity + shipping + fees) / qty. Historical realized comparable selling price yields projected gross margin (estimate). MOQ and delivery included. Missing shipping/tax, stale quotes (>30 days relative to the selected end date), and below-MOQ quotes prevent ranking. The purchase plan joins the selected-cycle reorder proposal with a recent comparable exact-size quote; no automatic scaling exact quote to another order size or purchases. If recommended reorder differs from quote quantity, request new quote.

## Provider configuration and safety

Gemini + Anthropic native official APIs or custom HTTPS OpenAI-compatible endpoint. Function tool `submit_result` returns a bounded Pydantic response. Native base URL cannot be overridden. No key is logged; .env and secrets ignored by Git. Default 12 model calls, 20 tools, 1 retry per failed call, 90s run deadline; shared atomic counters across parallel branches. Authentication/config failures stop the failing path; transient errors retry once if budget/time remains, late results ignored. Timeouts are per HTTP call, remaining deadline checked before/after calls; no claim of killing noninterruptible underlying local computation. On provider error UI retains verified deterministic analytics and exposes failure.

Optional Tavily search explicitly enabled and explicitly requested for one product. Returned snippets are leads, not financial truth. Default no web search. Raw live provider prompts may include selected synthetic fields and metrics. Do not submit private data; review provider privacy/usage policies.

## Storage and scope

One combined CSV parsed to validated session state; DuckDB in memory for SQL aggregation, no persistent database. Data Explorer exposes normalized records and validates corrections. No cloud, sign-in, production stock mutation, voice capture, credit ledger, real ordering or continuous scheduling. Optional reports are user-initiated downloads. No claim of operation at production scale; historical stock reconstruction is bounded to 3,660 days.
