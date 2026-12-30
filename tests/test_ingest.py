from metric_detective.ingest import parse_csv
from conftest import make_dataset
import pytest

def test_clean_example(example):
    assert len(example.rows)==6 and not example.issues

def test_duplicate_conflict():
    row={"record_id":"R1","record_type":"sale","event_date":"2026-01-02","quantity":1}
    ds=make_dataset([row,row])
    assert len(ds.rows)==1 and ds.duplicate_count==1
    ds=make_dataset([row,row|{"quantity":2}])
    assert len(ds.rows)==0 and len(ds.issues)==2

def test_bad_quantity_and_return():
    ds=make_dataset([{"record_id":"R1","record_type":"sale","event_date":"2026-01-02","quantity":float("inf")},
                     {"record_id":"R2","record_type":"return","event_date":"2026-01-03","quantity":1,"reference_record_id":"none"}])
    assert len(ds.rows)==0 and sum(i.severity=="error" for i in ds.issues)==2

def test_ambiguous_variants_and_override():
    rows=[{"record_id":"R1","record_type":"inventory_snapshot","event_date":"2026-01-01","product_id":"WHITE","variant":"white","stock_on_hand":10},
          {"record_id":"R2","record_type":"inventory_snapshot","event_date":"2026-01-01","product_id":"BLUE","variant":"blue","stock_on_hand":10},
          {"record_id":"R3","record_type":"sale","event_date":"2026-01-02","product_id":"","quantity":1}]
    ds=make_dataset(rows)
    assert len(ds.rows)==2 and any("Ambiguous product" in i.reason for i in ds.issues)

def test_aliases_and_auto_id():
    data=b"id,type,date,product,qty,selling_price,currency\nR1,sale,2026-01-01,Brush,1,150,INR\nR2,sale,2026-01-02,Brush,2,150,INR\n"
    ds=parse_csv(data)
    assert len(ds.rows)==2 and ds.rows[0]["product_id"]==ds.rows[1]["product_id"]
    assert ds.mapping["qty"]=="quantity"

def test_returns_cannot_exceed_sale():
    ds=make_dataset([{"record_id":"R1","record_type":"sale","event_date":"2026-01-01","quantity":5},
                     {"record_id":"R2","record_type":"return","event_date":"2026-01-02","quantity":4,"reference_record_id":"R1"},
                     {"record_id":"R3","record_type":"return","event_date":"2026-01-03","quantity":2,"reference_record_id":"R1"}])
    assert {r["record_id"] for r in ds.rows}=={"R1","R2"}

def test_size_and_header_limits():
    with pytest.raises(ValueError):parse_csv(b"x")
    with pytest.raises(ValueError):parse_csv(b"x"*5_000_001)
