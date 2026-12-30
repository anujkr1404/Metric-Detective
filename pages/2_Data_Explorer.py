import streamlit as st
from metric_detective.ui import page,set_dataset,df,section
from metric_detective.ingest import COLUMNS
ds,cfg,verified=page("Data Explorer","🔎","Inspect the source records, normalized analytical tables, and validation coverage.")
section("01","Data health","Review record counts and validation status at a glance.")
cols=st.columns(4)
for c,k,v in zip(cols,["Raw rows","Validated","Errors","Duplicates"],[len(ds.raw),len(ds.rows),sum(i.severity=="error" for i in ds.issues),ds.duplicate_count]):
    c.metric(k,v)
section("02","Explore the dataset","Search products and inspect each normalized data table.")
tab1,tab2,tab3,tab4,tab5=st.tabs(["Raw CSV","Catalog","Sales","Inventory","Suppliers"])
with tab1:st.dataframe(ds.raw,hide_index=True,width="stretch")
with tab2:
    q=st.text_input("Search products")
    view=ds.catalog
    if q:view=view[view.astype(str).apply(lambda row:row.str.contains(q,case=False,regex=False).any(),axis=1)]
    st.dataframe(view,hide_index=True,width="stretch")
with tab3:st.dataframe(ds.table({"sale","return"}),hide_index=True,width="stretch")
with tab4:st.dataframe(ds.table({"inventory_snapshot","stock_receipt","sale","return"}),hide_index=True,width="stretch")
with tab5:st.dataframe(ds.table({"supplier_quote"}),hide_index=True,width="stretch")
section("03","Schema mapping","Review and resolve column mappings.")
st.dataframe(df([{"source_header":k,"mapped_field":v,"recognized":v in COLUMNS} for k,v in ds.mapping.items()]),hide_index=True,width="stretch")
with st.expander("Correct unrecognized header aliases (session-local)"):
    unknown=[k for k,v in ds.mapping.items() if v not in COLUMNS]
    if not unknown:st.caption("No unrecognized columns.")
    else:
        choices={k:st.selectbox(k,["Ignore"]+COLUMNS,key="map_"+k) for k in unknown}
        if st.button("Apply mapping"):
            try:
                mapping=st.session_state.mapping_override|{k:v for k,v in choices.items() if v!="Ignore"}
                set_dataset(st.session_state.dataset_bytes,ds.source,mapping,st.session_state.product_overrides);st.rerun()
            except ValueError as e:st.error(str(e))
section("04","Validation & corrections","See issues and resolve ambiguous product identities.")
if not ds.issues:st.success("No validation issues.")
else:
    st.dataframe(ds.issues_frame,hide_index=True,width="stretch")
    ambiguous=[i for i in ds.issues if i.reason.startswith("Ambiguous product; choose: ")]
    if ambiguous:
        with st.expander("Resolve ambiguous product IDs"):
            chosen={}
            for item in ambiguous[:20]:
                opts=item.reason.split(": ",1)[1].split(", ")
                chosen[item.record_id]=st.selectbox(item.record_id,[""]+opts,key="resolve_"+item.record_id)
            if st.button("Confirm selected product identities"):
                overrides=st.session_state.product_overrides|{k:v for k,v in chosen.items() if v}
                set_dataset(st.session_state.dataset_bytes,ds.source,st.session_state.mapping_override,overrides);st.rerun()
st.caption("Conflicting IDs, invalid quantities and unmatched returns are quarantined. Missing prices/costs keep known units but limit monetary totals.")
