"""Shared Streamlit UI and isolated session state."""
from pathlib import Path
from datetime import timedelta
import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError
from .config import load_settings
from .ingest import parse_csv
from .db import Scope,default_scope
PURCHASE_CYCLES={"Daily":1,"Weekly":7,"Every two weeks":14,"Monthly":30,"Quarterly":90,"Half-yearly":180,"Annually":365}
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

def page(title,icon,subtitle=""):
    st.set_page_config(page_title=title+" | Metric Detective",page_icon=icon,layout="wide")
    st.markdown("""<style>
:root { --md-ink: #172b4d; --md-muted: #526783; --md-line: #dbe5f0; --md-accent: #2563eb; }
[data-testid="stAppViewContainer"] {background: radial-gradient(ellipse at 91% 5%,#cdeefe 0%,transparent 44%),radial-gradient(ellipse at 18% 47%,#e9ddff 0%,transparent 44%),radial-gradient(ellipse at 80% 90%,#c8f3e9 0%,transparent 40%),linear-gradient(135deg,#f0f5ff,#f5f0ff 55%,#edfcf9); background-attachment:fixed;}
[data-testid="stHeader"] {background:rgba(237,246,255,.85);}
[data-testid="stAppViewContainer"] .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1440px;}
[data-testid="stSidebar"] {background: linear-gradient(170deg,#dbeafe 0%,#eae5fb 57%,#d9f7ee 100%); border-right: 1px solid #d8e3f5;}
[data-testid="stSidebarNav"] a, [data-testid="stPageLink"] a {border-radius: 10px; margin: 3px 6px; padding: .4rem .65rem;}
[data-testid="stSidebarNav"] a:hover, [data-testid="stPageLink"] a:hover {background: #dce9ff;}
[data-testid="stSidebarNav"] a[aria-current="page"], [data-testid="stPageLink"] a[aria-current="page"] {background: #dbeafe; color:#1d4ed8; font-weight:700;}
[data-testid="stMetric"] {min-height: 105px; min-width:0; padding: 1rem .9rem; border: 1px solid var(--md-line); border-top: 4px solid #2563eb; border-radius: 15px; background: #fff; box-shadow: 0 5px 18px rgba(30,64,175,.055);}
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {border-top-color:#0f9f82;}
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {border-top-color:#7c3aed;}
[data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {border-top-color:#e59a19;}
[data-testid="stHorizontalBlock"] > div:nth-child(5) [data-testid="stMetric"] {border-top-color:#e35770;}
[data-testid="stMetricLabel"] {color:var(--md-muted); font-weight: 650;}
[data-testid="stMetricValue"] {font-size: clamp(1.35rem, 2.4vw, 2.05rem);}
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button {border-radius: 10px; font-weight: 650;}
[data-testid="stExpander"] details {border-color:var(--md-line); border-radius:12px; background:rgba(255,255,255,.7);}
[data-testid="stAlert"] {border-radius: 12px;}
[data-testid="stDataFrame"] {border-radius:12px; overflow:hidden;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--md-line); border-radius:16px; background:rgba(255,255,255,.7);}
.md-hero {position: relative; overflow: hidden; padding: 1.65rem 1.8rem; margin-bottom: .35rem; border-radius: 19px; background: linear-gradient(118deg,#14284b 0%,#1f4f96 60%,#087e8b 100%); color:#fff;}
.md-hero:after {content:"";pointer-events:none;position:absolute;right:-60px;top:-130px;width:340px;height:340px;border:1px solid rgba(255,255,255,.17);border-radius:50%;box-shadow:0 0 0 25px rgba(255,255,255,.05),0 0 0 55px rgba(255,255,255,.03);}
.md-hero .eyebrow {font-size:.72rem; letter-spacing:.17em; font-weight:700; color:#b9e9ff; text-transform: uppercase;}
.md-hero h1 {color:white !important; font-size:clamp(1.6rem,3.25vw,2.6rem); line-height:1.12; margin:.48rem 0 .45rem; padding:0;}
.md-hero p {font-size:1rem; max-width:740px; color:#e2eefa; margin:0;}
.md-section {display:flex;align-items:center;gap:.7rem;margin:1.3rem 0 .35rem; color:var(--md-ink);}
.md-section .md-number {display:inline-flex;align-items:center;justify-content:center;background:#e7efff;color:#2058ba;font-size:.76rem;font-weight:800;border-radius:10px;min-width:2.25rem;height:2rem;}
.md-section h2 {font-size:1.35rem;margin:0;padding:0;letter-spacing:-.02em;}
.md-section p {font-size:.85rem;margin:0;color:var(--md-muted);}
.md-foot {color:#627b99;font-size:.77rem;letter-spacing:.065em;margin-top:1.2rem;}
@media(max-width:700px){.md-hero{padding:1.15rem}.md-hero:after{display:none}}
</style>""",unsafe_allow_html=True)
    ds=init();cfg=load_settings()
    verified=st.session_state.get("verified_signature")==cfg.signature and cfg.configured
    st.sidebar.title("Metric Detective")
    st.sidebar.caption("AUTONOMOUS BUSINESS ANALYST")
    try:
        st.sidebar.page_link("app.py",label="Analytics & Assistant",icon="📊")
        st.sidebar.page_link("pages/2_Data_Explorer.py",label="Data Explorer",icon="🔎")
        st.sidebar.page_link("pages/3_Reports.py",label="Reports",icon="📝")
    except StreamlitPageNotFoundError:
        # Individually executed page scripts have no multi-page entrypoint.
        st.sidebar.caption("Run app.py for full navigation.")
    st.sidebar.divider()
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
    hero(title, subtitle)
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
    old_review=st.session_state.get("purchase_review_days",7)
    cycle_options=list(PURCHASE_CYCLES)
    current_label=next((k for k,v in PURCHASE_CYCLES.items() if v==old_review),"Weekly")
    purchase_cycle=st.selectbox("Purchase frequency",cycle_options,index=cycle_options.index(current_label),help="How often do you place purchase orders? Longer cycles require more stock to cover the time until the next purchase.")
    review=PURCHASE_CYCLES[purchase_cycle]
    if review!=old_review:
        st.session_state.pop("investigation",None)
    st.session_state.purchase_review_days=review
    scope=Scope(d[0],d[1],cat,pid,region,review)

    st.session_state.active_scope=scope
    return scope

def current_scope(ds): return st.session_state.get("active_scope",default_scope(ds))

def df(records):return pd.DataFrame(records) if not isinstance(records,pd.DataFrame) else records

def safe_display(text):
    # Model/input text rendered without HTML. Avoid interpreting arbitrary model markdown links.
    st.text(str(text))

# UI-only presentation helpers; never pass model or uploaded CSV text to these HTML components.
from html import escape
def hero(title,subtitle):
    st.markdown(f'<div class="md-hero"><div class="eyebrow">Metric Detective / Business Intelligence</div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',unsafe_allow_html=True)

def section(number,title,subtitle=""):
    st.markdown(f'<div class="md-section"><span class="md-number">{escape(number)}</span><div><h2>{escape(title)}</h2><p>{escape(subtitle)}</p></div></div>',unsafe_allow_html=True)

PALETTE=["#2563EB","#0D9488","#8B5CF6","#F59E0B","#E76F88","#38BDF8","#4F46E5"]
STATUS_COLORS={"healthy":"#0D9488","out of stock":"#E34B63","low stock":"#E59A19","dead stock":"#7C3AED","slow moving":"#F59E0B","unknown":"#94A3B8"}

def chart(fig,height=320):
    """Consistent, legible charts without changing analytical data."""
    fig.update_layout(height=height, margin=dict(l=8,r=8,t=15,b=12), paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(color="#405674",family="Arial"),legend=dict(orientation="h",yanchor="top",y=-0.23,xanchor="left",x=0,title_text=""),hoverlabel=dict(bgcolor="#132848",font_color="#ffffff"))
    fig.update_xaxes(showgrid=False,automargin=True,showline=True,linecolor="#DCE7F1")
    fig.update_yaxes(gridcolor="#E7EDF5",zerolinecolor="#DCE7F1",automargin=True)
    return fig
