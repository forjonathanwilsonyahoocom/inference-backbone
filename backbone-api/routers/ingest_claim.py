"""
routers/ingest_claim.py

Endpoint to ingest a Claim: persist to file, embed, store in Weaviate, write to GraphDB.
"""
from fastapi import APIRouter
from contracts.inference_contracts.claim import Claim
from contracts.inference_contracts.info_chunk import InfoChunk
from util.file_persistence import write_to_file
from util.chunker import chunk_text
from util.identity import context_based_id
from util.embedding_provider import OllamaEmbeddingProvider
from clients.weaviate import get_weaviate_client, ensure_weaviate_collection
from typing import Dict
from projections.graphdb.turtle import write_object_to_graphdb

ingest_claim_router = APIRouter()

@ingest_claim_router.post("/ingest/claim")
async def claim_ingest(payload: Claim) -> Dict:
    """Ingest a Claim.

    1️⃣ Persist the Claim to disk.
    2️⃣ Ensure the Weaviate collection "Claim" exists.
    3️⃣ Embed the claim content.
    4️⃣ Store the Claim in Weaviate with the embedding vector.
    5️⃣ Write the Claim to GraphDB.
    6️⃣ Return the claim_id and the Weaviate object id.
    """
    weaviate_client = get_weaviate_client()
    try:
        # claim_id is required by Pydantic; it should be supplied by the caller
        # Persist to file
            
        file_path = write_to_file(
            content=payload,
            location="claim",
            identifier=payload.claim_id)
        
        print(f"[ingest] Persisted claim to {file_path}")

        await write_object_to_graphdb(payload, "claim",  payload.claim_id)

        # Ensure Weaviate collection
        ensure_weaviate_collection("InfoChunk")
        
        claim_collection = weaviate_client.collections.use("InfoChunk")


        # ---- 1️⃣  Embed with a context‑manager ----
        async with OllamaEmbeddingProvider() as embedding_provider:

            raw_chunks = chunk_text(payload.content)
            chunk_ids = []

            for idx, raw_chunk in enumerate(raw_chunks):
                typed_chunk = InfoChunk(
                    chunk_id=context_based_id(raw_chunk),
                    execution_id=payload.execution_id,
                    source_id=payload.claim_id,
                    item_id=payload.claim_id,
                    source_type="Task~FinalAnswer",
                    info_type="Claim",
                    instance_number=payload.instance_number,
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
                    claim_collection.data.insert(
                        properties=typed_chunk.model_dump(), vector=embedding
                    )
                )

        return {
            "content_hash": payload.content_hash,
            "chunk_count": len(raw_chunks),
            "chunks": chunk_ids,
            "file_path" : file_path,
        }
    except Exception as e:
        print("claim_ingest FAILURE", e)
        raise
    finally:
        weaviate_client.close()
