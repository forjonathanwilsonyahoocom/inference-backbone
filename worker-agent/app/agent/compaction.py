from typing import Dict, Any, List, Tuple, Optional
import copy
import queue
import threading
from dataclasses import dataclass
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
                              distill_these: List[BaseMessage]) -> Compaction:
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
    for attempt_number in range(5):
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
# Dataclass for a single distillation job
# ----------------------------------------------------------------------
@dataclass
class DistillJob:
    upto: int
    token_estimate: int
    distill_these: List[BaseMessage]

# ----------------------------------------------------------------------
# DistillWorker – one per AgentRequest
# ----------------------------------------------------------------------
class DistillWorker:
    """
    A per‑AgentRequest background worker that consumes a queue of
    (upto, distill_these) jobs, runs them through
    ``get_distillation_function`` and updates the shared Compaction
    instance.  The worker is started automatically on construction.
    """
    def __init__(
        self,
        config: AgentRequest,
        metrics: MetricsWrapper,
        compact: Compaction,
    ) -> None:
        self.config: AgentRequest = config
        self.metrics: MetricsWrapper = metrics
        self.enqueued: int = 0
        self.enqueued_token_estimate: int = 0
        self.queue_gauge = metrics.get_gauge_func("enqueued_basemessage_for_distill", "number of messages waiting for distill")
        self.queue_token_gauge = metrics.get_gauge_func("enqueued_estimated_tokens", "number of tokens waiting for distill")

        # Shared compaction reference – protected by self._lock
        self._compact: Compaction = compact
        self._lock = threading.RLock()

        # Thread‑safe queues for inbound jobs and outbound results
        self.incoming = queue.Queue[DistillJob]()

        self._shutdown = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        # Expose the worker instance to the caller via internal flags
        self.config.internal_flags["distill_worker"] = self

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def enqueue(self, upto: int, distill_these: List[BaseMessage], token_estimate: int) -> None:
        """
        Submit a new job to the worker.  The job will be processed
        asynchronously.  The `upto` value is written to
        ``self._compact.enqueued_upto`` so that callers can see the
        highest queued iteration.
        """
        job = DistillJob(upto=upto, token_estimate=token_estimate, distill_these=distill_these)
        self.incoming.put(job)

        with self._lock:
            # keep the queued value in sync with the latest job
            self._compact.enqueued_upto = upto
            self.enqueued += len(distill_these)
            self.enqueued_token_estimate += token_estimate
            self.metrics.emit(self.queue_gauge(self.enqueued))
            self.metrics.emit(self.queue_token_gauge(self.enqueued_token_estimate))

    def get_latest_compact(self) -> Compaction:
        """
        Return a *copy* of the current Compaction so callers cannot
        mutate the shared instance.
        """
        with self._lock:
            return copy.deepcopy(self._compact)

    def drain(self) -> Compaction:
        """
        Gracefully stop the worker after all queued jobs are processed
        and return the final Compaction.
        """
        self._shutdown = True
        self._thread.join()
        with self._lock:
            return copy.deepcopy(self._compact)

    # ------------------------------------------------------------------
    # Internal worker loop
    # ------------------------------------------------------------------
    def _run(self) -> None:
        """
        Continuously consume jobs from the queue until shutdown is
        requested.  Each job is processed by ``get_distillation_function``
        and the shared Compaction is updated atomically.
        """
        while not self._shutdown or not self.incoming.empty():
            try:
                job: DistillJob = self.incoming.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                # Run the distillation on a *copy* of the compaction so
                # that any exceptions do not corrupt the live state.
                comp_copy = copy.deepcopy(self._compact)
                updated = get_distillation_function(
                    self.config,
                    self.metrics,
                    comp_copy,
                    job.upto,
                    job.distill_these,
                )
                with self._lock:
                    self.enqueued -= len(job.distill_these)
                    self.metrics.emit(self.queue_gauge(self.enqueued))
                    self.enqueued_token_estimate -= job.token_estimate
                    self.metrics.emit(self.queue_token_gauge(self.enqueued_token_estimate))
                    # Merge the updated compaction back into the live one.
                    # We keep the same object reference so that any
                    # external references remain valid.
                    self._compact.upto = updated.upto
                    self._compact.fallback = updated.fallback
                    self._compact.states.extend(updated.states)
                    self._compact.summary_deltas.extend(updated.summary_deltas)
                    self._compact.aggregation = updated.aggregation
                    self._compact.aggregation_worker_projection = updated.aggregation_worker_projection
            finally:
                self.incoming.task_done()

# ----------------------------------------------------------------------
# Existing public sync entry point – unchanged
# ----------------------------------------------------------------------
def get_distillation(
    config: AgentRequest,
    metrics: MetricsWrapper,
    compact: Compaction,
    upto: int,
    distill_these: List[BaseMessage],
    token_estimate: int,
) -> Compaction:
    """
    Existing synchronous path.  If ``config.async_distillation`` is true,
    the work will be handed off to the background ``DistillWorker`` that
    lives in ``config.internal_flags["distill_worker"]``.
    """
    if config.async_distillation:
        # Create (or reuse) the per‑request worker correctly
        worker: DistillWorker = config.internal_flags.get("distill_worker")
        if worker is None:
            worker = DistillWorker(config, metrics, compact)
        worker.enqueue(upto, distill_these, token_estimate)

        return worker.get_latest_compact()

    else:
        compact.enqueued_upto = upto
        return get_distillation_function(
            config, metrics, compact, upto, distill_these
        )