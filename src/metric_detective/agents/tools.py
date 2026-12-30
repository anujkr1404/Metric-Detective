"""Bound, read-only tools; no arbitrary SQL, shell or mutation."""
from __future__ import annotations
import hashlib, json, math
from datetime import date
from dataclasses import asdict
import pandas as pd
import httpx
from ..analytics.sales import sales_summary, compare_periods, evidence_ids, previous_scope, product_contribution
from ..analytics.inventory import inventory_status
from ..analytics.procurement import compare_quotes,purchase_plan
from ..db import scope_rows
from .contracts import Evidence, Finding

AGENT_TOOLS = {"data_quality":["inspect_schema"],"sales":["sales_summary","compare_periods","product_contribution"],
               "inventory":["stock_status","dead_stock","reorder_plan"],"procurement":["compare_landed_cost","purchase_plan","public_search"]}
DEFAULT_TOOLS={"sales":"sales_summary","inventory":"stock_status","procurement":"compare_landed_cost","data_quality":"inspect_schema"}

def json_safe(v):
    if isinstance(v,dict): return {str(k):json_safe(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [json_safe(x) for x in v]
    if isinstance(v,date): return v.isoformat()
    if hasattr(v,"item"): return json_safe(v.item())
    if isinstance(v,float) and not math.isfinite(v): return None
    return v

def evidence(ds,scope,tool,actual,ids,formula):
    ids=list(dict.fromkeys(ids))
    digest=hashlib.sha256((ds.version+tool+json.dumps(scope.json(),sort_keys=True)).encode()).hexdigest()[:10]
    return Evidence(id="E-"+digest,tool=tool,dataset_version=ds.version,scope=scope.json(),record_ids=ids[:100],
                    row_count=len(ids),formula=formula,actual=json_safe(actual))

def run_tool(ds,scope,tool,settings=None,question="",timeout=15):
    if tool=="inspect_schema":
        result={"raw_rows":len(ds.raw),"valid_rows":len(ds.rows),"duplicates":ds.duplicate_count,
                "errors":sum(i.severity=="error" for i in ds.issues),"warnings":sum(i.severity=="warning" for i in ds.issues),
                "mapping":ds.mapping, "issue_examples":[asdict(i) for i in ds.issues[:12]]}
        ids=[r["record_id"] for r in ds.rows]
        formula="Deterministic CSV and record-type validation, duplicate handling, product resolution."
    elif tool=="sales_summary":
        result=sales_summary(ds,scope);ids=evidence_ids(ds,scope);formula="Net units = sales − returns; net revenue = units × realized price; gross profit = revenue − COGS."
    elif tool=="compare_periods":
        result=compare_periods(ds,scope);ids=evidence_ids(ds,scope)+evidence_ids(ds,previous_scope(scope));formula="Equal-length previous period; change = current − previous; change % = change / previous × 100."
    elif tool=="product_contribution":
        result=product_contribution(ds,scope).head(50).to_dict("records");ids=evidence_ids(ds,scope);formula="GROUP BY exact product and region, net sales and applicable COGS."
    elif tool in {"stock_status","dead_stock","reorder_plan"}:
        result=inventory_status(ds,scope)
        if tool=="dead_stock": result=[r for r in result if r["dead_stock"]]
        if tool=="reorder_plan": result=[r for r in result if r["order_qty"] is None or r["order_qty"]>0]
        ids=[i for row in result for i in row["evidence_ids"]]
        result=[{k:v for k,v in row.items() if k!="evidence_ids"} for row in result[:50]]
        formula=f"Snapshot + strictly subsequent movements; 60d in-stock velocity; demand × (lead + {scope.review_days}-day purchase cycle) + safety − on-hand, MOQ."
    elif tool=="compare_landed_cost":
        result=compare_quotes(ds,scope);ids=[i for row in result for i in row["evidence_ids"]]
        result=[{k:v for k,v in row.items() if k!="evidence_ids"} for row in result[:20]]
        formula="(quoted unit cost × exact qty + shipping + nonrecoverable fees)/qty; margin vs actual selling price."
    elif tool=="purchase_plan":
        result=purchase_plan(ds,scope);ids=[i for row in result for i in row["evidence_ids"]]
        result=[{k:v for k,v in row.items() if k!="evidence_ids"} for row in result[:50]]
        formula=f"Combine the {scope.review_days}-day reorder recommendation with a current, uniquely lowest landed-cost exact-quantity quote; otherwise request a fresh quote."
    elif tool=="public_search":
        # Optional, explicit opt-in and explicit query; snippets are untrusted and never treated as verified quotes.
        if not settings or not settings.search or settings.search_provider!="tavily" or not settings.search_key:
            raise ValueError("Live search disabled or not configured.")
        if not any(w in question.lower() for w in ("web","online","live search","internet")):
            raise ValueError("Live search requires an explicit online research request.")
        products={r["product_id"]:r for r in scope_rows(ds,scope,include_dates=False)}
        if len(products)!=1:
            raise ValueError("Select one product before public supplier research.")
        r=next(iter(products.values()))
        q=" ".join(str(r[k]) for k in ("product_name","brand","pack_size","unit","variant","region") if r[k])+" wholesale supplier price"
        with httpx.Client(timeout=min(timeout,15),follow_redirects=False) as client:
            resp=client.post("https://api.tavily.com/search",headers={"Authorization":"Bearer "+settings.search_key},
                             json={"query":q[:250],"max_results":3,"search_depth":"basic","include_answer":False})
            if not resp.is_success: raise ValueError(f"Search unavailable (HTTP {resp.status_code}).")
            result=[{"title":str(x.get("title",""))[:120],"url":str(x.get("url",""))[:500],"snippet":str(x.get("content",""))[:400],
                     "retrieved_date":date.today().isoformat(),"status":"unverified lead"} for x in resp.json().get("results",[])[:3]]
        ids=[];formula="Public web research leads only; not verified comparable supplier quotes."
    else: raise ValueError("Unrecognized tool.")
    return evidence(ds,scope,tool,result,ids,formula)

def findings_for(e:Evidence):
    x=e.actual
    values=[]
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(v,(int,float)) and not isinstance(v,bool):
                values.append(Finding(metric=k,value=v,unit="INR" if k in {"net_revenue","known_revenue","cogs","gross_profit","change"} else "%" if k.endswith("pct") else "",evidence_ids=[e.id]))
    elif isinstance(x,list):
        for row in x[:30]:
            if isinstance(row,dict):
                p=row.get("product_id","")
                for k in ("on_hand","order_qty","inventory_cost","daily_velocity","days_cover","best_supplier","revenue","gross_profit"):
                    if row.get(k) is not None:
                        values.append(Finding(metric=f"{p} {k}",value=row[k],evidence_ids=[e.id]))
    return values
