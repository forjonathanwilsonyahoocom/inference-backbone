from fastapi import APIRouter
from contracts.general_contracts.comms import SearchRequest
from typing import List, Dict, Optional
from weaviate.classes.query import MetadataQuery, Filter
from util.embedding_provider import OllamaEmbeddingProvider
from clients.weaviate import get_weaviate_client

#-------------------------------------------------------
# helper functions
#-------------------------------------------------------
def build_where_filter(payload: SearchRequest) -> Optional[List[Filter]]:
    """Return a Weaviate WhereFilter that matches the optional metadata."""
    filters = []

    def add_in(property_name: str, values: Optional[Sequence]):
        # None or [] means “don't filter on this property”
        if values:
            filters.append(
                Filter.any_of([
                    Filter.by_property(property_name).equal(value)
                    for value in values
                ])
            )

    add_in("execution_id", payload.execution_ids)
    add_in("info_type", payload.info_types)
    add_in("source_type", payload.source_types)
    add_in("instance_number", payload.instance_numbers)

    return Filter.all_of(filters) if filters else None
    

search_router = APIRouter()

@search_router.post("/search/info")
async def info_search(payload: SearchRequest) -> List[Dict]:
    embedding_provider = OllamaEmbeddingProvider()
    weaviate_client = get_weaviate_client()
    try:
        collection = weaviate_client.collections.use("InfoChunk")
        query_vector = await embedding_provider.embed(payload.query)

        results = collection.query.near_vector(
            near_vector=query_vector,
            limit=payload.limit,
            return_metadata=MetadataQuery(distance=True),
            filters=build_where_filter(payload),
        )

        return [
            {"properties": art.properties, "distance": art.metadata.distance}
            for art in results.objects
        ]
    finally:
        weaviate_client.close()
