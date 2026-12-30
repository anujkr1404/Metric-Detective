from streamlit.testing.v1 import AppTest
import pytest
from pathlib import Path

@pytest.mark.parametrize("file",["app.py","pages/2_Data_Explorer.py","pages/3_Reports.py"])
def test_demo_pages_without_key(file,monkeypatch):
    for k in ("GOOGLE_API_KEY","ANTHROPIC_API_KEY","OPENAI_COMPATIBLE_API_KEY"):
        monkeypatch.delenv(k,raising=False)
    # Fail test if live model ever gets called in demo mode.
    def fail(*a,**kw):raise AssertionError("External model called in Demo Mode")
    monkeypatch.setattr("metric_detective.providers.client.ModelClient.invoke",fail)
    at=AppTest.from_file(Path(__file__).resolve().parents[1] / file,default_timeout=25).run()
    assert not at.exception
    assert any("DEMO MODE" in msg.value for msg in at.info)

def test_purchase_frequency_updates_scope():
    at=AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py",default_timeout=25).run()
    selector=next(w for w in at.selectbox if w.label=="Purchase frequency")
    selector.set_value("Quarterly").run()
    assert not at.exception
    assert at.session_state["active_scope"].review_days==90
    assert any("longer than the 60-day" in w.value for w in at.warning)

def test_demo_questions_visible_but_live_disabled():
    at=AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py",default_timeout=25).run()
    q=next(w for w in at.selectbox if w.label=="Try an example question")
    assert "Which products are dead stock?" in q.options
    assert next(b for b in at.button if b.label=="Run live investigation").disabled
