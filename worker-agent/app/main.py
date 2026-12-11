from typing import Tuple, List
from pydantic import BaseModel

from langchain_ollama import ChatOllama

from prometheus_client import start_http_server
from fastapi import FastAPI

from agent.loop import run_agent
from agent.models import materialize_agent_request, Iteration
from contracts.inference_contracts.worker_agent_request import AgentRequest, AgentRequestExtended, AgentRequestInfoLimiter
from observability.metrics import MetricsWrapper

from toolbox.util import init_workspace
from toolbox.web_search import web_search
from toolbox.web_fetch import web_fetch
from toolbox.search_file import search_file
from toolbox.list_files import list_files
from toolbox.read_file import read_file
from toolbox.write_file import write_file
from toolbox.edit_file import edit_file
from toolbox.run_command import run_command
from toolbox.run_in_workspace import run_in_workspace
from toolbox.analyze_workspace import analyze_workspace
from toolbox.assess_result import AssessResultWrapper
from toolbox.search_history import SearchHistoryWrapper
from toolbox.search_info import search_info
from toolbox.propose_relationship import propose_relationship
from toolbox.search_limited_info import SearchLimitedInfoWrapper
from toolbox.form_graph_edge import FormGraphEdgeWrapper


from contracts.inference_contracts.agent_state import AgentState

METRICS = None #this global is instantiated during app startup, a reference is sent to the agent runtime
    
def init_metrics() -> MetricsWrapper:
    metrics = MetricsWrapper("worker-agent")
    return metrics

def create_llms(config: AgentRequest) -> Tuple[ChatOllama, ChatOllama]:
    llm = ChatOllama(
        model=config.worker_model,
        base_url=config.base_url,
        temperature=config.worker_temp,
        num_ctx=config.worker_num_ctx,
        num_predict=config.worker_num_predict,
    )
    distill_llm = ChatOllama(
        model=config.distillation_model,
        base_url=config.base_url,
        temperature=config.distillation_temp,
        num_ctx=config.distillation_num_ctx,
        num_predict=config.distillation_num_predict,
    )
    return llm, distill_llm


def get_context_expansion_toolchain(config: AgentRequest, limiter: AgentRequestInfoLimiter, llm: ChatOllama) -> Tuple[dict, ChatOllama, List[Iteration]]:
    assess_result_wrapper = AssessResultWrapper(config)
    search_limited_info_wrapper = SearchLimitedInfoWrapper(limiter)
    form_graph_edge_wrapper = FormGraphEdgeWrapper(limiter, config)
     TOOLS = [analyze_workspace, 
              list_files,
              read_file,
              search_file,
              assess_result_wrapper.get_assess_result(), 
              search_limited_info_wrapper.get_search_limited_info()]
    llm_with_tools = llm.bind_tools(TOOLS)
    TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}
    return TOOLS_BY_NAME, llm_with_tools, assess_result_wrapper.iterations

def get_adjudicator_toolchain(config: AgentRequest, limiter: AgentRequestInfoLimiter, llm: ChatOllama) -> Tuple[dict, ChatOllama, List[Iteration]]:
    assess_result_wrapper = AssessResultWrapper(config)
    search_limited_info_wrapper = SearchLimitedInfoWrapper(limiter)
    form_graph_edge_wrapper = FormGraphEdgeWrapper(limiter, config)
    TOOLS = [assess_result_wrapper.get_assess_result(),
             search_limited_info_wrapper.get_search_limited_info(), 
             form_graph_edge_wrapper.get_form_graph_edge()]
    llm_with_tools = llm.bind_tools(TOOLS)
    TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}
    return TOOLS_BY_NAME, llm_with_tools, assess_result_wrapper.iterations


def get_knowledge_toolchain(config: AgentRequest, llm: ChatOllama) -> Tuple[dict, ChatOllama, List[Iteration]]:
    assess_result_wrapper = AssessResultWrapper(config)
    TOOLS = [assess_result_wrapper.get_assess_result(),
             search_info, 
             propose_relationship]
    llm_with_tools = llm.bind_tools(TOOLS)
    TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}
    return TOOLS_BY_NAME, llm_with_tools, assess_result_wrapper.iterations


def get_toolchain(config: AgentRequest, llm: ChatOllama) -> Tuple[dict, ChatOllama, List[Iteration]]:
    assess_result_wrapper = AssessResultWrapper(config)
    search_history_wrapper = SearchHistoryWrapper(config)
    TOOLS = [analyze_workspace, 
             list_files, 
             read_file, 
             write_file, 
             edit_file,
             search_file, 
             search_history_wrapper.get_search_history(), 
             assess_result_wrapper.get_assess_result(), 
             run_command, 
             web_search, 
             web_fetch, 
             run_in_workspace]
    llm_with_tools = llm.bind_tools(TOOLS)
    TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}
    return TOOLS_BY_NAME, llm_with_tools, assess_result_wrapper.iterations

app = FastAPI()

# FastAPI startup hook
@app.on_event("startup")
def startup_event():
    global METRICS
    METRICS = init_metrics()
    init_workspace()
    operation_metric_labeler = METRICS.get_counter_message_labeler(
        "operation", "agent general activity"
    )
    METRICS.emit(operation_metric_labeler({"operation": "startup"}))
    start_http_server(8080)


@app.post("/run")
async def run_agent_endpoint(config: AgentRequest):
    config = materialize_agent_request(config)
    llm, distill_llm = create_llms(config)
    distill_llm_typed = distill_llm.with_structured_output(AgentState)
    if config.mode == "worker_tools":
        tools, llm_with_tools, iteration_list = get_toolchain(config, llm)
    elif config.mode == "knowledge_tools":
        tools, llm_with_tools, iteration_list = get_knowledge_toolchain(config, llm)
    else:
        raise Exception(f"unexpected config.mode {config.mode }")
        
    if config.verbose:
        print(f"enabled tools: {tools}")
        
    METRICS.clear_counters()
    result = run_agent(
        metrics=METRICS,
        config=config,
        tools=tools,
        full_thread_history = iteration_list,
        llm_with_tools=llm_with_tools,
        distillation_llm=distill_llm_typed
    )
    return result


@app.post("/run_with_limit")
async def run_agent_endpoint_with_limiter(extended_config: AgentRequestExtended):

    config = materialize_agent_request(extended_config.agent_request)
    llm, distill_llm = create_llms(config)
    distill_llm_typed = distill_llm.with_structured_output(AgentState)
    if  config.mode == "adjudicator_tools"
        tools, llm_with_tools, iteration_list = get_adjudicator_toolchain(config, extended_config.agent_request_info_limiter, llm)
    elif  config.mode == "context_expansion_tools"
        tools, llm_with_tools, iteration_list = get_context_expansion_toolchain(config, extended_config.agent_request_info_limiter, llm)
    else:
        raise Exception(f"unexpected config.mode {config.mode }")
        
    if config.verbose:
        print(f"enabled tools: {tools}")
        
    METRICS.clear_counters()
    result = run_agent(
        metrics=METRICS,
        config=config,
        tools=tools,
        full_thread_history = iteration_list,
        llm_with_tools=llm_with_tools,
        distillation_llm=distill_llm_typed
    )
    return result


@app.get("/health")
def health():
    return {"status": "ok"}

