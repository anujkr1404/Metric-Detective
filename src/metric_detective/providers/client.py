"""Explicit provider APIs with genuine function-call responses, bounded errors."""
from __future__ import annotations
from typing import Type
import httpx
import json
import re
from urllib.parse import quote
from pydantic import BaseModel, ValidationError
from ..config import Settings
from ..agents.contracts import Health

class ProviderError(Exception):
    def __init__(self,code,message,retryable=False):
        super().__init__(message)
        self.code,self.retryable=code,retryable

def _schema(cls):
    # Native tools accept these simple inline JSON schemas. Remove implementation metadata.
    def clean(obj):
        if isinstance(obj,list): return [clean(v) for v in obj]
        if isinstance(obj,dict):
            return {k:clean(v) for k,v in obj.items() if k not in { "title","default","additionalProperties","maxLength","maxItems"}}
        return obj
    return clean(cls.model_json_schema())

def _check(response):
    if response.status_code==429:
        raise ProviderError("rate_limited","Provider rate limit reached.",True)
    if response.status_code in (401,403):
        raise ProviderError("authentication","Provider rejected credentials or access.")
    if response.status_code>=500:
        raise ProviderError("provider_unavailable","Provider service unavailable.",True)
    if not response.is_success:
        raise ProviderError("configuration",f"Provider rejected the request (HTTP {response.status_code}). Check model and endpoint.")
    try: return response.json()
    except ValueError as e: raise ProviderError("bad_response","Provider returned invalid JSON.",True) from e

class ModelClient:
    def __init__(self, settings:Settings,transport=None):
        if settings.error: raise ProviderError("configuration",settings.error)
        self.settings=settings
        self.transport=transport

    def invoke(self,system,prompt,cls:Type[BaseModel],timeout:float):
        s=self.settings
        schema=_schema(cls)
        name="submit_result"
        usage={}
        try:
            with httpx.Client(timeout=httpx.Timeout(max(.1,min(timeout,25))),follow_redirects=False,transport=self.transport) as client:
                if s.provider=="gemini":
                    model=s.model.removeprefix("models/")
                    url="https://generativelanguage.googleapis.com/v1beta/models/"+quote(model,safe="") + ":generateContent"
                    payload={"systemInstruction":{"parts":[{"text":system}]},"contents":[{"role":"user","parts":[{"text":prompt}]}],
                        "tools":[{"functionDeclarations":[{"name":name,"description":"Submit the required typed result.","parameters":schema}]}],
                        "toolConfig":{"functionCallingConfig":{"mode":"ANY","allowedFunctionNames":[name]}},
                        "generationConfig":{"maxOutputTokens":1800}}
                    j=_check(client.post(url,headers={"x-goog-api-key":s.key},json=payload))
                    parts=j["candidates"][0]["content"]["parts"]
                    result=next(p["functionCall"]["args"] for p in parts if p.get("functionCall",{}).get("name")==name)
                    u=j.get("usageMetadata",{})
                    usage={"input":u.get("promptTokenCount",0),"output":u.get("candidatesTokenCount",0)}
                elif s.provider=="anthropic":
                    payload={"model":s.model,"max_tokens":1800,"system":system,"messages":[{"role":"user","content":prompt}],
                             "tools":[{"name":name,"description":"Submit typed result.","input_schema":schema}],
                             "tool_choice":{"type":"tool","name":name}}
                    j=_check(client.post("https://api.anthropic.com/v1/messages",headers={"x-api-key":s.key,"anthropic-version":"2023-06-01"},json=payload))
                    result=next(p["input"] for p in j["content"] if p.get("type")=="tool_use" and p.get("name")==name)
                    u=j.get("usage",{});usage={"input":u.get("input_tokens",0),"output":u.get("output_tokens",0)}
                else:
                    payload={"model":s.model,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],
                             "tools":[{"type":"function","function":{"name":name,"description":"Submit typed result.","parameters":schema}}],
                             "tool_choice":{"type":"function","function":{"name":name}},"max_tokens":1800}
                    j=_check(client.post(s.endpoint+"/chat/completions",headers={"Authorization":"Bearer "+s.key},json=payload))
                    tc=next(p["function"] for p in j["choices"][0]["message"]["tool_calls"] if p["function"]["name"]==name)
                    result=json.loads(tc["arguments"])
                    u=j.get("usage",{});usage={"input":u.get("prompt_tokens",0),"output":u.get("completion_tokens",0)}
        except ProviderError: raise
        except (httpx.TimeoutException,httpx.NetworkError) as exc:
            raise ProviderError("network","Provider request failed or timed out.",True) from exc
        except (KeyError,IndexError,TypeError,ValueError,StopIteration) as exc:
            raise ProviderError("invalid_structured_output","Model did not return the required function arguments.",True) from exc
        try:
            return cls.model_validate(result),usage
        except ValidationError as exc:
            raise ProviderError("invalid_structured_output","Model returned invalid structured arguments.",True) from exc

    def verify(self):
        answer,_=self.invoke("Return the health-check result only. No data is supplied.","Call submit_result with ready=true.",Health,min(self.settings.timeout,20))
        if not answer.ready: raise ProviderError("health_check","Model health check returned false.")
        return True
