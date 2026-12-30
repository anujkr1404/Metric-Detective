# Combined CSV data contract

UTF-8, comma-separated, at most 5 MB / 30,000 rows / 80 unique headers / 512 characters per cell. One file (all record types). No real vendor or customer data in this demo. `python data/generate_sample.py` regenerates the bundled 55-row fictional dataset.

## Canonical header

```csv
record_id,record_type,event_date,product_id,product_name,brand,category,pack_size,unit,variant,region,currency,stock_on_hand,quantity,unit_sale_price,unit_purchase_cost,discount_pct,reference_record_id,supplier_name,supplier_quote_unit_price,quote_quantity,shipping_cost,tax_fee,minimum_order_qty,lead_time_days,quote_source,quote_date
```

| Field | Type and semantics |
|---|---|
| record_id | Required, unique source identity; duplicate records handled explicitly |
| record_type | Required: inventory_snapshot, sale, stock_receipt, return, supplier_quote |
| event_date | Required ISO YYYY-MM-DD |
| product_id / product_name | Supply consistent exact product ID or sufficient product name and differentiators for stable automatic ID |
| brand / category / pack_size / unit / variant | Optional product identity, e.g. 5 L White; pack size is not movement quantity |
| region | Optional; regional comparisons require it |
| currency | INR for monetary analysis (explicit); unknown/other currencies excluded from monetary totals |
| stock_on_hand | Nonnegative on-hand units at end of snapshot date |
| quantity | Positive units of sales, returns or receipts |
| unit_sale_price | Realized final transaction unit selling price. Missing price retains valid quantity, not assumed zero |
| unit_purchase_cost | Historical applicable unit acquisition cost. Missing prevents affected gross margin |
| discount_pct | Descriptive discount (0–100); blank = 0; never subtracted twice |
| reference_record_id | Return reference to original sale, inherit original price/cost |
| supplier_name | Required for quote |
| supplier_quote_unit_price | Quoted unit price (nonnegative), distinct from historical cost |
| quote_quantity | Exact positive order quantity quoted |
| shipping_cost, tax_fee | Total costs for this exact order size; blank = unknown |
| minimum_order_qty, lead_time_days | Optional MOQ and lead time |
| quote_source, quote_date | Required provenance/date of quote; sample = synthetic_fixture |

All numeric values finite and nonnegative, movement/quote quantity positive. Unknown numeric fields remain null except optional discount. Common aliases such as Qty → quantity and SKU → product_id are mapped; Data Explorer allows remapping extra headers after a valid upload. Unknown supplemental attributes are retained in raw view, not treated as validated identity or metrics. Use canonical headers on initial import.

## Record rules

- Snapshot: requires stock_on_hand; end-of-day inclusive. Later stock = snapshot + strictly later receipts + returns − sales. Equivalent same-day duplicate snapshots are counted once; conflicting snapshots are quarantined.
- Sale: quantity required; selling price and acquisition cost needed for complete revenue/margin analytics.
- Receipt: quantity required; acquisition cost optional.
- Return: quantity and reference to prior sale required; same product and location, cannot exceed amount sold net of earlier returns.
- Quote: supplier, unit cost, order quantity, source and date required; known shipping and tax required for comparable landed economics; exact product/region/quantity/currency grouping. Quote quantity cannot be below disclosed MOQ.
- Identical duplicate IDs counted once and reported. Conflicting IDs quarantined. Ambiguous product names do not silently merge; confirm matching product ID in Data Explorer. Record-level invalids are visible and excluded.

## Example

```csv
record_id,record_type,event_date,product_id,product_name,region,currency,stock_on_hand,quantity,unit_sale_price,unit_purchase_cost,reference_record_id
R001,inventory_snapshot,2026-01-01,P001,Fictional Paint,Delhi,INR,10,,,800,
R002,sale,2026-01-02,P001,Fictional Paint,Delhi,INR,,5,1200,800,
R003,stock_receipt,2026-01-03,P001,Fictional Paint,Delhi,INR,,4,,800,
R004,return,2026-01-04,P001,Fictional Paint,Delhi,INR,,1,,,R002
```

Net quantity 4, net revenue ₹4,800, COGS ₹3,200, gross profit ₹1,600, margin 33.33%, remaining stock 10.
