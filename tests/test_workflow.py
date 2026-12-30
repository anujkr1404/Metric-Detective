import re
from metric_detective.config import Settings
from metric_detective.db import default_scope
from metric_detective.workflow import investigate,Budget
from metric_detective.providers.client import ProviderError,ModelClient
from metric_detective.agents.contracts import Plan,ToolPlan,Interpretation,Health
import httpx,pytest

class Fake:
    def __init__(self,agents):self.agents=agents
    def invoke(self,system,prompt,cls,timeout):
        if cls is Plan: x=Plan(agents=self.agents,rationale="Test route")
        elif cls is ToolPlan:
            if "compare_landed_cost" in prompt.split("Scope is fixed")[0]:tools=["compare_landed_cost"]
            elif "stock_status" in prompt.split("Scope is fixed")[0]:tools=["stock_status"]
            else:tools=["sales_summary"]
            x=ToolPlan(tools=tools,rationale="Test tool selection")
        elif cls is Interpretation:
            ids=list(dict.fromkeys(re.findall(r"E-[a-f0-9]{10}",prompt)))
            x=Interpretation(evidence_ids=ids,explanation="Mock interpretation, not real model output.")
        else:raise AssertionError(cls)
        return x,{"input":10,"output":5}

CFG=Settings("gemini","mock","not-a-real-key")
def test_simple_route(example):
    r=investigate(example,default_scope(example),"How much sold last month?",CFG,Fake(["sales"]),quality_required=False)
    assert r["selected"]==["sales"] and r["status"]=="ok"
    assert {x["agent"] for x in r["results"]}=={"sales"}
    assert r["usage"]["model_calls"]==4 and r["usage"]["tool_calls"]==1

def test_complex_route_and_parallel_join(example):
    r=investigate(example,default_scope(example),"Why did revenue drop and what should we restock, from which supplier?",CFG,Fake(["sales","inventory","procurement"]))
    assert r["status"]=="ok"
    assert {x["agent"] for x in r["results"]}=={"data_quality","sales","inventory","procurement"}
    traces=[(x["agent"],x["action"]) for x in r["trace"]]
    assert traces.index(("procurement","select_tools"))>traces.index(("sales","interpret_evidence"))
    assert traces.index(("procurement","select_tools"))>traces.index(("inventory","interpret_evidence"))
    assert r["usage"]["model_calls"]==9 and r["usage"]["tool_calls"]==4

def test_failure_and_no_key(example):
    with pytest.raises(ValueError):investigate(example,default_scope(example),"Sales?",Settings(),Fake(["sales"]))
    class Failure:
        def invoke(self,*a,**kw):raise ProviderError("authentication","Rejected.")
    out=investigate(example,default_scope(example),"Sales?",CFG,Failure())
    assert out["status"]=="failed" and out["usage"]["model_calls"]==1

def test_repeat_and_budgets():
    b=Budget(Settings(max_agent_calls=1,max_tool_calls=1))
    b.take("model")
    with pytest.raises(ProviderError):b.take("model")
    b.take("tool","a")
    with pytest.raises(ProviderError) as exc:b.take("tool","a")
    assert exc.value.code=="duplicate_tool"

@pytest.mark.parametrize("provider",["gemini","anthropic","openai-compatible"])
def test_provider_request_contract(provider):
    def handler(req):
        body=__import__("json").loads(req.content)
        assert "tools" in body
        if provider=="gemini":
            assert req.headers["x-goog-api-key"]=="fixture"
            return httpx.Response(200,json={"candidates":[{"content":{"parts":[{"functionCall":{"name":"submit_result","args":{"ready":True}}}]}}]})
        if provider=="anthropic":
            assert req.headers["x-api-key"]=="fixture"
            return httpx.Response(200,json={"content":[{"type":"tool_use","name":"submit_result","input":{"ready":True}}]})
        assert req.headers["authorization"]=="Bearer fixture"
        return httpx.Response(200,json={"choices":[{"message":{"tool_calls":[{"function":{"name":"submit_result","arguments":"{\"ready\": true}"}}]}}]})
    cfg=Settings(provider,"test","fixture","https://example.invalid/v1" if provider=="openai-compatible" else "")
    assert ModelClient(cfg,httpx.MockTransport(handler)).verify()
