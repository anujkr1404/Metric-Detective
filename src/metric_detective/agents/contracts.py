"""Typed execution and evidence contracts."""
from typing import Literal, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import date

class StrictModel(BaseModel):
    model_config=ConfigDict(extra="forbid")

class Plan(StrictModel):
    agents:list[Literal["sales","inventory","procurement"]]=Field(max_length=3)
    rationale:str=Field(max_length=400)
    clarification:str=Field(default="",max_length=300)
    date_start:str=Field(default="",max_length=10)
    date_end:str=Field(default="",max_length=10)
    product_id:str=Field(default="",max_length=120)

class ToolPlan(StrictModel):
    tools:list[str]=Field(max_length=4)
    rationale:str=Field(max_length=400)

class Interpretation(StrictModel):
    evidence_ids:list[str]=Field(max_length=12)
    explanation:str=Field(max_length=1200)
    limitations:list[str]=Field(default_factory=list,max_length=5)

class Health(StrictModel):
    ready:bool

class Evidence(StrictModel):
    id:str
    tool:str
    dataset_version:str
    scope:dict[str,Any]
    record_ids:list[str]
    row_count:int
    formula:str
    actual:Any

class Finding(StrictModel):
    metric:str
    value:Any
    unit:str=""
    evidence_ids:list[str]

class AgentResult(StrictModel):
    agent:Literal["orchestrator","data_quality","sales","inventory","procurement"]
    dataset_version:str
    task_id:str
    status:Literal["ok","partial","needs_clarification","failed"]
    scope:dict[str,Any]
    findings:list[Finding]=Field(default_factory=list)
    evidence:list[Evidence]=Field(default_factory=list)
    recommendations:list[str]=Field(default_factory=list)
    limitations:list[str]=Field(default_factory=list)
    explanation:str=""
    error_code:str|None=None
