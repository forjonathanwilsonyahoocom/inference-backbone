import os
from observability.metrics import MetricsWrapper
from typing import Any, List, Optional, Dict, Tuple
from pydantic import BaseModel
from ollama import ResponseError 
from agent.messages import derive_message_list, deduped_distillation
from agent.models import Iteration, Compaction, ToolCallResultWrapper
from contracts.inference_contracts.worker_agent_request import AgentRequest
from agent.fingerprint import tool_call_fingerprint, result_fingerprint
from agent.telemetry import ingest_task, ingest_final_answer, ingest_agent_request

from langchain_core.messages import HumanMessage, BaseMessage

from langchain_ollama import ChatOllama
from langchain_core.tools import tool

from agent.telemetry import ingest_tool_event, ToolEvent
from toolbox.util import SIDE_EFFECT_TOOLS


def create_worker_llm(config: AgentRequest, tools: Dict, temp_adjust: float = 0.0) -> ChatOllama:
    """Build the worker LLM from the ``worker_*`` config fields.

    Mirrors :func:`compaction.create_distill_llm` (which builds the
    distillation client) so that the LLM can be owned by the agent loop and
    rebuilt on failure/stagnation. Unlike the distillation client this one is
    the main tool user and is *not* wrapped with ``.with_structured_output``.
    """
    llm = ChatOllama(
        model=config.worker_model,
        base_url=config.base_url,
        temperature=min(config.worker_temp + temp_adjust, 1.0),
        num_ctx=config.worker_num_ctx,
        num_predict=config.worker_num_predict,
    )
    
    return llm.bind_tools(list(tools.values()))


    
def run_agent(
    metrics: MetricsWrapper,
    config: AgentRequest,
    tools: Dict[str, Any],
    full_thread_history: List[Iteration] , #model message list is derived from this
) -> Dict:
    
    # The worker LLM is owned by the agent loop now, not by main.py or the
    # toolchain builders. We build it once from the config and bind it to the
    # tools here so the loop holds the only reference and can recreate it (with
    # an updated temperature) on failure/stagnation.
    llm_with_tools = create_worker_llm(config, tools)
    
    operation_metric_labeler = metrics.get_counter_message_labeler(
        "operation", "agent general activity"
    )
    metrics.emit(operation_metric_labeler({"operation" : "begin loop"}))

    tool_call_metric_labeler = metrics.get_counter_message_labeler("tool_call", "the agent calls a tool")
    failure_metric_labeler = metrics.get_counter_message_labeler("tool_call_failure", "the agent tool fails")
    token_gauge = metrics.get_gauge_func("tokens_in_play", "tokens in current context")
    config_id = ingest_agent_request(config)
    ingest_task(config.execution_id, config.request, config.worker_model, config_id)

    events: list[ToolEvent] = []
    iteration = 0
    event_counter = 0
    step_counts = {} #count of fingerprints to occurances
    
    current_compaction: Compaction = Compaction()
    
    # centralize tool event accumulation / ingest call details
    # using local state
    def add_tool_event(te: ToolEvent):
        nonlocal event_counter
        event_counter = event_counter + 1
        te.instance_number = event_counter
        events.append(te)
        #do not ingest nonsense events
        if not (te.event_type == "agent_response" and len(te.result) < 5):
            ingest_tool_event(config.execution_id, te)
    temp_escalation_amount = 0.05
    temp_escalation = 0
    
    while iteration < config.max_iterations: 
        # Temperature escalation counter for recreating the worker LLM on failure.
        # Incremented at each recreation site (unknown-tool call, tool-execution
        # exception) below; the rebuilt LLM gets a higher temperature to nudge it
        # away from the failing behaviour. resets every turn
        
        iteration = iteration + 1
        this_iteration = Iteration(
            iteration=iteration
        )
        if config.verbose:
            print(f"\n--- iteration {iteration} ---")
            
        metrics.emit(operation_metric_labeler({"operation" : "iterate"}))
        
        tool_calls = []
        response = {}
        current_compaction, send_to_llm = derive_message_list(config, metrics, current_compaction, full_thread_history)
        retry_notes: list[BaseMessage] = []
        for retry in range(10):
            
            try:
                response = llm_with_tools.invoke(send_to_llm + retry_notes)

                this_iteration.model_response = response
                
                tool_calls = response.tool_calls or []
                content = (response.content or "").strip()
                
                looks_like_json = content.startswith("{") or content.startswith("[")
                
                looks_like_codefence = content.startswith("```")

                metrics.emit(token_gauge(getattr(response, "usage_metadata", {}).get("input_tokens", 0)))
                
                if len(tool_calls) > 0 or (not tool_calls and len(content) > 4 and (not looks_like_json) and (not looks_like_codefence)) :
                    break
                
                add_tool_event(
                    ToolEvent(
                        iteration=iteration,
                        event_type="invalid_model_response",
                        model_name=config.worker_model,
                        tool="invalid",
                        args={"invalid_tools" : tool_calls,
                              "ignored_content" : content},
                    )
                )
                if looks_like_json:
                    temp_escalation = temp_escalation + temp_escalation_amount
                    llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)
                    metrics.emit(failure_metric_labeler({"failure": "model response has json content and no tool calls"}))
                    retry_notes += [response, HumanMessage("Your response shows no tool calls, but the user facing content looks like JSON. If you need a tool, invoke an available tool using the tool-calling interface. If you're ready to answer the user, return only a user-facing text response that does not begin with JSON or codefence.")]
                elif looks_like_codefence:
                    temp_escalation = temp_escalation + temp_escalation_amount
                    llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)
                    metrics.emit(failure_metric_labeler({"failure": "model response starts with codefence and no tool calls"}))
                    retry_notes += [response, HumanMessage("Your response shows no tool calls, but the user facing content starts with a codefence. If you need a tool, invoke an available tool using the tool-calling interface. If you're ready to answer the user, return only a user-facing text response that does not begin with JSON or codefence.")]
                else:
                    temp_escalation = temp_escalation + temp_escalation_amount
                    llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)
                    metrics.emit(failure_metric_labeler({"failure": "model response was empty or invalid"}))
                    retry_notes += [response, HumanMessage("Your response was empty or invalid. Return tool calls, or a final string answer as content only.")]
            except Exception as e:
                add_tool_event(
                    ToolEvent(
                        iteration=iteration,
                        event_type="Exception",
                        model_name=config.worker_model,
                        tool="invalid",
                        args={"Exception" : str(e)},
                    )
                )
                metrics.emit(failure_metric_labeler({"failure": f"model response was unparsible"}))
                temp_escalation = temp_escalation + temp_escalation_amount
                llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)
                retry_notes.append(HumanMessage(f"Last response failed tool-call parsing: {e}. Return tool calls, or a final string answer as content only."))
        else:
            current_compaction, distillation = deduped_distillation(config, metrics, current_compaction, full_thread_history)
            
            return {"condition": "model failed after 10 retries", 
                    "final_response": getattr(response, "content", "failure after retries"),
                    "iterations": iteration,
                    "events": events,
                    "distillation" :  distillation,
                    "execution_id" : config.execution_id}
        

        #reset escalated temp
        if temp_escalation > 0:
            temp_escalation = 0
            llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)        


        if config.verbose:
            if response.content:
                print("Assistant:", response.content[:2000])

        # The model is finished when it returns content and no tool calls.
        if len(tool_calls) == 0:
            ingest_final_answer(config.execution_id, response.content, config.worker_model)
            current_compaction, distillation = deduped_distillation(config, metrics, current_compaction, full_thread_history)
            metrics.emit(operation_metric_labeler({"operation" : "completed"}))
            return {"condition" : "no tool calls",
                    "final_response": response.content,
                    "iterations": iteration,
                    "events": events,
                    "distillation" :  distillation,
                    "execution_id" : config.execution_id}
        
        add_tool_event(
            ToolEvent(
                iteration=iteration,
                event_type="agent_response",
                model_name=config.worker_model,
                args={},
                result=str(response.content)
            )
        )
        this_iteration.model_response_instance_number = event_counter

        # A turn can issue several tool calls, so we keep a *list* of
        # :class:`ToolCallResultWrapper`, one per tool call in this turn.
        # Each wrapper carries its own instance number, compression state
        # and utility assessment, and is appended to the thread history
        # as a whole.
        wrappers: List[ToolCallResultWrapper] = []
        for tool_call in tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call.get("args", {})

            selected_tool = tools.get(tool_name)

            # an unknown tool is unknown regardless of args
            fp_args = tool_args if selected_tool is not None else {}
            call_fp = tool_call_fingerprint(tool_name, fp_args)
            is_silenced = False
            if selected_tool is None:
                result = f"Unknown tool: {tool_name}. Available: {list(tools)}"
                metrics.emit(failure_metric_labeler({"failure": f"unknown tool {tool_name}"}))
                # Recreate the worker LLM with an updated temperature so the next
                # retry can be nudged away from requesting unavailable tools.
                temp_escalation = temp_escalation + temp_escalation_amount
            else:
                if tool_name in SIDE_EFFECT_TOOLS:
                    is_silenced = True                   
                try:
                    metrics.emit(tool_call_metric_labeler({"tool_call": tool_name}))
                    result = selected_tool.invoke(tool_args)
                except Exception as exc:
                    result = f"Tool error: {type(exc).__name__}: {exc}"
                    metrics.emit(failure_metric_labeler({"failure": f"execution failure {tool_name}"}))
                    # Recreate the worker LLM with an updated temperature so the
                    # next retry can be nudged away from the failing tool pattern.
                    temp_escalation = temp_escalation + temp_escalation_amount

            wrapper = ToolCallResultWrapper(
                tool_call_id=tool_call["id"],
                tool_call_result=result,
                tool_call_result_instance_number=event_counter,
                tool_call_result_chunk_query=tool_args.get("about", ""),
                tool_call_fingerprint=call_fp,
                result_fingerprint=result_fingerprint(result),
                tool_name=tool_name,
                stagnant_count=0,
                is_silenced=is_silenced,
            )

            # Count how often the same (tool, result) pair has been seen.
            # The fingerprints live on each wrapper, so a turn with several
            # calls is counted per wrapper rather than for the iteration as a
            # whole.
            step_fingerprint = (
                wrapper.tool_call_fingerprint,
                wrapper.result_fingerprint,
            )
            wrapper.stagnant_count = step_counts.get(step_fingerprint, -1) + 1
            
            if wrapper.stagnant_count > 0:
                temp_escalation = temp_escalation + temp_escalation_amount

            step_counts[step_fingerprint] = wrapper.stagnant_count
            
            wrappers.append(wrapper)

            add_tool_event(
                ToolEvent(
                    iteration=iteration,
                    event_type="tool_call_result",
                    model_name=config.worker_model,
                    tool=wrapper.tool_name,
                    args=tool_args,
                    result=wrapper.tool_call_result,
                )
            )

        for wrapper in wrappers:
            if config.verbose:
                print(f"Executing: {wrapper.tool_name}({str(wrapper.tool_call_result)[:150]})")

        this_iteration.tool_call_results = wrappers

        full_thread_history.append(this_iteration)

        #if stagnation or other tool failures caused escalation, escalate and reset before next round
        if temp_escalation > 0:
            llm_with_tools = create_worker_llm(config, tools, temp_adjust=temp_escalation)
            temp_escalation = 0
        

            

    metrics.emit(operation_metric_labeler({"operation" : "ran out of turns"}))
    current_compaction, distillation = deduped_distillation(config, metrics, current_compaction, full_thread_history)
           
    return {"condition" : f"Agent stopped after {config.max_iterations} iterations. The workspace may contain partial results.",
            "final_response": response.content,
            "iterations": iteration,
            "events": events,
            "distillation" : distillation,
            "execution_id" : config.execution_id,
            }

