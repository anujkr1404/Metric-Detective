# Recruiter demo walkthrough

1. Clone, run `uv sync --locked`, `uv run streamlit run app.py` and open localhost. Note the DEMO MODE banner: this is a functioning deterministic dashboard, not simulated agent responses.
2. Load sample. It contains 55 valid fictional records for one Delhi retailer, five product variants, stock snapshots, sales and supplier quotes.
3. Default Analytics filters cover the latest 30 observed days. Inspect revenue trend, stock status and supplier economics. Change date range to Jan 1–Mar 31, 2026 to see total net sales ₹92,160, COGS ₹67,380, gross profit ₹24,780, gross margin 26.89%, 127 units; then select March 2–31 for the default comparison. White wall paint runs out; primer's 12 unsold units tie up ₹3,000.
4. Examine quote quantity 10 for white wall paint (P001): Demo Supplier A ₹780 × 10 + ₹100 delivery = ₹790 landed per unit; B ₹750 × 10 + ₹500 delivery = ₹800. Ranking takes delivery into account. Recommendations use historical demand, lead and safety stock; do not treat exact quote prices as guaranteed for a different reorder quantity.
5. Open Data Explorer to inspect raw/normalized source records, catalog and quality flags.
6. Open Reports and download deterministic report Markdown. Confirm the version and filter scope.
7. Optional: configure a supported provider, verify connection, and on Analytics ask **Why did revenue fall and what should I reorder, from which supplier?** Review real routing, tool evidence and elapsed times. Ask a simpler **How much revenue did we make?** and check only the Sales specialist is needed. Ask an out-of-scope or ambiguous query and expect clarification rather than invented facts. Use the live report export.
8. If provider returns quota/auth failure, no paid fallback occurs; deterministic dashboard remains available.

No actual paid-provider answer, vendor adoption, or savings are claimed. The screenshots/demo recording should show the demo badge if no credential is used.
