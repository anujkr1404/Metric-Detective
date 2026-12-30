import streamlit as st
from metric_detective.ui import page,current_scope,safe_display
from metric_detective.reporting import deterministic_report,live_report
ds,cfg,verified=page("Reports","📝")
st.title("Reports")
st.caption("Export the current session's evidence and recommendations. No report triggers purchases.")
scope=current_scope(ds)
report=st.session_state.get("investigation")
default=deterministic_report(ds,scope)
tab1,tab2=st.tabs(["Deterministic report","Latest live investigation"])
with tab1:
    st.download_button("Download Markdown report",default,file_name="metric-detective-report.md",mime="text/markdown",type="primary")
    safe_display(default)
with tab2:
    if report and report["dataset_version"]==ds.version:
        out=live_report(report)
        st.download_button("Download live report",out,file_name="metric-detective-investigation.md",mime="text/markdown")
        safe_display(out)
    else:st.info("No live investigation in this session. Use the question box on Analytics after verifying a model.")
