from fastapi import APIRouter
from annotated_doc import Doc
from typing import Annotated, List, Dict
from contracts.general_contracts.comms import SearchGraphRequest
from queries.graphdb.collect_connected_executions import find_edges_by_source_id_prefix, edge_fields_we_want, find_one_hop_connected_executions_from
from clients.graphdb_client import send_sparql_query

search_graph_router = APIRouter()

allowed_queries = {"find_edges_by_source_id_prefix" : [find_edges_by_source_id_prefix, edge_fields_we_want()],
                    "find_one_hop_connected_executions_from" : [find_one_hop_connected_executions_from, ["executionId"]],
                    }

def get_query(name: str) -> List:
    return allowed_queries[name]

@search_graph_router.post("/search/graph")
async def search_graph(payload: Annotated[SearchGraphRequest, Doc("\n".join(["Allowed Queries:"] + list(allowed_queries.keys())))]) -> List[Dict[str, str]]:

    query, fields = get_query(payload.query_name)
    
    formatted_query = query(payload.seed_ids)
    
    results = await send_sparql_query(formatted_query, fields)
    
    return results
    
    
    
    
    
