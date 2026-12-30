from datetime import timedelta
from dataclasses import replace
from . import __doc__
from ..db import connection, filters, scope_rows

def sales_summary(ds,scope):
    predicate,params=filters(scope)
    with connection(ds) as con:
        r=con.execute("""SELECT
            COALESCE(SUM(CASE WHEN record_type='sale' THEN quantity ELSE -quantity END),0),
            COUNT(*),
            COUNT(*) FILTER (WHERE unit_sale_price IS NOT NULL AND currency='INR'),
            COUNT(*) FILTER (WHERE unit_sale_price IS NOT NULL AND unit_purchase_cost IS NOT NULL AND currency='INR'),
            SUM((CASE WHEN record_type='sale' THEN quantity ELSE -quantity END)*unit_sale_price) FILTER (WHERE currency='INR'),
            SUM((CASE WHEN record_type='sale' THEN quantity ELSE -quantity END)*unit_purchase_cost) FILTER (WHERE currency='INR' AND unit_sale_price IS NOT NULL),
            COUNT(*) FILTER (WHERE record_type='sale'), COUNT(*) FILTER (WHERE record_type='return')
            FROM sales_events WHERE """+predicate,params).fetchone()
    qty,count,price_count,cost_count,known_rev,known_cost,sales,returns=r
    revenue=round(known_rev or 0,2) if price_count==count else None
    cogs=round(known_cost or 0,2) if cost_count==count else None
    profit=round(revenue-cogs,2) if revenue is not None and cogs is not None else None
    margin=round(profit/revenue*100,2) if profit is not None and revenue>0 else None
    return {"net_units":round(qty,6),"net_revenue":revenue,"known_revenue":round(known_rev or 0,2),"cogs":cogs,
            "gross_profit":profit,"gross_margin_pct":margin,"record_count":count,
            "price_coverage":price_count,"cost_coverage":cost_count,"sale_records":sales,"return_records":returns}

def trend(ds,scope):
    predicate,params=filters(scope)
    with connection(ds) as con:
        return con.execute("""SELECT event_date AS date,
          SUM(CASE WHEN record_type='sale' THEN quantity ELSE -quantity END) AS net_units,
          CASE WHEN COUNT(*)=COUNT(*) FILTER (WHERE currency='INR' AND unit_sale_price IS NOT NULL)
          THEN SUM((CASE WHEN record_type='sale' THEN quantity ELSE -quantity END)*unit_sale_price) END AS revenue
          FROM sales_events WHERE """+predicate+" GROUP BY event_date ORDER BY event_date",params).df()

def product_contribution(ds,scope):
    predicate,params=filters(scope)
    with connection(ds) as con:
        return con.execute("""SELECT product_id, product_name, region,
           SUM(CASE WHEN record_type='sale' THEN quantity ELSE -quantity END) AS units,
           CASE WHEN COUNT(*)=COUNT(*) FILTER (WHERE currency='INR' AND unit_sale_price IS NOT NULL)
           THEN SUM((CASE WHEN record_type='sale' THEN quantity ELSE -quantity END)*unit_sale_price) END AS revenue,
           CASE WHEN COUNT(*)=COUNT(*) FILTER (WHERE currency='INR' AND unit_sale_price IS NOT NULL AND unit_purchase_cost IS NOT NULL)
           THEN SUM((CASE WHEN record_type='sale' THEN quantity ELSE -quantity END)*(unit_sale_price-unit_purchase_cost)) END AS gross_profit
           FROM sales_events WHERE """+predicate+" GROUP BY product_id,product_name,region ORDER BY revenue DESC NULLS LAST",params).df()

def previous_scope(scope):
    days=(scope.end-scope.start).days+1
    return replace(scope,start=scope.start-timedelta(days=days),end=scope.start-timedelta(days=1))

def compare_periods(ds,scope):
    prev=previous_scope(scope)
    current=sales_summary(ds,scope);last=sales_summary(ds,prev)
    # Absence of events outside the observed data range is not proof of zero sales.
    low,high=ds.date_range
    coverage=bool(low and low<=prev.start and high>=scope.end)
    a,b=current["net_revenue"],last["net_revenue"]
    delta=round(a-b,2) if a is not None and b is not None and coverage else None
    percent=round(delta/b*100,2) if delta is not None and b>0 else None
    cur=product_contribution(ds,scope); old=product_contribution(ds,prev)
    def groups(df):
        out={}
        for pid,g in df.groupby("product_id"):
            out[pid]=(g.revenue.sum() if not g.revenue.isna().any() else None)
        return out
    x,y=groups(cur),groups(old)
    drivers=[]
    for pid in set(x)|set(y):
        c,p=x.get(pid,0),y.get(pid,0)
        drivers.append({"product_id":pid,"current":c,"previous":p,"change":round(float(c-p),2) if c is not None and p is not None and coverage else None})
    drivers.sort(key=lambda r:(r["change"] is None,r["change"] or 0))
    return {"current":current,"previous":last,"previous_scope":prev.json(),"comparison_covered":coverage,"change":delta,"change_pct":percent,"drivers":drivers}

def evidence_ids(ds,scope):
    rows=scope_rows(ds,scope)
    return [r["record_id"] for r in rows if r["record_type"] in {"sale","return"}]
