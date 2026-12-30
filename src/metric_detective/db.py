"""Session-local, read-only analytics over validated records."""
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from datetime import date
import duckdb
import pandas as pd
from .ingest import Dataset, COLUMNS, NUMERIC

@dataclass(frozen=True)
class Scope:
    start: date
    end: date
    category: str = ""
    product_id: str = ""
    region: str = ""
    review_days: int = 7
    def __post_init__(self):
        if not isinstance(self.review_days,int) or not 1 <= self.review_days <= 365:
            raise ValueError("Purchase cycle must be 1–365 days.")
    def json(self):
        return {k:(v.isoformat() if isinstance(v,date) else v) for k,v in asdict(self).items()}

def default_scope(ds):
    low,high=ds.date_range
    return Scope(low or date.today(),high or date.today())

def scope_rows(ds:Dataset,scope:Scope,*,include_dates=True):
    return [r for r in ds.rows if (not scope.category or r["category"]==scope.category)
            and (not scope.product_id or r["product_id"]==scope.product_id)
            and (not scope.region or r["region"]==scope.region)
            and (not include_dates or scope.start<=r["event_date"]<=scope.end)]

@contextmanager
def connection(ds):
    con=duckdb.connect(":memory:")
    try:
        # explicitly type even an entirely empty column; never interpolate user fields.
        df=pd.DataFrame(ds.rows,columns=COLUMNS)
        con.register("input_dataframe",df)
        selects=[f'TRY_CAST("{k}" AS {"DOUBLE" if k in NUMERIC else "DATE" if k in ("event_date","quote_date") else "VARCHAR"}) AS "{k}"' for k in COLUMNS]
        con.execute("CREATE TABLE records AS SELECT "+", ".join(selects)+" FROM input_dataframe")
        con.execute("CREATE VIEW sales_events AS SELECT * FROM records WHERE record_type IN ('sale','return')")
        con.execute("CREATE VIEW inventory_movements AS SELECT * FROM records WHERE record_type IN ('inventory_snapshot','sale','return','stock_receipt')")
        con.execute("CREATE VIEW supplier_quotes AS SELECT * FROM records WHERE record_type='supplier_quote'")
        con.register("catalog",ds.catalog)
        yield con
    finally:
        con.close()

def filters(scope,with_dates=True):
    where=[]; params=[]
    if with_dates:
        where.append("event_date BETWEEN ? AND ?");params.extend((scope.start,scope.end))
    for col,v in (("category",scope.category),("product_id",scope.product_id),("region",scope.region)):
        if v:
            where.append(col+" = ?");params.append(v)
    return (" AND ".join(where) or "TRUE"),params
