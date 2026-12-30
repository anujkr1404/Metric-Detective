"""Reproduce the fictional combined dataset; no external data or model calls."""
from datetime import date,timedelta
from pathlib import Path
import csv

COLUMNS = """record_id record_type event_date product_id product_name brand category pack_size unit variant region currency stock_on_hand quantity unit_sale_price unit_purchase_cost discount_pct reference_record_id supplier_name supplier_quote_unit_price quote_quantity shipping_cost tax_fee minimum_order_qty lead_time_days quote_source quote_date""".split()
products={
"P001":("Wall Paint","DemoCo","Paint",5,"L","White",900),
"P002":("Wall Paint","DemoCo","Paint",5,"L","Blue",850),
"P003":("Paint Brush","BrushWorks","Tools",2,"inch","Medium",120),
"P004":("Primer","DemoCo","Paint",1,"L","White",250),
"P005":("Roller","BrushWorks","Tools",4,"inch","Foam",160),
}
rows=[]
def row(typ,day,pid,**kw):
    name,brand,cat,size,unit,variant,cost=products[pid]
    r=dict(record_id=f"R{len(rows)+1:04d}",record_type=typ,event_date=day,product_id=pid,product_name=name,brand=brand,category=cat,pack_size=size,unit=unit,variant=variant,region="Delhi",currency="INR")
    if typ in {"inventory_snapshot","sale","stock_receipt"}:r["unit_purchase_cost"]=cost
    rows.append(r|kw)
def sale(day,pid,n,price):row("sale",day,pid,quantity=n,unit_sale_price=price,discount_pct=0)
for p,stock in [("P001",55),("P002",18),("P003",70),("P004",12),("P005",35)]:
    row("inventory_snapshot","2026-01-01",p,stock_on_hand=stock)
# Popular White Paint: 20 sold Jan, 25 sold Feb, last 10 sold Mar 5. No replenishment.
for day in [5,10,15,20]:sale(f"2026-01-{day:02d}","P001",5,1200)
for day in [2,7,12,17,23]:sale(f"2026-02-{day:02d}","P001",5,1200)
sale("2026-03-02","P001",5,1200);sale("2026-03-05","P001",5,1200)
# Other slower and steady items.
for month,days in [(1,[7,21]),(2,[7,21]),(3,[7,21])]:
    for d in days:sale(f"2026-{month:02d}-{d:02d}","P002",2,1100)
for month in (1,2,3):
    for d in (4,11,18,25):sale(f"2026-{month:02d}-{d:02d}","P003",4,200)
    for d in (8,22):sale(f"2026-{month:02d}-{d:02d}","P005",2,280)
# Primer is continuously available and never sells across the sample.
# Period coverage anchor: verify unchanged or reconstructed stocks at March month end.
for p,stock in [("P001",0),("P002",6),("P003",22),("P004",12),("P005",23)]:
    row("inventory_snapshot","2026-03-31",p,stock_on_hand=stock)
for pid,price1,price2,shipping1,shipping2,qty,lead,moq in [
    ("P001",780,750,100,500,10,7,5),("P002",820,805,100,300,10,7,2),
    ("P003",100,108,40,30,20,3,5),("P004",245,240,20,80,10,4,1),
    ("P005",140,135,50,120,10,3,2),
]:
    for supplier,price,shipping in [("Demo Supplier A",price1,shipping1),("Demo Supplier B",price2,shipping2)]:
        row("supplier_quote","2026-03-30",pid,supplier_name=supplier,supplier_quote_unit_price=price,quote_quantity=qty,shipping_cost=shipping,tax_fee=0,
            minimum_order_qty=moq,lead_time_days=lead,quote_source="synthetic_fixture",quote_date="2026-03-30")
with Path(__file__).with_name("sample_data.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=COLUMNS,lineterminator="\n");w.writeheader();w.writerows(rows)
