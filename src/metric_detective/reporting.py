"""Safe deterministic report generation and optional live evidence export."""
import json
from .analytics.sales import sales_summary,compare_periods
from .analytics.inventory import inventory_status
from .analytics.procurement import compare_quotes,purchase_plan

def money(n):
    return "Unavailable" if n is None else f"₹{n:,.2f}"

def deterministic_report(ds,scope):
    s=sales_summary(ds,scope);p=compare_periods(ds,scope);stock=inventory_status(ds,scope);quotes=compare_quotes(ds,scope)
    lines=["# Metric Detective — Business report","",f"Dataset: {ds.source} | Version: {ds.version}",
           f"Scope: {scope.start} to {scope.end}; category {scope.category or 'all'}; product {scope.product_id or 'all'}; region {scope.region or 'all'}",
           f"Purchase frequency: every {scope.review_days} days; recommendations are conditional.",
           "","**DETERMINISTIC ANALYTICS — no model-generated findings.**","",
           "## Sales and margin",f"- Net units: {s['net_units']:g}",f"- Net revenue: {money(s['net_revenue'])}",
           f"- Gross profit: {money(s['gross_profit'])}",
           "- Gross margin: "+("Unavailable" if s["gross_margin_pct"] is None else str(s["gross_margin_pct"])+"%"),
           f"- Price coverage: {s['price_coverage']}/{s['record_count']} records; cost coverage: {s['cost_coverage']}/{s['record_count']}.",
           f"- Equal-length period change: {money(p['change'])}"+(f" ({p['change_pct']}%)" if p["change_pct"] is not None else ""),
           "- A stockout can support a possible revenue driver, but this data does not establish causality.","",
           "## Inventory and recommendations"]
    for r in stock:
        lines.append(f"- {r['product_name']} ({r['product_id']}), {r['region']}: {r['status']}; on hand {r['on_hand']}; velocity {r['daily_velocity']}/day; proposed order {r['order_qty']} units.")
        if r["limitations"]:lines.append("  - "+"; ".join(r["limitations"]))
    lines.extend(["","## Consolidated purchase recommendations"])
    for rec in purchase_plan(ds,scope,stock,quotes):
        lines.append(f"- {rec['product_name']} ({rec['product_id']}), {rec['region']}: suggested {rec['suggested_quantity']} units; preferred supplier {rec['preferred_supplier'] or 'not established'}; total landed cost {money(rec['estimated_landed_cost'])}; {rec['next_step']}.")
    lines.extend(["","## Supplier comparisons"])
    for r in quotes:
        lines.append(f"- {r['product_name']} ({r['product_id']}), order {r['quote_quantity']:g} units: "+(r["best_supplier"] or "No unique comparable winner"))
        for o in r["offers"]:
            lines.append(f"  - {o['supplier']}: landed {money(o['landed_unit_cost'])}/unit; quote {o['record_id']} ({o['quote_date']}, {o['source']}); {o['quote_status']}.")
    lines.extend(["","## Data quality and limitations",f"- Validated {len(ds.rows)}/{len(ds.raw)} rows; {len(ds.issues)} flags.",
                  "- Only INR monetary analyses; missing price/cost is not zero.",
                  "- Quotes are estimates, not orders. Bundled sample is entirely fictional.",""])
    return "\n".join(lines)

def live_report(report):
    lines=["# Metric Detective — Live investigation","",f"Dataset version: {report['dataset_version']}",f"Status: {report['status']}",
           f"Question: {report['question']}",f"Original selected filters: {json.dumps(report.get('requested_scope',report['scope']))}",f"Effective investigation scope: {json.dumps(report['scope'])}",
           "", "## Model synthesis",report["answer"],"", "## Verified evidence"]
    for r in report["results"]:
        lines.extend([f"### {r['agent']} ({r['status']})",r["explanation"]])
        for e in r["evidence"]:
            lines.extend([f"- {e['id']} / {e['tool']} / {e['row_count']} source rows",f"  - Formula: {e['formula']}",
                          f"  - Source IDs: {', '.join(e['record_ids'])}",'','```json',json.dumps(e["actual"],indent=2,ensure_ascii=False),'```'])
        for limit in r["limitations"]:lines.append("- Limitation: "+limit)
    lines.extend(["","## Usage",json.dumps(report["usage"])])
    return "\n".join(lines)
