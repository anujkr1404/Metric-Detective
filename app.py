"""Streamlit dashboard and live AI assistant."""
import streamlit as st
import pandas as pd
import plotly.express as px
from metric_detective.ui import page,set_dataset,SAMPLE,filters,df,safe_display,section,chart,PALETTE,STATUS_COLORS
from metric_detective.analytics.sales import sales_summary,compare_periods,trend,product_contribution
from metric_detective.analytics.inventory import inventory_status
from metric_detective.analytics.procurement import compare_quotes,purchase_plan
from metric_detective.reporting import money
from metric_detective.providers.client import ModelClient,ProviderError
from metric_detective.workflow import investigate

ds,cfg,verified=page("Analytics & AI Assistant","📊","Your evidence-first workspace for sales, inventory, and smarter buying decisions.")
with st.expander("Dataset controls • load or replace CSV",expanded=False):
    left,right=st.columns([1,2])
    with left:
        st.caption("Start with a realistic, synthetic retail scenario.")
        if st.button("Load sample data",type="primary"):
            set_dataset(SAMPLE.read_bytes(),"Synthetic sample");st.rerun()
    with right:
        upload=st.file_uploader("Upload a combined CSV",type=["csv"],help="Use the documented canonical record format. For this demo, use synthetic data only.")
        if upload and st.button("Validate and load upload"):
            try:set_dataset(upload.getvalue(),"Uploaded CSV");st.rerun()
            except ValueError as e:st.error(str(e))
st.caption(f"📁 {ds.source}  ·  {len(ds.rows)} validated / {len(ds.raw)} raw records  ·  {len(ds.issues)} quality flags  ·  dataset {ds.version}")
section("01","Business overview","Filter the dataset and track the five essential business metrics.")
scope=filters(ds)
s=sales_summary(ds,scope);prev=compare_periods(ds,scope);stock=inventory_status(ds,scope);quotes=compare_quotes(ds,scope)
cols=st.columns(5)
for c,label,value in zip(cols,["Net sales","Gross profit","Gross margin","Net units sold","Out-of-stock products"],
                          [money(s["net_revenue"]),money(s["gross_profit"]),("—" if s["gross_margin_pct"] is None else f"{s['gross_margin_pct']:.1f}%"),f"{s['net_units']:g}",sum(r["status"]=="out of stock" for r in stock)]):
    c.metric(label,value)
if s["price_coverage"]<s["record_count"] or s["cost_coverage"]<s["record_count"]:
    st.warning(f"Monetary coverage: prices {s['price_coverage']}/{s['record_count']}, costs {s['cost_coverage']}/{s['record_count']}. Unknown totals are not imputed.")
if prev["change"] is not None:
    st.caption(f"Equal-length previous period: {money(prev['previous']['net_revenue'])} → {money(s['net_revenue'])}; change {money(prev['change'])} ({prev['change_pct']}%).")
else:
    st.caption("Previous-period comparison unavailable: missing observed time or monetary coverage.")
section("02","Sales performance","See the trends and product contributions driving revenue.")
l,r=st.columns(2)
with l, st.container(border=True):
    st.subheader("Sales over time")
    ts=trend(ds,scope)
    if not ts.empty:
        fig=px.line(ts,x="date",y="revenue",markers=True,labels={"revenue":"Net sales (INR)","date":"Date"},color_discrete_sequence=[PALETTE[0]])
        fig.update_traces(line=dict(width=3),marker=dict(size=7),fill="tozeroy",fillcolor="rgba(37,99,235,.09)",hovertemplate="%{x|%d %b %Y}<br>Net sales: ₹%{y:,.2f}<extra></extra>")
        fig.update_yaxes(tickprefix="₹",tickformat=",.0f")
        st.plotly_chart(chart(fig),width="stretch")
        st.caption("Hover over a point for exact sales. Only recorded dates are shown.")
    else: st.info("No sales in this selection.")
with r, st.container(border=True):
    st.subheader("Revenue by product")
    contrib=product_contribution(ds,scope)
    if not contrib.empty:
        # Do not combine similarly named variants or silently sum incomplete revenue.
        grouped=contrib.groupby(["product_id","product_name"],as_index=False).agg(revenue=("revenue",lambda values: values.sum() if values.notna().all() else float("nan")))
        catalog=ds.catalog.set_index("product_id").to_dict("index")
        def product_label(row):
            prod=catalog.get(row["product_id"],{})
            details=" ".join(str(prod.get(k,"") or "") for k in ("pack_size","unit","variant")).strip()
            return f"{row['product_name']} {details} ({row['product_id']})".replace("  "," ").strip()
        grouped["label"]=grouped.apply(product_label,axis=1)
        known=grouped.dropna(subset=["revenue"]).sort_values("revenue",ascending=False).head(10)
        if not known.empty:
            known=known.sort_values("revenue")
            fig=px.bar(known,x="revenue",y="label",color="label",orientation="h",color_discrete_sequence=PALETTE,labels={"revenue":"Net sales","label":""})
            fig.update_traces(texttemplate="₹%{x:,.0f}",textposition="auto",hovertemplate="%{y}<br>Net sales: ₹%{x:,.2f}<extra></extra>")
            fig.update_layout(showlegend=False)
            fig.update_xaxes(tickprefix="₹",tickformat=",.0f")
            st.plotly_chart(chart(fig,max(320,40*len(known)+80)),width="stretch")
            st.caption("Top 10 product variants by known net revenue. Hover for exact amounts.")
        else:st.info("Revenue is unknown for all products in this selection.")
        if grouped["revenue"].isna().any():st.caption("Products with incomplete price coverage are excluded from this chart.")
    else:st.info("No product contributions.")
section("03","Inventory health & restocking","Know what needs replenishment and what is sitting unsold.")
st.caption(f"60-day observed stock history · supplier lead time · {scope.review_days}-day purchase cycle · 2-unit safety stock when demand exists.")
st.info("Suggested order = expected sales during delivery time and your purchase cycle + safety buffer − current stock, rounded up and adjusted for supplier minimums. Recommendations are estimates, not orders.")
if scope.review_days>60:
    st.warning("Your purchase cycle is longer than the 60-day sales history window. Treat the estimate as illustrative and review seasonal demand before buying.")
inv=df(stock)
if not inv.empty:
    c1,c2=st.columns([1,2])
    with c1, st.container(border=True):
        st.subheader("Stock status")
        status_counts=inv.groupby("status",as_index=False).size().rename(columns={"size":"items"})
        labels={"healthy":"Healthy","out of stock":"Out of stock","low stock":"Low stock","dead stock":"Dead stock","slow moving":"Slow moving","unknown":"Unknown"}
        status_counts["label"]=status_counts["status"].map(labels).fillna(status_counts["status"])
        color_map={labels.get(k,k):v for k,v in STATUS_COLORS.items()}
        fig=px.bar(status_counts,x="items",y="label",color="label",orientation="h",color_discrete_map=color_map,labels={"items":"Product-location count","label":""})
        fig.update_traces(texttemplate="%{x:.0f}",textposition="auto",hovertemplate="%{y}: %{x} product locations<extra></extra>")
        fig.update_layout(showlegend=False)
        fig.update_xaxes(dtick=1)
        st.plotly_chart(chart(fig,320),width="stretch")
        st.caption("Red = out of stock, amber = low stock, purple = dead stock, teal = healthy.")
    with c2, st.container(border=True):
        st.caption("Inventory recommendations by item")
        st.dataframe(inv[["product_id","product_name","region","on_hand","status","daily_velocity","days_cover","order_qty","inventory_cost"]],hide_index=True,width="stretch",column_config={"product_id":"ID","product_name":"Product","region":"Region","on_hand":"In stock","status":"Status","daily_velocity":st.column_config.NumberColumn("Daily sales rate",format="%.2f"),"days_cover":st.column_config.NumberColumn("Days of stock",format="%.1f"),"order_qty":"Suggested order","inventory_cost":st.column_config.NumberColumn("Value in stock",format="₹%.2f")})
else:st.info("No stock history for this selection.")
section("04","Supplier economics","Compare like-for-like quotes by landed unit cost and projected margin.")
st.caption("Preferred means the uniquely lowest landed unit cost among recent complete quotes for the same product, region and quoted quantity. Quotes older than 30 days relative to the selected end date require reconfirmation.")
flat=[{"product_id":r["product_id"],"region":r["region"],"quantity":r["quote_quantity"],"supplier":o["supplier"],"landed_unit_cost":o["landed_unit_cost"],"projected_margin_pct":o["projected_margin_pct"],"preferred":o["supplier"]==r["best_supplier"],"quote_date":o["quote_date"],"quote_age_days":o["quote_age_days"],"quote_status":o["quote_status"],"source":o["source"]} for r in quotes for o in r["offers"]]
if flat:
    with st.container(border=True):
        st.dataframe(df(flat),hide_index=True,width="stretch",column_config={"preferred":st.column_config.CheckboxColumn("Preferred"),"landed_unit_cost":st.column_config.NumberColumn("Landed unit cost",format="₹%.2f"),"projected_margin_pct":st.column_config.NumberColumn("Projected margin (%)",format="%.1f%%")})
else:st.info("No comparable supplier quote data.")
with st.container(border=True):
    st.subheader("Consolidated purchase recommendations")
    st.caption("An estimated order cost is shown only when a current comparable quote matches the exact recommended quantity. No quote scaling or actual purchasing.")
    plans=purchase_plan(ds,scope,stock,quotes)
    if plans:
        frame=df(plans).drop(columns=["evidence_ids"])
        st.dataframe(frame,hide_index=True,width="stretch",column_config={"product_id":"ID","product_name":"Product","purchase_cycle_days":"Cycle days","stock_on_hand":"Stock","status":"Stock status","suggested_quantity":"Suggested order","preferred_supplier":"Preferred supplier","estimated_landed_cost":st.column_config.NumberColumn("Estimated total landed cost",format="₹%.2f"),"quote_date":"Quote date","next_step":"Next step"})
    else:st.success("No positive purchase quantity identified for this selection.")
section("05","Ask the business analyst","Investigate the numbers using the five-agent workflow when a model is connected.")
prompts=["Why did revenue fall and what should I reorder, from which supplier?","How much revenue did we make?","Which products are dead stock?","Which supplier improves gross margin?"]
choice=st.selectbox("Try an example question",[""]+prompts)
question=st.text_area("Your question",value=choice,max_chars=1500,placeholder="Ask about your sales, inventory, or suppliers…")
if not verified:
    st.warning("Live AI is disabled. You can preview example questions, but no agents run until a model connection is verified.")
    st.button("Run live investigation",type="primary",disabled=True)
    with st.expander("How to enable Live Agent Mode"):
        st.code("cp .env.example .env\n# Edit provider, model, matching API key and endpoint if required\nuv run streamlit run app.py",language="bash")
else:
    if st.button("Run live investigation",type="primary",disabled=not question.strip()):
        try:
            with st.spinner("Executing bounded agent graph…"):
                report=investigate(ds,scope,question,cfg,ModelClient(cfg),quality_required=st.session_state.get("validated_agent_version")!=ds.version)
            if report["dataset_version"]==st.session_state.dataset.version:
                st.session_state.investigation=report
                if any(r["agent"]=="data_quality" and r["status"] in ("ok","partial") and r["evidence"] for r in report["results"]):
                    st.session_state.validated_agent_version=ds.version
                if any(e["status"] in {"authentication","configuration"} for e in report["trace"]):
                    st.session_state.pop("verified_signature",None)
                    st.session_state.provider_error="Live provider unavailable. Deterministic analytics remain available."
                    st.rerun()
        except (ProviderError,ValueError) as e:st.error(str(e))
report=st.session_state.get("investigation")
if report and report["dataset_version"]==ds.version:
    st.subheader("Latest live investigation")
    if report.get("requested_scope",report["scope"])!=scope.json():
        st.warning("Previous investigation used different filters. Its original results are shown for reference; rerun for current filters.")
    st.caption(f"Status: {report['status']} · dataset {report['dataset_version']} · scope {report['scope']}")
    safe_display(report["answer"])
    for res in report["results"]:
        with st.expander(f"{res['agent'].replace('_',' ').title()} · {res['status']}"):
            safe_display(res["explanation"])
            for e in res["evidence"]:
                st.caption(f"{e['id']} | {e['tool']} | {e['row_count']} source rows")
                st.json(e["actual"],expanded=False)
                st.caption("Source IDs: "+", ".join(e["record_ids"]))
            for lim in res["limitations"]:st.warning(lim)
    with st.expander("Actual execution trace and usage"):
        st.dataframe(df(report["trace"]),hide_index=True,width="stretch")
        st.json(report["usage"])
