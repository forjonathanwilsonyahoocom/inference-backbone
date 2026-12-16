# Worker Agent

The **Worker Agent** is the runtime that executes LLM‑driven agent runs. It exposes two FastAPI endpoints:

* **POST `/run`** – accepts an `AgentRequest` payload, builds a toolchain, and runs the agent loop. The request can specify either `worker_tools` or `knowledge_tools` mode.
* **POST `/run_with_limit`** – accepts an `AgentRequestExtended` payload and runs the loop with one of the `adjudicator_tools` or `context_expansion_tools` toolchains.
* **GET `/health`** – simple health‑check.

## Core responsibilities

| Responsibility | How it is implemented |
|----------------|-----------------------|
| **LLM orchestration** | `loop.run_agent` builds the worker LLM from `config` and binds it to the tools before running. Two `ChatOllama` instances are used in total: one for the main agent and one for distillation. |
| **Toolchain construction** | `main.py` builds a dictionary of tool names to tool objects per mode: <br> * `worker_tools` → `analyze_workspace`, `list_files`, `read_file`, `search_file`, `search_history`, `assess_result`, `run_command`, `web_search`, `web_fetch`, `run_in_workspace`. <br> * `knowledge_tools` → `assess_result`, `search_info`, `propose_relationship`. <br> * `adjudicator_tools` → `assess_result`, `search_limited_info`, `form_graph_edge`. <br> * `context_expansion_tools` → `assess_result`, `search_limited_info`. |
| **Metrics** | A global `MetricsWrapper` is initialised on startup and passed to the agent loop. Prometheus metrics are exposed on port 8080. |
| **Compression & distillation** | Large tool‑call results are compressed (`agent/compression.py`, hooks in `toolbox/compressors.py`) and history is distilled into a structured `AgentState` via the distillation LLM. |
| **Delta inference** | A delta‑inference step compares the prior aggregate with the latest state and returns a typed `DistillationDelta`, which the worker persists and applies when constructing later context. |

## Toolchains

* **`worker_tools`** – the broad toolchain used for free‑form exploration. Includes file I/O, search, shell command execution, web search/fetch, and Docker‑backed `run_in_workspace`.
* **`knowledge_tools`** – a lightweight toolchain for graph‑oriented work (`search_info`, `propose_relationship`).
* **`adjudicator_tools`** – tools for the adjudicator mode (`search_limited_info`, `form_graph_edge`).
* **`context_expansion_tools`** – tools for expanding context (`search_limited_info`).

## Key modules

* `app/main.py` – FastAPI app and endpoint definitions.
* `app/agent/loop.py` – the main agent execution loop.
* `app/agent/models.py` – data models for requests and iterations.
* `app/agent/compression.py` – semantic compression of large tool‑call results.
* `app/toolbox/` – a collection of LangChain tools used by the agent.
* `app/prompts/` – prompts for the worker, distillation, knowledge, and adjudicator modes.

## Usage example

```bash
curl -X POST http://localhost:8000/run \
  -H 'Content-Type: application/json' \
  -d '{
        "mode": "worker_tools",
        "worker_model": "llama3.1",
        "worker_temp": 0.1,
        "worker_num_ctx": 8192,
        "distillation_model": "llama3.1",
        "distillation_temp": 0.1,
        "distillation_num_ctx": 8192,
        "base_url": "http://localhost:11434"
      }'
```

The response contains the agent's structured state and any metrics.

---

See the [AGENTS.md](../AGENTS.md) documentation for a deeper dive.
