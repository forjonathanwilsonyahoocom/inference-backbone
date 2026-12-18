"""
routers/ingest_agent_state.py
"""
from fastapi import APIRouter
from contracts.inference_contracts.agent_state import (
    Artifact,
    Observation,
    Understanding,
    Hypothesis,
    CompletedStep,
    Decision
)
from contracts.inference_contracts.info import InfoContainer, InfoNode
from contracts.inference_contracts.info_chunk import InfoChunk
from contracts.inference_contracts.artifact_identifier import validate_artifact_id
from util.chunker import chunk_text
from typing import List, Dict
from util.embedding_provider import OllamaEmbeddingProvider
from util.file_persistence import write_to_file
from util.identity import context_based_id
from clients.weaviate import get_weaviate_client, ensure_weaviate_collection
import json
from projections.graphdb.turtle import write_object_to_graphdb
from typing import Type

ingest_agent_state_router = APIRouter()


registered_types = {"artifacts" : Artifact,
                    "observations" : Observation,
                    "understandings" : Understanding,
                    "hypotheses" : Hypothesis,
                    "completed_steps" : CompletedStep,
                    "decisions" : Decision,
                    }

def get_type_by_name(section) -> Type:
    return registered_types.get(section, Dict)
    
@ingest_agent_state_router.post("/ingest/agent_state")
async def agent_state_ingest(payload: InfoContainer[Dict]) -> Dict:
    """
    /ingest/agent_state endpoint takes the distillation object from the distillation agent
    and chunks into weaviate and saves the state object
    
    we say "Dict" here because the type is the ExtendedAgentState and the nested generics 
    confuse the validator. just don't call this endpoint with garbage and it wont break
    """
                               
    weaviate_client = get_weaviate_client()
    
    try:
        print("ingesting agent state", validate_artifact_id(payload.info.id))
        
        payload.info.content_hash = context_based_id(payload.model_dump_json(indent=2))
                        
        file_path = write_to_file(
                        content=payload,
                        location="agent_state",
                        identifier=payload.info.id,
                    )
                    
        print(f"[ingest] Persisted AgentState to {file_path}")

        ensure_weaviate_collection("InfoChunk")
        
        info_chunk_collection = weaviate_client.collections.use("InfoChunk")

        # ---- 1️⃣  Embed with a context‑manager ----
        async with OllamaEmbeddingProvider() as embedding_provider:
            total_chunk_count = 0
            chunk_ids = []
            for section in ["artifacts", "observations", "understandings", "hypotheses", "completed_steps", "decisions"]:
                for i, section_item_extended in enumerate(payload.contains.get("state_parts",{}).get(section, [])):
                    section_item_id = section_item_extended["id"] #no fallback here missing id is failure
                    section_item = section_item_extended["contains"] #no fallback here missing id is failure
                    section_item_text = ""
                    for field, field_info in section_item.items():
                        section_item_text += f"{field}={field_info}\n"
                                
                    raw_chunks = chunk_text(section_item_text)
                    total_chunk_count += len(raw_chunks)
                    for idx, raw_chunk in enumerate(raw_chunks):
                        typed_chunk = InfoChunk(
                            chunk_id=context_based_id(raw_chunk),
                            execution_id=payload.info.execution_id,
                            source_id=payload.info.id,
                            item_id=section_item_id,
                            source_type=section,
                            info_type="AgentState",
                            instance_number_start=payload.info.instance_number_start,
                            instance_number=payload.info.instance_number_end,
                            content=raw_chunk,
                            chunk_index=idx,
                            chunk_count=len(raw_chunks),
                        )
                        # Embed only the center part of the chunk to avoid overlapping context
                        # If the chunk is shorter than twice the overlap, embed the whole chunk
                        overlap = 200  # same as chunker default
                        if len(raw_chunk) > 2 * overlap:
                            center_chunk = raw_chunk[overlap : len(raw_chunk) - overlap]
                        else:
                            center_chunk = raw_chunk
                        embedding = await embedding_provider.embed(center_chunk)
                        typed_chunk.embedding_model = embedding_provider.model
                        chunk_ids.append(
                            info_chunk_collection.data.insert(
                                properties=typed_chunk.model_dump(), vector=embedding
                            )
                        )
                    
                    #we could probably build a subgraph and add the whole thing in one call
                    await write_object_to_graphdb(InfoContainer[get_type_by_name(section)](info=InfoNode(id=section_item_id,
                                                                                              source_id=payload.info.id,
                                                                                              execution_id=payload.info.execution_id,
                                                                                              instance_number_start=payload.info.instance_number_start,
                                                                                              instance_number_end=payload.info.instance_number_end,
                                                                                              content_hash=context_based_id(json.dumps(section_item, ensure_ascii=False, indent=2))),
                                                                                    contains=section_item), "agent_state",  payload.info.id)

        return {
            "content_hash": payload.info.content_hash,
            "chunk_count": total_chunk_count,
            "chunks": chunk_ids,
            "file_path" : file_path,
        }

    except Exception as e:
        print("ingest_agent_state_delta FAILURE", e)
        print(payload)
        raise
    finally:
        # ---- 2️⃣  Close the Weaviate client ----
        weaviate_client.close()


