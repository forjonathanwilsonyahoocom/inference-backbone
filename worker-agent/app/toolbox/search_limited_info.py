import os
import requests
import json
from typing import List, Dict, Any
from langchain.tools import tool
from contracts.inference_contracts.worker_agent_request import AgentRequestInfoLimiter

class SearchLimitedInfoWrapper:
    """
    * holds the config AgentRequestInfoLimiter
    * provides @tool curry interface from signature shown to llm to what function requires 
    """
    def __init__(self, config: AgentRequestInfoLimiter):
        self.config: AgentRequestInfoLimiter = config
        
    def get_search_limited_info(self):
        @tool
        def search_limited_info(about: str, query: str, limit: int,  execution_id_filter: Optional[str], source_type_filter: Optional[str], instance_number_filter: Optional[int], info_type_filter: Optional[str] ) -> str:
            """
Search knowledge base for tool result fragments supporting proposed relationships

Parameters
----------
about : str
    A short description of what the call is about, hint for summarization and retrieval.
query : str
    The search query string.
limit : int
    Maximum number of chunks to return.
execution_id_filter : Optional[str]
    filter for chunk source (uuid7)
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
            return search_limited_info_function(self.config, about, query, limit,  execution_id_filter, source_type_filter, instance_number_filter, info_type_filter) 
        return search_limited_info
                

def search_limited_info_function(config: AgentRequestInfoLimiter, about: str, query: str, limit: int,  execution_id_filter: str, source_type_filter: Optional[str] = None, instance_number_filter: Optional[int] = None, info_type_filter: Optional[str] = None) -> str:
    """Internal helper for :func:`SearchLimitedInfoWrapper.get_search_limited_info`.

    Parameters
    ----------
    config: AgentRequestInfoLimiter
        filters visibility in the form: 
            whitelist = {<execution_id> : { <allowed info type> : [<allowed source types>],
                                            <allowed info type> : [<allowed source types>],
                                                ...}}
            empty dict or list means allow all
    Returns
    -------
    str
        JSON‑encoded list of ranked evidence chunks.
    """
    payload = {
        "query": query,
        "limit": limit,
    }
    
    #-----------execution id filtering
    execution_id_filter = execution_id_filter.strip() if execution_id_filter is not None else None
    
    if execution_id_filter and execution_id_filter not in config.whitelist:
        raise ValueError(f"execution_id_filter must be one of {list(config.whitelist.keys())}")
    else:
        if execution_id_filter:
            execution_id_filter = [execution_id_filter]
        elif config.whitelist:
            execution_id_filter = list(config.whitelist.keys())
            
    if execution_id_filter:
        payload["execution_id"] = execution_id_filter

    #------------info type filtering
    info_type_filter = (
        info_type_filter.strip() if info_type_filter is not None else None
    )
    
    info_type_whitelist= config.whitelist.get(execution_id_filter, {})
    
    if info_type_whitelist and info_type_filter and info_type_filter not in info_type_whitelist:
        raise ValueError(f"info_type_filter must be '' OR None OR one of {info_type_whitelist}")
    else:
        if info_type_filter:
            info_type_filter = [info_type_filter]
        elif info_type_whitelist:
            info_type_filter = list(info_type_whitelist.keys())
            

    if info_type_filter:
        payload["info_type"] = info_type_filter

    #-----------source type filtering
    source_type_filter = (
        source_type_filter.strip() if source_type_filter is not None else None
    )

    source_type_whitelist  = info_type_whitelist.get(source_type_filter, [])
    
    if source_type_whitelist and source_type_filter and source_type_filter not in source_type_whitelist:
        raise ValueError(f"source_type_filter must be '' OR None OR one of {list(source_type_whitelist.keys())}")
    else:
        if source_type_filter:
            source_type_filter = [source_type_filter]
        elif source_type_whitelist:
            source_type_filter = source_type_whitelist
        
    if source_type_filter:
        payload["source_type"] = source_type_filter
        
    #-----------instance number filtering
    if instance_number_filter is not None and instance_number_filter > 0:
        payload["instance_number"] = instance_number_filter
        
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
        raise ValueError(f"search limited history failed {e}") from e
        

def compress_search_limited_info(result: Any, limit: int) -> str:
    """Return compressed evidence chunks."""
    try:
        parsed = json.loads(result)
    except Exception as e:
        print(f"failed to with {e} while parsing json {result} ")
        return result
    if not isinstance(parsed, list):
        print(f"compress_search_evidence fails on {result}")
        return result
    if len(parsed) == 0:
        return str(result)
    allowed_per = limit // len(parsed)
    return_list = []
    for hit in parsed:
        try:
            compressed_hit = hit
            compressed_line = hit["content"]
            if not hit["source_type"] == "propose_relationship" and len(compressed_line) > allowed_per:
                #note that propose_relationship will always remain uncompressed, in original form
                compressed_line = compressed_line[:allowed_per] + f"...[truncated {len(compressed_line) - allowed_per} chars]"
            compressed_hit["content"] = compressed_line
            return_list.append(compressed_hit)
        except Exception as e:
            print(e)
            print(hit)
            return result
    return json.dumps(return_list, ensure_ascii=False, indent=2)
