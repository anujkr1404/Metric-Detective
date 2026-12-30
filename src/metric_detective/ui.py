"""Shared Streamlit UI and isolated session state."""
from pathlib import Path
from datetime import timedelta
import pandas as pd
import streamlit as st
from .config import load_settings
from .ingest import parse_csv
from .db import Scope,default_scope
from .providers.client import ModelClient,ProviderError

ROOT=Path(__file__).resolve().parents[2]
SAMPLE=ROOT/"data"/"sample_data.csv"

def set_dataset(data,source,mapping=None,products=None):
    ds=parse_csv(data,source,mapping,products)
    st.session_state.dataset=ds
    st.session_state.dataset_bytes=data
    st.session_state.mapping_override=mapping or {}
    st.session_state.product_overrides=products or {}
    st.session_state.pop("investigation",None)
    st.session_state.pop("validated_agent_version",None)
    st.session_state.pop("active_scope",None)
    for key in ("range","category","product","region"):
        st.session_state.pop(key,None)
    return ds

def init():
    if "dataset" not in st.session_state:
        set_dataset(SAMPLE.read_bytes(),"Synthetic sample")
    return st.session_state.dataset

def page(title,icon):
    st.set_page_config(page_title=title+" | Metric Detective",page_icon=icon,layout="wide")
    st.markdown("""<style>
[data-testid="stMetric"] {background: rgba(83,107,146,.075); padding: 1rem 1.15rem; border: 1px solid rgba(111,140,180,.18); border-radius: 12px;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(111,140,180,.15);}
[data-testid="stAppViewContainer"] .block-container {padding-top: 2rem; max-width: 1450px;}
</style>""",unsafe_allow_html=True)
    ds=init();cfg=load_settings()
    verified=st.session_state.get("verified_signature")==cfg.signature and cfg.configured
    st.sidebar.title("Metric Detective")
    st.sidebar.caption("AUTONOMOUS BUSINESS ANALYST")
    st.sidebar.info("LIVE AGENT MODE" if verified else "DEMO MODE")
    st.sidebar.caption(f"{ds.source} • {len(ds.rows)} valid records")
    if verified:
        st.sidebar.caption(cfg.provider+" / "+cfg.model)
    else:
        st.sidebar.caption("Deterministic analytics only. No AI agents or API calls.")
    if cfg.configured and not verified:
        if st.sidebar.button("Verify model connection"):
            try:
                ModelClient(cfg).verify()
                st.session_state.verified_signature=cfg.signature
                st.session_state.pop("provider_error",None)
                st.rerun()
            except ProviderError as exc:
                st.session_state.provider_error=str(exc)
                st.sidebar.error(str(exc))
        if st.session_state.get("provider_error"):
            st.sidebar.error(st.session_state.provider_error)
    if verified:
        st.success("LIVE AGENT MODE · verified model connection. Agent runs are initiated only by your questions.",icon="🟢")
    else:
        st.info("DEMO MODE · sample CSV and deterministic analytics only; AI agents are not active.",icon="ℹ️")
    return ds,cfg,verified

def filters(ds):
    sc=default_scope(ds)
    if "range" not in st.session_state:
        st.session_state.range=(max(sc.start,sc.end-timedelta(days=29)),sc.end)
    cats=sorted({r["category"] for r in ds.rows if r["category"]})
    products={r["product_id"]:r["product_name"]+" "+str(r["variant"])+" ("+r["product_id"]+")" for r in ds.catalog.to_dict("records")}
    regions=sorted({r["region"] for r in ds.rows if r["region"]})
    cols=st.columns([2,1,2,1])
    with cols[0]: d=st.date_input("Date range",key="range",min_value=sc.start,max_value=sc.end)
    with cols[1]: cat=st.selectbox("Category",[""]+cats,format_func=lambda v:v or "All categories",key="category")
    with cols[2]: pid=st.selectbox("Product",[""]+list(products),format_func=lambda v:products.get(v,"All products"),key="product")
    with cols[3]: region=st.selectbox("Region",[""]+regions,format_func=lambda v:v or "All regions",key="region")
    if not isinstance(d,(list,tuple)) or len(d)!=2:
        st.warning("Select a start and end date.");st.stop()
    scope=Scope(d[0],d[1],cat,pid,region)
    st.session_state.active_scope=scope
    return scope

def current_scope(ds): return st.session_state.get("active_scope",default_scope(ds))

def df(records):return pd.DataFrame(records) if not isinstance(records,pd.DataFrame) else records

def safe_display(text):
    # Model/input text rendered without HTML. Avoid interpreting arbitrary model markdown links.
    st.text(str(text))
