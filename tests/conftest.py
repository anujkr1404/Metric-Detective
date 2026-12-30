import csv,io
from metric_detective.ingest import COLUMNS,parse_csv
import pytest

def make_dataset(rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=COLUMNS);w.writeheader()
    for row in rows:
        w.writerow({"product_id":"P001","product_name":"Fictional Paint","category":"Paint","region":"Delhi","currency":"INR"}|row)
    return parse_csv(out.getvalue().encode(),"Independent test fixture")

@pytest.fixture
def example():
    return make_dataset([
      {"record_id":"R001","record_type":"inventory_snapshot","event_date":"2026-01-01","stock_on_hand":10,"unit_purchase_cost":800},
      {"record_id":"R002","record_type":"sale","event_date":"2026-01-02","quantity":5,"unit_sale_price":1200,"unit_purchase_cost":800,"discount_pct":10},
      {"record_id":"R003","record_type":"stock_receipt","event_date":"2026-01-03","quantity":4,"unit_purchase_cost":800},
      {"record_id":"R004","record_type":"return","event_date":"2026-01-04","quantity":1,"reference_record_id":"R002"},
      {"record_id":"R005","record_type":"supplier_quote","event_date":"2026-01-04","supplier_name":"A","supplier_quote_unit_price":780,"quote_quantity":10,"shipping_cost":100,"tax_fee":0,"minimum_order_qty":5,"lead_time_days":7,"quote_source":"synthetic","quote_date":"2026-01-04"},
      {"record_id":"R006","record_type":"supplier_quote","event_date":"2026-01-04","supplier_name":"B","supplier_quote_unit_price":750,"quote_quantity":10,"shipping_cost":500,"tax_fee":0,"minimum_order_qty":5,"lead_time_days":7,"quote_source":"synthetic","quote_date":"2026-01-04"}
    ])
