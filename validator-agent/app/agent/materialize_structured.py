from typing import Dict, Optional, Any
from langchain_ollama import ChatOllama
from contracts.inference_contracts.episode import Episode
from contracts.validation_contracts.mission_context import MissionContext
from observability.metrics import MetricsWrapper
from langchain_core.messages import SystemMessage, HumanMessage
from prompts.episode import EPISODE_PROMPT
from prompts.mission_context import MISSION_CONTEXT
import os


default_base_url = os.getenv("OLLAMA_URL", "http://10.42.0.192:11434")

# Registry for type-specific configurations
TYPE_REGISTRY: Dict[str, Dict[str, Any]] = {
    "episode": {
        "prompt": EPISODE_PROMPT,
        "model": "gpt-oss:20b",
        "temp": 0.8,
        "num_ctx": 40_960,
        "num_predict": 10_000,
        "type": Episode
    },
    "mission_context": {
        "prompt": MISSION_CONTEXT,
        "model": "gpt-oss:20b",
        "temp": 0.8,
        "num_ctx": 40_960,
        "num_predict": 10_000,
        "type": MissionContext
    },
    # Add more types as needed
}

def get_llm_client(config: Dict[str, Any]) -> ChatOllama:
    """Initialize and return an LLM client based on the configuration."""
    model = config.get("model", "gpt-oss:20b")
    temp = config.get("temp", 0.7)
    num_ctx = config.get("num_ctx", 32_768)
    num_predict = config.get("num_predict", 5_000)
    
    base_url = config.get("base_url", default_base_url)

    return ChatOllama(model=model, base_url=base_url, temperature=temp, num_ctx=num_ctx, num_predict=num_predict)


async def extract_structured(metrics: MetricsWrapper, 
                             req: MaterializeStructured) -> Optional[Any]:
    """Extract information based on the registered type."""
    
    type_name = req.type_name

    if type_name not in TYPE_REGISTRY:
        raise ValueError(f"Type '{type_name}' is not registered.")
    
    # Start with the base configuration from the registry
    type_config = TYPE_REGISTRY[type_name].copy()

    # Override with values from the request if they are provided
    if req.model is not None:
        type_config["model"] = req.model
    if req.temp is not None:
        type_config["temp"] = req.temp
    if req.num_ctx is not None:
        type_config["num_ctx"] = req.num_ctx
    if req.num_predict is not None:
        type_config["num_predict"] = req.num_predict
    if req.prompt is not None:
        type_config["prompt"] = req.prompt

    initial_temp = type_config["temp"]
    
    failure_metric_labeler = metrics.get_counter_message_labeler("error", "encountered error")
    operation_metric_labeler = metrics.get_counter_message_labeler("operation", "agent general activity")
    
    metrics.emit(operation_metric_labeler({"operation": f"attempting extraction of {type_config['type'].__name__}"}))
    
    messages = [
        SystemMessage(content=type_config["prompt"]),
        HumanMessage(content=req.text)
    ]
    
    response = None
    last_error = None
    
    for attempt in range(3):
        try:
            # Adjust temperature for each retry
            llm = get_llm_client(type_config).with_structured_output(type_config["type"])
 
            response = await llm.ainvoke(messages)
            if not isinstance(response, type_config["type"]):
                raise ValueError(f"Expected a {type_config['type'].__name__} object, got {type(response).__name__}")
            
            metrics.emit(operation_metric_labeler({"operation": f" {type_config['type'].__name__} extraction successful"}))
            return response
        except Exception as exc:
            current_temp = initial_temp + (attempt * 0.05)
            type_config["temp"] = current_temp
            metrics.emit(failure_metric_labeler({"failure": "parsing error"}))
            last_error = str(exc)
    
    if response is None:
        metrics.emit(failure_metric_labeler({"failure": f"could not extract  {type_config['type'].__name__} information"}))
        print(f"Extraction of  {type_config['type'].__name__} failed after retries: {last_error}")
    
    return None
