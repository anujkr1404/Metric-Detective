"""Strict, deterministic CSV parsing and record provenance."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import csv, hashlib, io, re
from collections import Counter, defaultdict
from typing import Any
import pandas as pd

COLUMNS = """record_id record_type event_date product_id product_name brand category pack_size unit variant region currency stock_on_hand quantity unit_sale_price unit_purchase_cost discount_pct reference_record_id supplier_name supplier_quote_unit_price quote_quantity shipping_cost tax_fee minimum_order_qty lead_time_days quote_source quote_date""".split()
NUMERIC = ("stock_on_hand", "quantity", "unit_sale_price", "unit_purchase_cost", "discount_pct",
           "supplier_quote_unit_price", "quote_quantity", "shipping_cost", "tax_fee", "minimum_order_qty", "lead_time_days")
TYPES = {"inventory_snapshot", "sale", "stock_receipt", "return", "supplier_quote"}
ALIASES = {
    "id": "record_id", "row_id": "record_id", "type": "record_type", "date": "event_date",
    "sku": "product_id", "product": "product_name", "name": "product_name", "qty": "quantity",
    "stock": "stock_on_hand", "sale_price": "unit_sale_price", "selling_price": "unit_sale_price",
    "purchase_price": "unit_purchase_cost", "cost": "unit_purchase_cost", "supplier": "supplier_name",
    "quote_price": "supplier_quote_unit_price", "lead_time": "lead_time_days",
    "discount": "discount_pct", "return_of": "reference_record_id", "location": "region",
    "colour": "variant", "color": "variant", "size": "pack_size",
}
MAX_BYTES = 5_000_000
MAX_ROWS = 30_000
MAX_CELL = 512

@dataclass(frozen=True)
class Issue:
    row: int
    record_id: str
    severity: str
    reason: str

@dataclass
class Dataset:
    version: str
    rows: list[dict]
    raw: pd.DataFrame
    issues: list[Issue]
    mapping: dict
    catalog: pd.DataFrame
    source: str
    duplicate_count: int = 0

    @property
    def date_range(self):
        dates = [r["event_date"] for r in self.rows if r["record_type"] != "supplier_quote"]
        return (min(dates), max(dates)) if dates else (None, None)

    def table(self, types):
        return pd.DataFrame([r for r in self.rows if r["record_type"] in types], columns=COLUMNS)

    @property
    def issues_frame(self):
        return pd.DataFrame([vars(i) for i in self.issues], columns=["row","record_id","severity","reason"])

def norm(value):
    return re.sub(r"\s+", " ", str(value or "").strip()).casefold()

def header(value):
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")

def desc(row):
    return tuple(norm(row[k]) for k in ("product_name","brand","category","pack_size","unit","variant"))

def derived_id(row):
    return "P-" + hashlib.sha256("|".join(desc(row)).encode()).hexdigest()[:12].upper()

def _number(value, key):
    if value == "":
        return None
    try:
        n = Decimal(value)
        if not n.is_finite() or n < 0 or n > Decimal("1e12"):
            raise ValueError()
        if key in {"discount_pct"} and n > 100:
            raise ValueError()
        return float(n)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError(f"Invalid {key}: expected finite nonnegative number.")

def _iso(value, key):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid {key}: expected ISO YYYY-MM-DD.")

def parse_csv(data: bytes, source="uploaded CSV", mapping_override: dict[str,str] | None = None,
              product_overrides: dict[str,str] | None = None) -> Dataset:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("CSV is empty or exceeds the 5 MB limit.")
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        headers = reader.fieldnames or []
        if not headers or len(headers) > 80 or len(set(headers)) != len(headers):
            raise ValueError("CSV requires unique headers (maximum 80).")
        mapping = {h: (mapping_override or {}).get(h, ALIASES.get(header(h), header(h))) for h in headers}
        canonical = [h for h in mapping.values() if h in COLUMNS]
        if len(canonical) != len(set(canonical)):
            raise ValueError("Several CSV headers map to the same field. Rename one or confirm a unique mapping.")
        if not {"record_id", "record_type", "event_date"}.issubset(canonical) or not ({"product_name","product_id"} & set(canonical)):
            raise ValueError("CSV requires record_id, record_type, event_date and product_id or product_name.")
        originals = []
        for i, row in enumerate(reader, 2):
            if i > MAX_ROWS + 1:
                raise ValueError(f"CSV exceeds {MAX_ROWS:,} rows.")
            if None in row:
                raise ValueError(f"Row {i} has more cells than headers.")
            originals.append({k: (v or "").strip() for k,v in row.items()})
    except (csv.Error, UnicodeError) as exc:
        raise ValueError("Could not read an UTF-8 comma-separated file.") from exc
    all_rows = []
    issues = []
    for i, raw in enumerate(originals, 2):
        record = {k:"" for k in COLUMNS}
        for key,v in raw.items():
            if mapping[key] in record:
                record[mapping[key]] = v
        rid = record["record_id"]
        if any(len(v) > MAX_CELL for v in raw.values()):
            issues.append(Issue(i,rid,"error","Cell exceeds 512 characters.")); continue
        all_rows.append((i,record))
    # duplicate identity conflicts: quarantine every conflicting instance
    groups = defaultdict(list)
    for i,r in all_rows: groups[r["record_id"]].append((i,r))
    deduped = []
    duplicates = 0
    for rid, group in groups.items():
        if not rid:
            for i,r in group: issues.append(Issue(i,rid,"error","Missing record_id."))
            continue
        if len(group)>1:
            duplicates += len(group)-1
            if any(r != group[0][1] for _,r in group[1:]):
                for i,r in group: issues.append(Issue(i,rid,"error","Conflicting duplicate record_id; all copies quarantined."))
                continue
            for i,r in group[1:]: issues.append(Issue(i,rid,"warning","Identical duplicate counted once."))
        deduped.append(group[0])
    preliminary = []
    for i,r in deduped:
        rid = r["record_id"]
        try:
            if r["record_type"] not in TYPES: raise ValueError("Unknown record_type.")
            r["event_date"] = _iso(r["event_date"],"event_date")
            r["quote_date"] = _iso(r["quote_date"],"quote_date") if r["quote_date"] else None
            for k in NUMERIC: r[k] = _number(r[k], k)
            r["discount_pct"] = r["discount_pct"] or 0.0
            t = r["record_type"]
            if not (r["product_id"] or r["product_name"]): raise ValueError("Missing product identity.")
            if t == "inventory_snapshot" and r["stock_on_hand"] is None: raise ValueError("Snapshot requires stock_on_hand.")
            if t in {"sale","return","stock_receipt"} and not (r["quantity"] and r["quantity"] > 0):
                raise ValueError("Movement requires quantity > 0.")
            if t == "return" and not r["reference_record_id"]: raise ValueError("Return requires reference_record_id.")
            if t == "supplier_quote":
                if not (r["supplier_name"] and r["quote_source"] and r["quote_date"]
                       and r["supplier_quote_unit_price"] is not None and r["quote_quantity"] and r["quote_quantity"] > 0):
                    raise ValueError("Quote requires supplier, unit price, positive quote quantity, source and quote date.")
                if r["minimum_order_qty"] is not None and r["quote_quantity"] < r["minimum_order_qty"]:
                    raise ValueError("Quote quantity below MOQ.")
            if t == "sale" and r["unit_sale_price"] is None:
                issues.append(Issue(i,rid,"warning","Sale price missing; quantity retained, revenue unavailable."))
            if t == "sale" and r["unit_purchase_cost"] is None:
                issues.append(Issue(i,rid,"warning","Sale cost missing; gross margin unavailable for affected sales."))
            r["currency"] = r["currency"].upper()
            if any(r[k] is not None for k in ("unit_sale_price","unit_purchase_cost","supplier_quote_unit_price")) and r["currency"] != "INR":
                issues.append(Issue(i,rid,"warning","Currency missing or unsupported; monetary analyses excluded."))
            preliminary.append((i,r))
        except ValueError as exc:
            issues.append(Issue(i,rid,"error",str(exc)))
    # build explicit IDs from sufficiently identified rows; conflicts in identity are unsafe
    explicit = defaultdict(list)
    for i,r in preliminary:
        if r["product_id"]: explicit[r["product_id"]].append(r)
    products = {}
    conflict_ids = set()
    identity_keys = ("product_name","brand","category","pack_size","unit","variant")
    for pid, rows in explicit.items():
        merged = {}
        for k in identity_keys:
            vals = {norm(r[k]):r[k] for r in rows if r[k]}
            if len(vals)>1: conflict_ids.add(pid)
            merged[k] = next(iter(vals.values()), "")
        if not merged["product_name"]: merged["product_name"] = pid
        products[pid] = {"product_id":pid, **merged}
    # no-ID rows with exact descriptor; avoid shorthand when multiple candidates exist.
    resolved = []
    products = {p:r for p,r in products.items() if p not in conflict_ids}
    no_id = sorted([(i,r) for i,r in preliminary if not r["product_id"]],key=lambda pair: sum(bool(pair[1][k]) for k in identity_keys),reverse=True)
    for i,r in [(i,r) for i,r in preliminary if r["product_id"]] + no_id:
        pid = r["product_id"]
        if pid in conflict_ids:
            issues.append(Issue(i,r["record_id"],"error","Conflicting descriptors for product_id.")); continue
        if not pid:
            candidates = [key for key,p in products.items() if norm(r["product_name"]) == norm(p["product_name"])
                          and all(not r[k] or not p[k] or norm(r[k]) == norm(p[k]) for k in identity_keys[1:])]
            override = (product_overrides or {}).get(r["record_id"])
            if override in candidates: candidates = [override]
            if len(candidates)>1:
                issues.append(Issue(i,r["record_id"],"error","Ambiguous product; choose: " + ", ".join(candidates))); continue
            pid = candidates[0] if candidates else derived_id(r)
            if not r["product_name"]:
                issues.append(Issue(i,r["record_id"],"error","Missing product name for automatic ID.")); continue
            products.setdefault(pid,{"product_id":pid, **{k:r[k] for k in identity_keys}})
            r["product_id"]=pid
        for k in identity_keys:
            if not r[k]: r[k]=products[pid][k]
        resolved.append((i,r))
    # conflicting snapshots same date/location must not be arbitrarily selected.
    snapshots = defaultdict(list)
    for i,r in resolved:
        if r["record_type"]=="inventory_snapshot": snapshots[(r["product_id"],norm(r["region"]),r["event_date"])].append((i,r))
    blocked = set()
    for group in snapshots.values():
        if len(group)>1:
            amounts={(r["stock_on_hand"],r["unit_purchase_cost"],r["currency"]) for i,r in group}
            bad=group if len(amounts)>1 else group[1:]
            for i,r in bad:
                blocked.add(r["record_id"]); issues.append(Issue(i,r["record_id"],"error" if len(amounts)>1 else "warning","Conflicting same-day snapshots." if len(amounts)>1 else "Equivalent snapshot counted once."))
    sales = {r["record_id"]:r for i,r in resolved if r["record_type"]=="sale"}
    returned=Counter()
    final=[]
    for i,r in sorted(resolved,key=lambda x:(x[1]["event_date"],x[0])):
        if r["record_id"] in blocked: continue
        if r["record_type"]=="return":
            sale=sales.get(r["reference_record_id"])
            if not sale or sale["product_id"]!=r["product_id"] or sale["event_date"]>r["event_date"] or norm(sale["region"])!=norm(r["region"]) or returned[sale["record_id"]]+r["quantity"]>sale["quantity"]+1e-9:
                issues.append(Issue(i,r["record_id"],"error","Unmatched, inconsistent or excessive return.")); continue
            returned[sale["record_id"]]+=r["quantity"]
            for k in ("unit_sale_price","unit_purchase_cost","currency"): r[k]=sale[k]
        final.append(r)
    version=hashlib.sha256(data+repr(sorted((mapping_override or {}).items())).encode()+repr(sorted((product_overrides or {}).items())).encode()).hexdigest()[:16]
    catalog=pd.DataFrame([products[p] for p in sorted({r["product_id"] for r in final})],columns=["product_id",*identity_keys])
    return Dataset(version,final,pd.DataFrame(originals,columns=headers),issues,mapping,catalog,source,duplicates)
