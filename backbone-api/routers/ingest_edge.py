"""
routers/ingest_edge.py

Endpoint to ingest a InfoEdge: persist to file, write to GraphDB.
"""
from fastapi import APIRouter, status
from contracts.inference_contracts.info import InfoEdge
from projections.graphdb.turtle import write_object_to_graphdb
from util.file_persistence import write_to_file
from typing import Dict

ingest_edge_router = APIRouter()


#placeholder
def endpoints_exist(source_id, target_id) -> bool:
    q = f"""
    ASK {{
      <{source_id}> a mem:InfoNode ; mem:deleted false .
      <{target_id}> a mem:InfoNode ; mem:deleted false .
      FILTER(<{source_id}> != <{target_id}>)
    }}
    """
    # IMPORTANT: query explicit graph only, not inferred
    # GraphDB will otherwise let owl:sameAs / reasoning fake an endpoint into existence
    return graphdb.ask(q, explicit_only=True)
    
    
    
@ingest_edge_router.post("/ingest/edge", status_code=status.HTTP_201_CREATED)
async def edge_ingest(payload: InfoEdge) -> Dict:
    """Ingest a InfoEdge.

    1️⃣ Persist the edge to disk.
    2️⃣ Write the Edge to GraphDB.
    3️⃣ Return the edge identifiers.
    """
    try:
        # Persist to file
        edge_type = f"{payload.source_type}_{payload.target_type}_edge"
            
        identifier = f"{payload.source_id}~{payload.type}~{payload.target_id}~{payload.id}"
        file_path = write_to_file(
            content=payload,
            location=edge_type,
            identifier=identifier,
        )
        print(f"[edge ingest] Persisted edge to {file_path}")

        await write_object_to_graphdb(payload, edge_type,  identifier)

        return {
            "source_id": payload.source_id,
            "target_id": payload.target_id,
            "identifier" : identifier,
            "file_path" : file_path,
        }
    except Exception as e:
        print("edge_ingest FAILURE", e)
        raise
