# Evaluation

## Offline results (2026-12-30)

Environment: macOS Apple Silicon, CPython 3.12.15, locked dependencies. Command: `uv run pytest`.

**41 passed / 41 offline tests** (latest local regression run; original 26-test run completed in 1.90 s). These are deterministic and mocked HTTP/model tests, not measured live LLM quality or latency.

| Category | Verification |
|---|---|
| Ingestion | Valid combined example, conflicting/identical duplicate IDs, variants and aliases, bad quantities, unmatched/excess returns, size/header limits |
| Independent arithmetic | Four net units, ₹4,800 revenue, ₹3,200 COGS, ₹1,600 profit, 33.33% margin; stock 10; no double discount |
| Revenue drop | ₹1,000 → ₹400, -60%, product contribution -₹600 |
| Dead stock | 12 units × ₹250 = ₹3,000, observed 60 days with zero sales |
| Reorder | 0.5/day × (7+7) + 2 − 3 = 6 units (MOQ 5) |
| Purchase frequency | Daily, weekly, monthly, quarterly and annual quantities tested; current selection retained in scope and evidence |
| Quote integrity | Stale quote excluded from preference, exact order size required for landed-cost estimate |
| Procurement | ₹790 vs ₹800 landed per unit (exact 10 units); A wins; incomplete currency/quantity does not rank |
| Integrated sample | 55 valid, no issues; 127 units; net revenue ₹92,160; profit ₹24,780; white paint out-of-stock; primer dead stock |
| Actual LangGraph with fake model | Simple route: 4 model calls / 1 deterministic tool; complex route including Data Quality: 9 model calls / 4 tools and procurement follows join |
| Safety | No-key rejection, auth failure, budget and repeated tool guard |
| Provider adapters | Gemini, Claude and OpenAI-compatible native tool argument wire contracts via HTTP mock |
| Streamlit | Three real entrypoint scripts run via AppTest in Demo Mode; external model invocation explicitly fails the test |

These test metrics are not real provider-call performance. The offline suite uses no real provider credential or search API. No general numeric model correctness percentage, p95 network latency or free model guarantee is claimed.

## Actual live Gemini smoke tests (2026-12-30)

Model: `gemini-3.5-flash-lite` using the local user's authorized API key (never committed or logged). Synthetic 55-record sample, March 2–31, 2026, monthly purchasing cycle; optional search disabled.

| Check | Observed result |
|---|---|
| Genuine model connection | Health function returned ready=true |
| First integrated attempt | Provider HTTP 5xx; bounded failure, deterministic analytics still available |
| Integrated retry | All four specialists plus Orchestrator completed; 12 model calls including retries, 9 tools, 27.60 seconds, 13,222 reported input tokens and 1,741 output tokens (successful responses) |
| Canonical evidence accuracy | Net revenue dropped from ₹38,720 to ₹20,720 (-46.49%); P001 out-of-stock; P004 dead stock; suggested P001 41 units and P002 2 units; exact-size quote required |
| Initial response issue | Initial prose incorrectly omitted the known dead-stock primer despite correct tool results |
| Targeted live synthesis after fix | Correctly named P004, monthly quantities, and fresh quote requirement; canonical evidence rather than specialist prose is passed to synthesis |
| Simple live route | Sales Agent selected alone; status ok, 4 model calls, 1 tool, 10.64 seconds, 1,958 input and 258 output tokens |
| Direct answer recheck | Corrected prompt returned net revenue 20,720 from the authoritative sales summary |
| Browser rerun after deterministic recovery fix | Status ok; weekly cycle; sales/inventory/procurement completed; 12 model calls, 8 tools, 29.258 seconds, 11,640 reported input and 1,062 output tokens. Malformed sales and inventory tool selections recovered with fixed local tools, as shown in the actual trace screenshot. |
| Final strict function schema | Gemini accepted the specialist-specific tool enum and returned only sales_summary after one transient 5xx retry. |
| Guardrails offline | Credential/instruction override and unrelated prompts reject with zero model calls; strict specialist tool enum and deterministic fallback on invalid output tested. |

The integrated workflow succeeded under real provider calls; the corrected synthesis was retested separately using the same genuine evidence. This is limited smoke testing, not a broad accuracy or latency benchmark. It does not validate every provider, paid/free quota or live web search. All 41 offline tests pass, including the new canonical-synthesis regression test.

## Real-provider test checklist (user-supplied key)

1. Record provider, exact model ID, date, SDK/lock version, and explicit budget/consent. Verify model connection by genuine health tool call. Never commit credentials.
2. Run a held-out set: simple revenue/quantity question, period-drop investigation, stockout/reorder, exact-variant supplier comparison, missing price/cost, ambiguous product, out-of-scope request. Compare each against deterministic expected facts and source IDs.
3. Mark route correctness, tool correctness, numeric correctness, claim support, appropriate abstention, no hallucinated evidence, and successful export. Record passed/total separately from mock tests. Capture call/token counts and elapsed time from actual trace; repeat enough times before summarizing median/p95.
4. Test invalid credential and quota handling using a controlled mock or explicitly authorized provider test. No auto fallback or uncontrolled retries. Log only sanitized error code.
5. Report model/endpoint limitations honestly. No claim of production readiness, external quotes or real vendor impact.

## Cost

No hosting required. Demo Mode executes zero model/search calls. Live mode incurs the provider's usage charges if applicable; free tier availability changes. Estimate actual token usage from trace (provider input/output) × your price per million tokens. For illustration only, at $0.10/$0.50 per million, 15k input and 5k output tokens cost $0.004 before taxes/search; this is not current provider pricing or a guarantee.
