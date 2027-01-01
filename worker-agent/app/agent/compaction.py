from typing import Dict, Any, List, Tuple

import asyncio
import threading
from observability.metrics import MetricsWrapper
from agent.models import Compaction
from contracts.inference_contracts.worker_agent_request import AgentRequest
from agent.state import get_delta
from prompts.distillation import DISTILLATION_PROMPT
from contracts.inference_contracts.agent_state import AgentState
from contracts.inference_contracts.info import InfoNode
from agent.telemetry import ingest_agent_state, ingest_agent_state_aggregate
from agent.apply_delta import apply_delta_to_aggregate
from agent.extend_agent_state import extend_state
from agent.state_projection.projection_dispatcher import project_for_worker
from langchain_ollama import ChatOllama
from pydantic import BaseModel
import json

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    BaseMessage
)


def create_distill_llm(config: AgentRequest,  temp_adjust: float = 0.0) -> ChatOllama:
    distill_llm = ChatOllama(
        model=config.distillation_model,
        base_url=config.distillation_base_url,
        temperature=min(config.distillation_temp + temp_adjust, 1.0),
        num_ctx=config.distillation_num_ctx,
        num_predict=config.distillation_num_predict,
    )
    return distill_llm.with_structured_output(AgentState)
    
    
def _make_info(execution_id, start, end, type_1_label) -> InfoNode:
    return  InfoNode(id = f"{execution_id}_{type_1_label}_{end}",
                    execution_id=execution_id,
                    instance_number_start=start,
                    instance_number_end=end,
                    )
    
#clean this up after we switch to ExtendedAgentState projections
def make_summary_message(compact: Compaction, is_going_back_to_llm: bool = False) -> str:
    if not compact.aggregation_worker_projection and not compact.fallback:
        return ""
    body = ""
    if compact.aggregation_worker_projection:
    
        # Use the worker projection to generate the squished view for the LLM
        body = compact.aggregation_worker_projection
        
    if is_going_back_to_llm:
        return f"the initial {compact.upto} iterations have been compacted into this report:\n{body}\n{compact.fallback}"
    else:
        return  f"{body}\n{compact.fallback}"


#maybe clean this up after we switch to ExtendedAgentState projections
def fallback_mechanical_summary(msgs: List[BaseMessage]) -> str:
    lines = []
    for m in msgs:
        if isinstance(m, AIMessage):
            for tc in m.tool_calls or []:
                lines.append(f"call {tc['name']}({str(tc.get('args', ''))[:80]})")
        elif isinstance(m, ToolMessage):
            lines.append(f"result: {str(m.content)[:150]}")
     
    return "\n".join(lines)
        
def clip(value: Any, limit: int = 2000) -> str:
    s = str(value)
    return s if len(s) <= limit else s[:limit] + f"...[truncated {len(s) - limit} chars]"

def distillation_assembly(msgs: List[BaseMessage]) -> str:
    lines = []
    for m in msgs:
        if isinstance(m, AIMessage):
            if m.content:
                lines.append(f"LLM States: {clip(m.content)}")
            for tc in m.tool_calls or []:
                lines.append(f"call {tc['name']}({clip(tc.get('args', ''))})")
        elif isinstance(m, ToolMessage):
            lines.append(f"result: {clip(m.content)}")
    return "\n".join(lines)

def get_distillation_function(config: AgentRequest,
                              metrics: MetricsWrapper, 
                              compact: Compaction,
                              upto: int,
                              distill_these: List[Any]) -> Compaction:
    # The distillation ChatOllama instance is owned and created here, inside the
    # worker agent runtime, rather than by the HTTP endpoints. This keeps LLM
    # lifecycle close to where it is used and lets us rebuild it on failure.
    distillation_llm = create_distill_llm(config)

    print(f"Starting distill from {compact.upto} to {upto}")
    
    conv_text = distillation_assembly(distill_these)
    
    input_len = len(conv_text)
    
    distillation_messages = [
        SystemMessage(content=DISTILLATION_PROMPT),
        HumanMessage(content=conv_text),
    ]

    retry_notes: list[BaseMessage] = []
    
    agent_state_facts = None
    for attempt_number in range(3):
        try:
            agent_state_facts = distillation_llm.invoke(distillation_messages + retry_notes)
            if not isinstance(agent_state_facts, AgentState):
                raise ValueError(f"expected a AgentState object, got {type(agent_state_facts).__name__}")
            
            output_len = len(json.dumps(agent_state_facts.model_dump()))
            if output_len > input_len * 1.2:
                raise ValueError(f"size of resulting distillation too large {output_len} compared to input {input_len}, it should be the same size or smaller")
                
            metrics.emit(metrics.get_counter_message("distillation_success", "distillation agent worked"))
            break
        except Exception as exc:
            print(f"Distillation failed: {exc}")
            metrics.emit(metrics.get_counter_message("distillation_failure", "distillation agent crashes"))
            raw_content = str(agent_state_facts) if agent_state_facts else "(no response)"
            print(f"Raw model output (truncated): {raw_content[:300]}")
            retry_notes.append(HumanMessage(f"Last response failed validation: {exc}. Please try again."))
            agent_state_facts = None
            distillation_llm = create_distill_llm(config, temp_adjust=(attempt_number*0.05)) #we probably should make this temp_adjust configurable
            #the effect here, since the llm is initialized back in main.py
            #is to cycle down on future failure
            #the first iteration to experience failure, will up the temp, 
            #if it fails again on a future iteration while temp is elevated
            #that NEXT first failure will reset to configured temp


    if agent_state_facts is not None:

        agent_state_info =  _make_info(config.execution_id, compact.upto, upto, "agentstate")
        agent_state_delta_info =  _make_info(config.execution_id, compact.upto, upto, "agentstatedelta")
        agent_state_aggregate_info =  _make_info(config.execution_id, compact.upto, upto, "agentstateaggregate")
        
        extended = extend_state(config, metrics, upto, agent_state_facts)
               
        ingest_agent_state(extended, agent_state_info)
        
        compact.upto = upto
        compact.fallback = ""
        compact.states.append(extended)
        if compact.aggregation is None:
            compact.aggregation = extended
        else:
            new_delta = get_delta(config, metrics, agent_state_delta_info, compact)
            if new_delta is not None:
                compact.summary_deltas.append(new_delta)
            compact.aggregation = apply_delta_to_aggregate(metrics, compact.aggregation, extended, new_delta)
            #if delta has failed, the aggregate will just append the new state
            ingest_agent_state_aggregate(compact.aggregation, agent_state_aggregate_info)

        compact.aggregation_worker_projection = project_for_worker(compact.aggregation)
        
        if config.verbose:
            print(compact.aggregation_worker_projection)

    else:
        metrics.emit(metrics.get_counter_message("distillation_fallback", "distillation mechanical fallback"))
        compact.fallback = fallback_mechanical_summary(distill_these)
        print(f"Distilled fallback to {compact.fallback}")
    
    return compact 


# ----------------------------------------------------------------------
# Async queue helpers (created once per config)
# ----------------------------------------------------------------------
def setup_distill_queues(config: AgentRequest) -> AgentRequest:
    """Populate the internal flag structure with two asyncio queues."""
    flags = config.internal_flags.setdefault("distill_queues", {})
    if "to_distill" not in flags:
        flags["to_distill"] = asyncio.Queue()
    if "distilled" not in flags:
        flags["distilled"] = asyncio.Queue()
    return config


class DistillationRequestPayload(BaseModel):
    config: AgentRequest
    metrics: MetricsWrapper
    compact: Compaction
    upto: int
    distill_these: List[Any]

# ----------------------------------------------------------------------
# Helper to copy only the fields needed for a new Compaction
# ----------------------------------------------------------------------
def copy_compaction(source: Compaction) -> Compaction:
    """
    Return a *new* Compaction that contains only the fields that
    are required by the background distillation worker.
    """
    return Compaction(
        compacted_iterations=source.compacted_iterations,
        aggregation=source.aggregation,
        aggregation_worker_projection=source.aggregation_worker_projection,
        fallback=source.fallback,
        states=source.states.copy(),
        summary_deltas=source.summary_deltas.copy(),
        upto=source.upto,
        # Add any other fields that are needed by the worker
    )


# ----------------------------------------------------------------------
# Shared background thread that runs an asyncio loop
# ----------------------------------------------------------------------
class AsyncDistillThread:
    """
    A singleton thread that owns an asyncio event loop.
    Requests are pushed onto `to_distill` and results are put onto `distilled`.
    """
    _instance = None

    def __new__(cls, config: AgentRequest, metrics: MetricsWrapper):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init(config, metrics)
        return cls._instance

    def _init(self, config: AgentRequest, metrics: MetricsWrapper):
        self.loop = asyncio.new_event_loop()
        self.to_distill: asyncio.Queue = config.internal_flags["distill_queues"]["to_distill"]
        self.distilled: asyncio.Queue = config.internal_flags["distill_queues"]["distilled"]
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.create_task(self._worker())
        self.loop.run_forever()

    async def _worker(self):
        while True:
            payload: DistillationRequestPayload = await self.to_distill.get()
            try:
                comp = await asyncio.to_thread(
                    get_distillation_function,
                    payload.config,
                    payload.metrics,
                    payload.compact,
                    payload.upto,
                    payload.distill_these,
                )
                await self.distilled.put(comp)
            finally:
                self.to_distill.task_done()

    # Helper for the sync caller
    def get_latest_compaction(self, timeout: float = 0.01) -> Tuple[bool, Compaction | None]:
        """
        Block until a result is ready or the timeout elapses.
        Returns (found, comp).  Older results are discarded.
        """
        try:
            # Drain the queue – we only care about the newest result
            while not self.distilled.empty():
                self.distilled.get_nowait()
            comp: Compaction = self.distilled.get_nowait()
            return True, comp
        except asyncio.QueueEmpty:
            return False, None


# ----------------------------------------------------------------------
# Public sync entry point
# ----------------------------------------------------------------------
def get_distillation(
    config: AgentRequest,
    metrics: MetricsWrapper,
    compact: Compaction,
    upto: int,
    distill_these: List[Any],
    handle_async: bool,
) -> Compaction:
    if handle_async:
        # 1️⃣  Make sure queues exist
        config = setup_distill_queues(config)

        # 2️⃣  Spin up (or reuse) the background async worker
        distill_thread = AsyncDistillThread(config, metrics)

        # 3️⃣  Enqueue the request
        payload = DistillationRequestPayload(
            config=config,
            metrics=metrics,
            compact=copy_compaction(compact),
            upto=upto,
            distill_these=distill_these,
        )
        distill_thread.to_distill.put_nowait(payload)

        # 4️⃣  Wait up to 10 ms for a result
        found, latest = distill_thread.get_latest_compaction(timeout=0.01)
        if found and latest:
            # Merge the latest state back into the caller's `compact`
            compact.upto = latest.upto
            compact.states = latest.states
            compact.aggregation = latest.aggregation
            compact.aggregation_worker_projection = latest.aggregation_worker_projection
            compact.fallback = latest.fallback
            compact.summary_deltas = latest.summary_deltas
            return compact

        # No result ready – return the original compact unchanged
        return compact

    else:
        return get_distillation_function(
            config, metrics, compact, upto, distill_these
        )