# Backbone API

The **Backbone API** is a FastAPI service that exposes utilities for persisting inference artifacts to a GraphDB (RDF) store and a Weaviate vector database. It is used by the worker and validator agents to store the results of their runs.

## Endpoints

The API uses the convention `POST /ingest/{type}` for ingestion and `GET /search`, `GET /retrieval/*` for retrieval.

| Path | Method | Purpose |
|------|--------|---------|
| `/ingest/evidence` | POST | Persist an `Evidence` to GraphDB and Weaviate. |
| `/ingest/edge` | POST | Persist an `Edge` between two artifacts. |
| `/ingest/claim` | POST | Persist a `Claim` to GraphDB and Weaviate. |
| `/ingest/final_answer` | POST | Persist a `FinalAnswer` to GraphDB and Weaviate. |
| `/ingest/task` | POST | Persist a `Task` to GraphDB and Weaviate. |
| `/ingest/agent_state_delta` | POST | Persist an `AgentStateDelta` to GraphDB and Weaviate. |
| `/ingest/agent_state` | POST | Persist an `AgentState` to GraphDB and Weaviate. |
| `/ingest/agent_request` | POST | Persist an `AgentRequest` to GraphDB and Weaviate. |
| `/ingest/agent_state_aggregate` | POST | Persist an `AgentStateAggregate` to GraphDB and Weaviate. |
| `/search` | GET | Query the knowledge graph. |
| `/retrieval/*` | GET | Retrieve connected executions and evidence. |
| `/whitelist/*` | GET | Whitelist management. |
| `/health` | GET | Health‑check. |

## Core components

* **GraphDB client** – `clients/graphdb_client.py` provides `post_turtle` to POST Turtle statements.
* **Weaviate client** – `clients/weaviate.py` creates a client and ensures collections exist.
* **Projections** – `projections/graphdb/turtle.py` contains helper functions for converting artifacts to Turtle.
* **Utilities** – `util/` contains helpers for sorting, chunking, and embedding.

## Example usage

```bash
curl -X POST http://localhost:8000/ingest/claim \
  -H 'Content-Type: application/json' \
  -d '{"claim_id": "claim-001", "content": "...", "execution_id": "run-123"}'
```

---

For a full contract reference, see the `contracts/inference_contracts` package.
