import requests
import json
from typing import Any, Optional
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
        def search_limited_info(about: str,
                                query: str, 
                                limit: int, 
                                execution_id_filter: Optional[str] = None, 
                                info_type_filter: Optional[str] = None, 
                                source_type_filter: Optional[str] = None, 
                                instance_number_filter: Optional[int] = None) -> str:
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
info_type_filter : Optional[str]
    optional filter for chunk source, type filters available:
    {"FinalAnswer",
     "Task",
     "AgentState",
     "AgentStateDelta",
     "Claim",
     "Evidence",
     "Episode"}
instance_number_filter : int
    optional filter for chunk source

Returns
-------
str
    JSON‑encoded list of ranked info chunks. Empty list if none.
    NOTE: returned ids are in the form <execution_id>_<provenance identifiers>
    
"""
            return search_limited_info_function(config=self.config, 
                                                about=about, 
                                                query=query, 
                                                limit=limit, 
                                                execution_id_filter=execution_id_filter, 
                                                source_type_filter=source_type_filter,
                                                instance_number_filter=instance_number_filter, 
                                                info_type_filter=info_type_filter) 
        return search_limited_info
                

def search_limited_info_function(config: AgentRequestInfoLimiter,
                                 about: str,
                                 query: str, 
                                 limit: int, 
                                 execution_id_filter:  Optional[str] = None,
                                 source_type_filter: Optional[str] = None, 
                                 instance_number_filter: Optional[int] = None, 
                                 info_type_filter: Optional[str] = None) -> str:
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

    result_list = []
    
    def execute_search(
        execution_id,
        info_type,
        source_types,
    ):
        payload = {
            "query": query,
            "limit": limit,
        }

        if execution_id:
            payload["execution_id"] = [execution_id]

        if info_type:
            payload["info_type"] = [info_type]

        if source_types:
            payload["source_type"] = source_types

        if instance_number_filter is not None:
            payload["instance_number"] = [instance_number_filter]

        try:
            resp = requests.post("http://backbone-api:8000/search/info", json=payload, timeout=10)
            resp.raise_for_status()
            
            for hit in resp.json():
                compressed_hit = {"id": hit["properties"]["item_id"],
                                  "source_type": hit["properties"]["source_type"],
                                  "info_type": hit["properties"]["info_type"],
                                  "content": hit["properties"]["content"],
                                  "distance": hit["distance"],
                                 }
                result_list.append(compressed_hit)
            
        except Exception as e:
            raise ValueError(f"search limited history failed {e}") from e
            
    #-----------filter normalization
    selected_execution_id = execution_id_filter.strip() if execution_id_filter is not None else None
    info_type_filter = info_type_filter.strip() if info_type_filter is not None else None
    source_type_filter = source_type_filter.strip() if source_type_filter is not None else None
    
    #-----------execution id filtering
    if selected_execution_id and config.whitelist:
        if selected_execution_id not in config.whitelist:
            raise ValueError(f"execution_id_filter must be one of {list(config.whitelist.keys())}")

    execution_ids = (
        [selected_execution_id]
        if selected_execution_id
        else list(config.whitelist.keys()) if config.whitelist
        else None
    )
    skipped_combinations = []
    searches_made = 0
    for selected_execution_id in (execution_ids or [None]):
     
        #------------info type filtering
        info_type_whitelist= config.whitelist.get(selected_execution_id, {})
        
        if info_type_whitelist and info_type_filter and info_type_filter not in info_type_whitelist:
            raise ValueError(f"info_type_filter must be '' OR None OR one of {list(info_type_whitelist.keys())}")
                
        info_types = (
            [info_type_filter]
            if info_type_filter
            else list(
                {key for key in info_type_whitelist.keys() if key in {"FinalAnswer", "Episode", "Task"}}
            )
            if info_type_whitelist
            else None)


        for selected_info_type in (info_types or [None]):
            #-----------source type filtering
            
            source_type_whitelist= info_type_whitelist.get(selected_info_type, [])
            
            if source_type_whitelist and source_type_filter and source_type_filter not in source_type_whitelist:
                skipped_combinations.append(
                    (selected_execution_id, selected_info_type)
                )
                print(f"source_type_filter {source_type_filter} not in {selected_info_type} source whitelist {source_type_whitelist}") 
                continue
            
            searches_made = searches_made + 1
            source_types = (
                 [source_type_filter]
                 if source_type_filter
                 else source_type_whitelist if source_type_whitelist
                 else None
            )
            
            execute_search(
                selected_execution_id,
                selected_info_type,
                source_types,
                )                
                
    if searches_made == 0 and len(skipped_combinations) > 0:
        raise ValueError(f"requested source_type_filter {source_type_filter} was beyond limited scope")
        
    result_list.sort(key=lambda item: item["distance"])
    
    return json.dumps(result_list[:limit], ensure_ascii=False, indent=2)
        

def compress_search_limited_info(result: Any, limit: int) -> str:
    """Return compressed evidence chunks."""
    try:
        parsed = json.loads(result)
    except Exception as e:
        print(f"failed to compress_search_limited_info with {e} while parsing json {result} ")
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
