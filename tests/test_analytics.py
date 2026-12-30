from datetime import date
from pathlib import Path
from metric_detective.ingest import parse_csv
from metric_detective.db import Scope,default_scope
from metric_detective.analytics.sales import sales_summary,compare_periods
from metric_detective.analytics.inventory import inventory_status
from metric_detective.analytics.procurement import compare_quotes
from conftest import make_dataset
import pytest

def test_returns_no_double_discount(example):
    r=sales_summary(example,default_scope(example))
    assert (r["net_units"],r["net_revenue"],r["cogs"],r["gross_profit"],r["gross_margin_pct"])==(4,4800,3200,1600,33.33)

def test_snapshot_reconstruction(example):
    r=inventory_status(example,default_scope(example))[0]
    assert r["on_hand"]==10

def test_landed_cost_exact_quote(example):
    r=compare_quotes(example,default_scope(example))[0]
    assert r["best_supplier"]=="A" and [o["landed_unit_cost"] for o in r["offers"]]==[790,800]

def test_missing_values():
    ds=make_dataset([{"record_id":"R1","record_type":"sale","event_date":"2026-01-01","quantity":5},
                     {"record_id":"R2","record_type":"sale","event_date":"2026-01-02","quantity":2,"unit_sale_price":10}])
    r=sales_summary(ds,default_scope(ds))
    assert r["net_units"]==7 and r["net_revenue"] is None and r["gross_profit"] is None

def test_revenue_drop():
    ds=make_dataset([{"record_id":"R0","record_type":"inventory_snapshot","event_date":"2026-01-01","stock_on_hand":20},
                     {"record_id":"R1","record_type":"sale","event_date":"2026-01-02","quantity":10,"unit_sale_price":100},
                     {"record_id":"R2","record_type":"sale","event_date":"2026-01-04","quantity":4,"unit_sale_price":100}])
    r=compare_periods(ds,Scope(date(2026,1,3),date(2026,1,4)))
    assert r["change"]==-600 and r["change_pct"]==-60 and r["drivers"][0]["change"]==-600

def test_dead_stock():
    ds=make_dataset([{"record_id":"R1","record_type":"inventory_snapshot","event_date":"2026-01-01","stock_on_hand":12,"unit_purchase_cost":250},
                     {"record_id":"R2","record_type":"inventory_snapshot","event_date":"2026-03-01","stock_on_hand":12,"unit_purchase_cost":250}])
    r=inventory_status(ds,default_scope(ds))[0]
    assert r["dead_stock"] and r["inventory_cost"]==3000

def test_reorder_known_rule():
    ds=make_dataset([{"record_id":"R0","record_type":"inventory_snapshot","event_date":"2026-01-01","stock_on_hand":13},
        {"record_id":"R1","record_type":"sale","event_date":"2026-01-10","quantity":10,"unit_sale_price":100},
        {"record_id":"R2","record_type":"supplier_quote","event_date":"2026-01-20","supplier_name":"A","supplier_quote_unit_price":80,
         "quote_quantity":10,"shipping_cost":0,"tax_fee":0,"minimum_order_qty":5,"lead_time_days":7,"quote_source":"synthetic","quote_date":"2026-01-20"}])
    r=inventory_status(ds,Scope(date(2026,1,1),date(2026,1,20)),lookback=20)[0]
    assert r["daily_velocity"]==.5 and r["on_hand"]==3 and r["order_qty"]==6
    from metric_detective.agents.tools import run_tool
    from metric_detective.reporting import deterministic_report
    for cycle, expected in [(1,5),(7,6),(30,18),(90,48),(365,185)]:
        selected=Scope(date(2026,1,1),date(2026,1,20),review_days=cycle)
        result=inventory_status(ds,selected,lookback=20)[0]
        assert result["review_days"]==cycle and result["order_qty"]==expected
        if cycle>20: assert any("longer-horizon" in msg for msg in result["limitations"])
        ev=run_tool(ds,selected,"reorder_plan")
        assert ev.scope["review_days"]==cycle and f"{cycle}-day purchase cycle" in ev.formula
        assert f"Purchase frequency: every {cycle} days" in deterministic_report(ds,selected)

def test_sample_expected():
    ds=parse_csv(Path("data/sample_data.csv").read_bytes())
    assert len(ds.rows)==55 and not ds.issues
    r=sales_summary(ds,default_scope(ds))
    assert r["net_revenue"]==92160 and r["gross_profit"]==24780
    stock={r["product_id"]:r for r in inventory_status(ds,default_scope(ds))}
    assert stock["P001"]["status"]=="out of stock" and stock["P004"]["dead_stock"]
    assert stock["P004"]["order_qty"]==0

def test_unknown_currency_and_different_quantity_not_comparable():
    ds=make_dataset([{"record_id":"R1","record_type":"sale","event_date":"2026-01-01","currency":"USD","quantity":2,"unit_sale_price":100},
                     {"record_id":"R2","record_type":"supplier_quote","event_date":"2026-01-01","supplier_name":"A","supplier_quote_unit_price":10,"quote_quantity":10,"shipping_cost":0,"tax_fee":0,"quote_source":"synthetic","quote_date":"2026-01-01"},
                     {"record_id":"R3","record_type":"supplier_quote","event_date":"2026-01-01","supplier_name":"B","supplier_quote_unit_price":9,"quote_quantity":20,"shipping_cost":0,"tax_fee":0,"quote_source":"synthetic","quote_date":"2026-01-01"}])
    assert sales_summary(ds,default_scope(ds))["net_revenue"] is None
    assert all(r["best_supplier"] is None for r in compare_quotes(ds,default_scope(ds)))

def test_expired_quote_is_not_preferred(example):
    from metric_detective.analytics.procurement import purchase_plan
    from dataclasses import replace
    scope=replace(default_scope(example),end=date(2026,3,1))
    row=compare_quotes(example,scope)[0]
    assert row["best_supplier"] is None
    assert all(not o["comparable"] and o["quote_age_days"]>30 for o in row["offers"])

def test_purchase_plan_requires_exact_size(example):
    from metric_detective.analytics.procurement import purchase_plan
    scope=default_scope(example)
    stock=[{"product_id":"P001","product_name":"Fictional Paint","region":"Delhi","on_hand":0,"status":"out of stock","order_qty":10,"evidence_ids":[]}]
    r=purchase_plan(example,scope,stock)[0]
    assert r["preferred_supplier"]=="A" and r["estimated_landed_cost"]==7900
    stock[0]["order_qty"]=12
    r=purchase_plan(example,scope,stock)[0]
    assert r["preferred_supplier"] is None and r["estimated_landed_cost"] is None
