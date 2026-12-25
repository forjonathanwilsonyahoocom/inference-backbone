import json
import os
import requests
from observability.metrics import MetricsWrapper
from fastapi import FastAPI
from pydantic import BaseModel

from contracts.inference_contracts.claim import Claim
from prometheus_client import start_http_server
from langchain_ollama import ChatOllama
from agent.telemetry import fetch_events, get_full_trace_file_names, assemble_report_from_files, ingest_episode
from agent.episode import extract_episode
from agent.materialize_structured import extract_structured

from typing import List, Optional
from agent.loop import handle_claims_extraction, handle_validation
from contracts.general_contracts.text_analysis import ReportForEpisodeExtraction
from contracts.inference_contracts.episode import Episode

METRICS = None #this global is instantiated during app startup, a reference is sent to the agent runtime

def init_metrics() -> MetricsWrapper:
    metrics = MetricsWrapper("validator-agent")
    return metrics
    
def get_ollama_config(model: str = None, model_context: int = None, model_temp: float = None, base_url: str = None) -> dict:
    # Default values based on create_llms defaults
    default_temp = 0.01
    default_num_ctx = 40960
    
    # Use provided base_url, fallback to ENV, then hardcoded default
    default_base_url = os.getenv("OLLAMA_URL", "http://10.42.0.192:11434")
    
    config = {
        "base_url": base_url if base_url is not None else default_base_url,
        "model": model if model is not None else os.getenv("GEN_MODEL", "gpt-oss:20b"),
        "temperature": model_temp if model_temp is not None else default_temp,
        "num_ctx": model_context if model_context is not None else default_num_ctx,
    }
    return config

def create_llms(config: dict) -> ChatOllama:
    llm = ChatOllama(
        model=config["model"],
        base_url=config["base_url"],
        temperature=config["temperature"],
        num_ctx=config["num_ctx"],
    )
    return llm
    
class ClaimsRequest(BaseModel):
    execution_id: str
    model: str = None
    model_context: int = None
    model_temp: float = None
    base_url: str = None

class ValidateRequest(BaseModel):
    execution_id: str
    model: str = None
    model_context: int = None
    model_temp: float = None
    base_url: str = None
    
class EpisodeRequest(BaseModel):
    execution_id: str
    model: str = None
    model_context: int = None
    model_temp: float = None
    base_url: str = None

class MaterializeStructured(BaseModel):
    model: Optional[str] = None
    temp: Optional[float] = None
    num_ctx: Optional[int] = None
    num_predict: Optional[int] = None
    base_url: Optional[str] = None
    prompt: Optional[str] = None
    type_name: str
    text: str

app = FastAPI()

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/materialize/structured")
async def make_episode_from_report(req: MaterializeStructured):

    result = await extract_structured(
        metrics=METRICS,
        req = req
    )
    return result

@app.post("/extract_claims")
async def extract_claims(req: ClaimsRequest):
    config = get_ollama_config(model=req.model, model_context=req.model_context, model_temp=req.model_temp, base_url=req.base_url)
    config["execution_id"] = req.execution_id
    llm = create_llms(config)
    
    final_answer_events = await fetch_events("final_answer", req.execution_id)
    task_events = await fetch_events("task", req.execution_id)
    # Assuming the first element contains the required content
    task_content = task_events[0].get("content", "No task content found.") if task_events else "No task content found."
    final_answer_content = final_answer_events[0].get("content", "No final answer content found.") if final_answer_events else "Might be done, appears to have exhausted turns or crashed."
    
    METRICS.clear_counters()
    user_content = f"TASK:\n{task_content}\n\nFINAL RESPONSE:\n{final_answer_content}"
    result = await handle_claims_extraction(
        config=config,
        metrics=METRICS,
        llm = llm, 
        user_content = user_content,
        execution_id = req.execution_id
    )
    return result
    
@app.post("/validate")
async def validate(req: ValidateRequest):
    config = get_ollama_config(model=req.model, model_context=req.model_context, model_temp=req.model_temp, base_url=req.base_url)
    config["execution_id"] = req.execution_id
    llm = create_llms(config)
    
    claim_events = await fetch_events("claim", req.execution_id)
    # Convert event dicts to Claim objects
    claims_list = [Claim(**e) for e in claim_events]
    
    result = await handle_validation(
        config=config,
        metrics=METRICS,
        llm = llm, 
        claims_list = claims_list,
        execution_id = req.execution_id
    )
    return result
    

@app.post("/make_episode")
async def make_episode(req: EpisodeRequest) -> Episode:
    file_names = await get_full_trace_file_names(req.execution_id)
    report = await assemble_report_from_files(file_names)
    config = get_ollama_config(model=req.model, model_context=req.model_context, model_temp=req.model_temp, base_url=req.base_url)
    config["execution_id"] = req.execution_id
    llm = create_llms(config)
    episode_llm = llm.with_structured_output(Episode)
    episode = await extract_episode(
        config=config,
        metrics=METRICS,
        llm = episode_llm, 
        req = report
    )
    await ingest_episode(config, req.execution_id, episode)
    
    return episode

@app.post("/make_episode_from_report")
async def make_episode_from_report(req: ReportForEpisodeExtraction):
    config = get_ollama_config()
    llm = create_llms(config)
    episode_llm = llm.with_structured_output(Episode)
    result = await extract_episode(
        config=config,
        metrics=METRICS,
        llm = episode_llm, 
        req = req
    )
    return result


# FastAPI startup hook
@app.on_event("startup")
def startup_event():
    global METRICS
    METRICS = init_metrics()
    operation_metric_labeler = METRICS.get_counter_message_labeler(
        "operation", "agent general activity"
    )
    METRICS.emit(operation_metric_labeler({"operation": "startup"}))
    start_http_server(8080)


# End of file
