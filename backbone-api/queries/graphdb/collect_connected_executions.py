from projections.graphdb.sparql_query_tools import transform_id_list_to_literal
from typing import List, Dict

def find_edges_by_source_id_prefix(execution_ids: List[str])-> str:

    values = transform_id_list_to_literal(execution_ids)
    
    return f"""
    PREFIX ex: <http://backbone-api:8000/>

    SELECT DISTINCT ?edge ?targetId ?executionId
    WHERE {{
      VALUES ?executionId {{ {values} }}

      ?edge a ex:InfoEdge ;
            ex:hasSourceId ?sourceId ;
            ex:hasTargetId ?targetId .

      FILTER(STRSTARTS(
        STR(?sourceId),
        STR(?executionId)
      ))
    }}
    """
    
def edge_fields_we_want() -> List[str]:
    return ["edge", "executionId"]
    

def find_one_hop_connected_executions_from(execution_ids: List[str])-> str:

    values = transform_id_list_to_literal(execution_ids)
    
    return f"""
    PREFIX ex: <http://backbone-api:8000/>

    SELECT DISTINCT ?executionId
    WHERE {{
      VALUES ?executionId {{ {values} }}

      ?edge a ex:InfoEdge ;
            ex:hasSourceId ?sourceId .

      FILTER(STRSTARTS(
        STR(?sourceId),
        STR(?executionId)
      ))
    }}
    """
    
