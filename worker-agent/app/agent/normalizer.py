#this will be where we attempt to normalize agent responses that are not aligned with tool_calling expectations
from typing import Any, Dict
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama
from contracts.inference_contracts.worker_agent_request import AgentRequest
from langchain_core.messages import AIMessage, SystemMessage
from uuid import uuid4

import json


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)

class AssistantOutput(BaseModel):
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)

def _get_tool_docs(tools: Dict):

    tool_docs = [
        {
            "name": tool.name,
            "description": tool.description,
            "arguments_schema": tool.args_schema.model_json_schema(),
        }
        for tool in tools.values()
    ]
    return (
        "You can request a tool by returning its exact name and arguments "
        "in the required structured output. Do not invent tool names or "
        "arguments. Tool definitions:\n"
        + json.dumps(tool_docs, indent=2)
    )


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
    
    if config.internal_flags.get("compatability_mode", False):
        return llm.with_structured_output(AssistantOutput)
    
    return llm.bind_tools(list(tools.values()))

def normalize_aimessage(config: AgentRequest, tools: Dict, llm_might_bind, messages) -> AIMessage:
    
    global compatability_mode

    try:
        if compatability_mode.isOn:
            message = llm_might_bind.invoke(messages)
            calls = getattr(message, "tool_calls", [])

            return AIMessage(
                content=getattr(message, "content", ""),
                tool_calls=[
                    {
                        "name": call.name,
                        "args": call.args,
                        "id": str(uuid4()),
                        "type": "tool_call",
                    }
                    for call in calls
                ],
            )

        return llm_might_bind.invoke(messages)

    except Exception as e:
        if "does not support tools" not in str(e):
            raise
        config.internal_flags["compatability_mode"] = True
        crash_count = config.internal_flags.get("crash_count",0)

        print(f"trying to enter compatabilty mode attempt {crash_count}")
        if crash_count == 0:
            config.system_message = f"{_get_tool_docs(tools)} \n {config.system_message}"
        elif crash_count > 3:
            raise
        config.internal_flags["crash_count"] = crash_count + 1

        messages[0] = SystemMessage(content=config.system_message)
        llm_might_bind = create_worker_llm(config, tools)
        return normalize_aimessage(config, tools, llm_might_bind, messages)
