"""Compare exact variants and like-for-like quoted quantity and currency."""
from collections import defaultdict
from ..db import scope_rows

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
               and scope.start<=r["event_date"]<=scope.end and r["currency"]=="INR" and r["unit_sale_price"] is not None]
        n=sum(r["quantity"]*(1 if r["record_type"]=="sale" else -1) for r in sales)
        rev=sum(r["quantity"]*r["unit_sale_price"]*(1 if r["record_type"]=="sale" else -1) for r in sales)
        avg=rev/n if n>0 and rev>0 else None
        offers=[]
        for r in quotes:
            full=currency=="INR" and r["shipping_cost"] is not None and r["tax_fee"] is not None
            landed=(qty*r["supplier_quote_unit_price"]+r["shipping_cost"]+r["tax_fee"])/qty if full else None
            profit=avg-landed if avg is not None and landed is not None else None
            offers.append({
                "supplier":r["supplier_name"],"unit_quote":r["supplier_quote_unit_price"],"shipping":r["shipping_cost"],"tax_fee":r["tax_fee"],
                "landed_unit_cost":round(landed,2) if landed is not None else None,"projected_profit_per_unit":round(profit,2) if profit is not None else None,
                "projected_margin_pct":round(profit/avg*100,2) if profit is not None else None,"moq":r["minimum_order_qty"],"lead_days":r["lead_time_days"],
                "quote_date":r["quote_date"].isoformat(),"source":r["quote_source"],"record_id":r["record_id"],
                "limitations":[] if full else ["Missing charges or unsupported currency; not comparable."]})
        offers.sort(key=lambda x:(x["landed_unit_cost"] is None,x["landed_unit_cost"] or 0,x["supplier"]))
        comparable=[o for o in offers if o["landed_unit_cost"] is not None]
        best=comparable[0]["supplier"] if len(comparable)>=2 and comparable[0]["landed_unit_cost"]<comparable[1]["landed_unit_cost"] else None
        output.append({"product_id":pid,"product_name":quotes[0]["product_name"],"region":region,"currency":currency,"quote_quantity":qty,
                       "observed_selling_price":round(avg,2) if avg is not None else None,"offers":offers,"best_supplier":best,
                       "evidence_ids":[o["record_id"] for o in offers]+[r["record_id"] for r in sales],
                       "limitations":["Supplier quotes are estimates, not verified offers or purchases."]+
                       (["Fewer than two fully priced comparable offers, or tied total cost."] if best is None else [])+
                       (["No observed comparable regional selling price."] if avg is None else [])})
    return output
