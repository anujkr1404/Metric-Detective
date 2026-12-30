"""Compare exact variants and like-for-like quoted quantity and currency."""
from collections import defaultdict
from ..db import scope_rows
from .inventory import inventory_status

QUOTE_FRESHNESS_DAYS=30

def compare_quotes(ds,scope):
    rows=scope_rows(ds,scope,include_dates=False)
    latest={}
    for r in rows:
        if r["record_type"]!="supplier_quote" or r["event_date"]>scope.end or r["quote_date"]>scope.end:
            continue
        key=(r["product_id"],r["region"],r["currency"],r["quote_quantity"],r["supplier_name"])
        if key not in latest or latest[key]["quote_date"]<r["quote_date"]: latest[key]=r
    groups=defaultdict(list)
    for r in latest.values():
        groups[(r["product_id"],r["region"],r["currency"],r["quote_quantity"])].append(r)
    output=[]
    for (pid,region,currency,qty),quotes in sorted(groups.items()):
        sales=[r for r in rows if r["product_id"]==pid and r["region"]==region and r["record_type"] in {"sale","return"}
               and scope.start<=r["event_date"]<=scope.end]
        price_complete=all(r["currency"]=="INR" and r["unit_sale_price"] is not None for r in sales)
        known_sales=[r for r in sales if r["currency"]=="INR" and r["unit_sale_price"] is not None]
        n=sum(r["quantity"]*(1 if r["record_type"]=="sale" else -1) for r in known_sales)
        rev=sum(r["quantity"]*r["unit_sale_price"]*(1 if r["record_type"]=="sale" else -1) for r in known_sales)
        avg=rev/n if price_complete and n>0 and rev>0 else None
        offers=[]
        for r in quotes:
            full=currency=="INR" and r["shipping_cost"] is not None and r["tax_fee"] is not None
            landed=(qty*r["supplier_quote_unit_price"]+r["shipping_cost"]+r["tax_fee"])/qty if full else None
            profit=avg-landed if avg is not None and landed is not None else None
            age=(scope.end-r["quote_date"]).days
            stale=age>QUOTE_FRESHNESS_DAYS
            below_moq=r["minimum_order_qty"] is not None and qty<r["minimum_order_qty"]
            warnings=(["Missing charges or unsupported currency."] if not full else [])+(["Quote is older than 30 days relative to the selected end date; reconfirm."] if stale else [])+(["Quoted quantity is below MOQ."] if below_moq else [])+(["MOQ not disclosed."] if r["minimum_order_qty"] is None else [])
            offers.append({
                "supplier":r["supplier_name"],"unit_quote":r["supplier_quote_unit_price"],"shipping":r["shipping_cost"],"tax_fee":r["tax_fee"],
                "landed_unit_cost":round(landed,2) if landed is not None else None,"landed_total":round(landed*qty,2) if landed is not None else None,"projected_profit_per_unit":round(profit,2) if profit is not None else None,
                "projected_margin_pct":round(profit/avg*100,2) if profit is not None else None,"moq":r["minimum_order_qty"],"lead_days":r["lead_time_days"],
                "quote_date":r["quote_date"].isoformat(),"source":r["quote_source"],"record_id":r["record_id"],
                "quote_age_days":age,"quote_status":"; ".join(warnings) if warnings else "Recent, complete quote",
                "comparable":full and not stale and not below_moq,"limitations":warnings})
        offers.sort(key=lambda x:(x["landed_unit_cost"] is None,x["landed_unit_cost"] or 0,x["supplier"]))
        comparable=[o for o in offers if o["comparable"]]
        best=comparable[0]["supplier"] if len(comparable)>=2 and comparable[0]["landed_unit_cost"]<comparable[1]["landed_unit_cost"] else None
        output.append({"product_id":pid,"product_name":quotes[0]["product_name"],"region":region,"currency":currency,"quote_quantity":qty,
                       "observed_selling_price":round(avg,2) if avg is not None else None,"offers":offers,"best_supplier":best,
                       "evidence_ids":[o["record_id"] for o in offers]+[r["record_id"] for r in sales],
                       "limitations":["Supplier quotes are estimates, not verified offers or purchases."]+
                       (["Fewer than two fully priced comparable offers, or tied total cost."] if best is None else [])+
                       (["No fully covered comparable regional selling price."] if avg is None else [])})
    return output

def purchase_plan(ds,scope,stock=None,quotes=None):
    """Consolidate reorder proposals and exact-size, current comparable supplier quotes.
    Never extrapolate shipping/fees from an unrelated quoted order size.
    """
    stock=inventory_status(ds,scope) if stock is None else stock
    quotes=compare_quotes(ds,scope) if quotes is None else quotes
    plans=[]
    for item in stock:
        qty=item["order_qty"]
        if qty==0: continue
        matches=[q for q in quotes if q["product_id"]==item["product_id"] and q["region"]==item["region"] and q["currency"]=="INR"]
        exact=next((q for q in matches if q["quote_quantity"]==qty and q["best_supplier"]),None)
        offer=next((o for o in exact["offers"] if o["supplier"]==exact["best_supplier"]),None) if exact else None
        status="Exact-size quote; confirm before purchase" if offer else "Need a fresh exact-quantity quote" if qty is not None else "Insufficient demand or lead-time evidence"
        plans.append({"product_id":item["product_id"],"product_name":item["product_name"],"region":item["region"],"purchase_cycle_days":scope.review_days,"stock_on_hand":item["on_hand"],"status":item["status"],"suggested_quantity":qty,"preferred_supplier":offer["supplier"] if offer else None,"estimated_landed_cost":offer["landed_total"] if offer else None,"quote_date":offer["quote_date"] if offer else None,"next_step":status,"evidence_ids":list(dict.fromkeys(item["evidence_ids"]+(exact["evidence_ids"] if exact else [])))})
    return plans
