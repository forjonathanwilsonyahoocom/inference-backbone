import pytest
import os
from main import get_ollama_config, ClaimsRequest

# Mock environment variables if needed for isolated testing
# os.environ["OLLAMA_URL"] = "http://mock-ollama:11434"

def test_get_ollama_config_with_overrides():
    # Test with specific overrides
    model = "my-custom-model"
    context = 8192
    temp = 0.05
    custom_base_url = "http://custom-ollama-host:11434"
    config = get_ollama_config(model=model, model_context=context, model_temp=temp, base_url=custom_base_url)
    
    # Assert overrides are correctly applied
    assert config["model"] == model
    assert config["num_ctx"] == context
    assert config["temperature"] == temp
    assert config["base_url"] == custom_base_url

def test_get_ollama_config_with_defaults():
    # Test without overrides (should use environment or internal defaults)
    # Assuming environment variables are not set for a controlled test
    config = get_ollama_config()
    
    # Check if defaults are used if env vars are missing (based on main.py logic)
    # default_temp = 0.01
    # default_num_ctx = 40960
    
    # If os.getenv("GEN_MODEL") is None, it should use "gpt-oss:20b"
    assert config["model"] == "gpt-oss:20b" 
    assert config["temperature"] == 0.01
    assert config["num_ctx"] == 40960

def test_claims_request_config_usage():
    # Test how the request model passes overrides to get_ollama_config
    req = ClaimsRequest(execution_id="test-exec-123", model="test-model", model_context=1024, model_temp=0.1)
    
    # Simulate the call flow from main.py
    config = get_ollama_config(
        model=req.model, 
        model_context=req.model_context, 
        model_temp=req.model_temp
    )
    
    # Assert the config reflects the request overrides
    assert config["model"] == "test-model"
    assert config["num_ctx"] == 1024
    assert config["temperature"] == 0.1
