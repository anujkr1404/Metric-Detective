"""Inventory reconstruction from end-of-day snapshots and known movements."""
from collections import defaultdict
from datetime import timedelta
import math
from ..db import scope_rows

MAX_HISTORY_DAYS=3660

def _stock_timeline(rows,first,last):
    snaps={r["event_date"]:r for r in rows if r["record_type"]=="inventory_snapshot" and r["event_date"]<=last}
    if not snaps: return {},None,[],[]
    bydate=defaultdict(list)
    for r in rows:
        if r["record_type"] in {"sale","return","stock_receipt"}: bydate[r["event_date"]].append(r)
    # find the latest anchor on or before requested start; otherwise earliest known anchor
    anchor=max((d for d in snaps if d<=first),default=min(snaps))
    if (last-anchor).days>MAX_HISTORY_DAYS:
        anchor=max(d for d in snaps if d<=last) # transparent truncated coverage
    if anchor>last: return {},None,[],[]
    stock=None; last_cost=None; trail={}; evidence=[]; contradictions=[]
    start=anchor
    for offset in range((last-anchor).days+1):
        day=start+timedelta(days=offset)
        changes=bydate.get(day,[])
        sold=sum(r["quantity"] for r in changes if r["record_type"]=="sale")
        beginning=stock
        if day in snaps:
            snapshot=snaps[day];stock=snapshot["stock_on_hand"]
            if snapshot["currency"]=="INR" and snapshot["unit_purchase_cost"] is not None:
                last_cost=snapshot["unit_purchase_cost"]
            evidence.append(snapshot["record_id"])
            # End-of-day snapshot includes these movements, do not add/subtract them.
        elif stock is not None:
            for r in changes:
                stock+= -r["quantity"] if r["record_type"]=="sale" else r["quantity"]
                if r["record_type"]=="stock_receipt" and r["unit_purchase_cost"] is not None and r["currency"]=="INR":
                    last_cost=r["unit_purchase_cost"]
            if stock< -1e-9:
                contradictions.append(day.isoformat());stock=None
        evidence.extend(r["record_id"] for r in changes)
        if day>=first:
            # A sale proves at least some availability; availability before a first snapshot is unknown.
            available=bool((stock is not None and stock>0) or (beginning is not None and beginning>0) or sold>0)
            trail[day]=(stock, available, sold, last_cost)
    return trail,last_cost,evidence,contradictions

def inventory_status(ds,scope,lookback=60,review_days=None,safety_stock=2):
    review_days=scope.review_days if review_days is None else review_days
    if not 1<=lookback<=365: raise ValueError("lookback must be 1..365")
    if not 1<=review_days<=365 or safety_stock<0: raise ValueError("Invalid review period/safety stock.")
    source=scope_rows(ds,scope,include_dates=False)
    groups=defaultdict(list)
    for r in source:
        if r["event_date"]<=scope.end and r["record_type"]!="supplier_quote":
            groups[(r["product_id"],r["region"])].append(r)
    result=[]
    for (pid,region),rows in sorted(groups.items()):
        first=scope.end-timedelta(days=lookback-1)
        trail,cost,evidence,contra=_stock_timeline(rows,first,scope.end)
        last=trail.get(scope.end,(None,False,0,None))[0]
        known_days=sum(v[0] is not None for v in trail.values())
        in_stock_days=sum(v[1] for v in trail.values())
        total_sold=sum(v[2] for v in trail.values())
        unknown=lookback-known_days
        daily=total_sold/in_stock_days if in_stock_days else None
        stockout_days=sum(v[0]==0 for v in trail.values())
        dead=bool(last is not None and last>0 and known_days==lookback and in_stock_days==lookback and total_sold==0)
        status="unknown" if last is None else "out of stock" if last==0 else "dead stock" if dead else "low stock" if daily and last/daily<review_days else "healthy"
        # Quote-specific lead/MOQ is optional. Use the latest comparable local quotes.
        offers=[r for r in source if r["record_type"]=="supplier_quote" and r["product_id"]==pid
                and r["region"] in (region,"") and r["event_date"]<=scope.end and r["quote_date"]<=scope.end
                and r["currency"]=="INR" and r["lead_time_days"] is not None and (scope.end-r["quote_date"]).days<=30]
        lead=None; moq=None; qty=None; expected=None; selected=None
        if offers:
            # Use a known landed-cost offer at its exact quantity; otherwise fastest disclosed lead only.
            complete=[r for r in offers if r["shipping_cost"] is not None and r["tax_fee"] is not None]
            candidates=complete or offers
            selected=min(candidates,key=lambda r: ((r["supplier_quote_unit_price"]+(r["shipping_cost"] or 0)/r["quote_quantity"]+(r["tax_fee"] or 0)/r["quote_quantity"]) if complete else r["lead_time_days"],r["supplier_name"]))
            lead=selected["lead_time_days"];moq=selected["minimum_order_qty"]
        if last is not None and daily is not None and lead is not None and in_stock_days>=7 and not contra:
            expected=daily*(lead+review_days)
            # Do not automatically buy a safety buffer for zero-demand dead stock.
            if daily==0: qty=0
            else:
                raw=max(0, math.ceil(expected+safety_stock-last-1e-9))
                qty=max(raw, math.ceil(moq or 0)) if raw else 0
        result.append({"product_id":pid,"product_name":rows[0]["product_name"],"region":region,"on_hand":last,"inventory_cost":round(last*cost,2) if last is not None and cost is not None else None,
                       "status":status,"lookback_days":lookback,"known_days":known_days,"in_stock_days":in_stock_days,"units_sold":total_sold,
                       "daily_velocity":round(daily,4) if daily is not None else None,"days_cover":round(last/daily,2) if last is not None and daily else None,
                       "stockout_days":stockout_days,"dead_stock":dead,"unknown_days":unknown,"lead_days":lead,"review_days":review_days,"safety_stock":safety_stock,
                       "minimum_order_qty":moq,"order_qty":qty,"expected_demand":round(expected,4) if expected is not None else None,
                       "supplier_assumption":selected["supplier_name"] if selected else None,"evidence_ids":list(dict.fromkeys(evidence+([selected["record_id"]] if selected else []))),
                       "limitations":(["Stock history contains negative balances; affected days unknown."] if contra else [])+
                         (["Some days lack verified stock availability."] if unknown else [])+
                         (["Reorder needs lead time and at least 7 observed in-stock days."] if qty is None else [])+
                         (["Inbound/reserved stock is not supplied; on-hand used as inventory position."] if qty is not None else [])+
                         (["MOQ not disclosed; quantity is conditional."] if qty and moq is None else [])+
                         (["Purchase cycle exceeds the 60-day demand window; longer-horizon recommendations are illustrative and do not model seasonality."] if review_days>lookback else [])+
                         (["Suggested quantity differs from quoted quantity; obtain a new supplier quote before purchasing."] if qty and selected and qty!=selected["quote_quantity"] else [])})
    return result
