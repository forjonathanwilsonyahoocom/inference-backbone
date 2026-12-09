import os
import requests
import json

from langchain.tools import tool
from typing import List, Optional, Any
import json

@tool
def search_info(about: str, query: str, limit: int,  execution_id_filter: Optional[str] = None, source_type_filter: Optional[str] = None, instance_number_filter: Optional[int] = None, info_type_filter: Optional[str] = None) -> str:
    """
Search knowledge base for tool result fragments to propose linkages to

Parameters
----------
about : str
    A short description of what the call is about, hint for summarization and retrieval.
query : str
    The search query string.
limit : int
    Maximum number of chunks to return.
execution_id_filter : Optional[str]
    optional filter for chunk source (uuid7)
source_type_filter :  Optional[str]
    optional result set filter, discover options from unfiltered calls
instance_number_filter : int
    optional filter for chunk source
info_type_filter : Optional[str]
    optional filter for chunk source, type filters available:
    {"FinalAnswer",
     "Task",
     "AgentState,
      AgentStateDelta,
     "Claim",
     "Evidence",
     "Episode"}

Returns
-------
str
    JSON‑encoded list of ranked info chunks. Empty list if none.
    NOTE: returned ids are in the form <execution_id>_<provenance identifiers>
    
"""
    payload = {
        "query": query,
        "limit": limit,
    }
    if instance_number_filter is not None and instance_number_filter > 0:
        payload["instance_number"] = [instance_number_filter]
    if execution_id_filter is not None and len(execution_id_filter) > 0:
        payload["execution_id"] = [execution_id_filter]
        
    if info_type_filter is not None and len(info_type_filter) > 0:
        payload["info_type"] = [info_type_filter]
    else:
        payload["info_type"] = ["FinalAnswer", "Task", "Episode"]
        
    if source_type_filter is not None and len(source_type_filter) > 0:
        payload["source_type"] = [source_type_filter]
    try:
        resp = requests.post("http://backbone-api:8000/search/info", json=payload, timeout=10)
        resp.raise_for_status()
        
        filtered = []
        for hit in resp.json():
            compressed_hit = {"id": hit["properties"]["item_id"],
                              "source_type": hit["properties"]["source_type"],
                              "info_type": hit["properties"]["info_type"],
                              "content": hit["properties"]["content"],
                              "distance": hit["distance"],
                             }
            filtered.append(compressed_hit)
        
        return json.dumps(filtered, ensure_ascii=False, indent=2)
    except Exception as e:
        raise ValueError(f"search info failed {e}") from e
        

def compress_search_info(result: Any, limit: int) -> str:
    """Return compressed evidence chunks."""
    try:
        parsed = json.loads(result)
    except Exception as e:
        print(f"failed to with {e} while parsing json {result} ")
        return result
    if not isinstance(parsed, list):
        print(f"compress_search_info fails on {result}")
        return result
    if len(parsed) == 0:
        return str(result)
    allowed_per = limit // len(parsed)
    return_list = []
    for hit in parsed:
        try:
            compressed_hit = hit
            compressed_line = hit["content"]
            if len(compressed_line) > allowed_per:
                compressed_line = compressed_line[:allowed_per] + f"...[truncated {len(compressed_line) - allowed_per} chars]"
            compressed_hit["content"] = compressed_line
            return_list.append(compressed_hit)
        except Exception as e:
            print(e)
            print(hit)
            return result
    return json.dumps(return_list, ensure_ascii=False, indent=2)
