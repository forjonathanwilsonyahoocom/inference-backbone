# inference-backbone/backbone-api/routers/retrieval.py

import json
from pathlib import Path
from collections import defaultdict
import re
import os
import anyio
from fastapi import APIRouter, HTTPException
from util.sorting import sort_identifiers
from projections.inference_contract.proposal_whitelist import WhitelistBuilder
from contracts.inference_contracts.artifact_identifier import ArtifactId
from contracts.general_contracts.comms import ContextExpansionRequest, SearchRequest
from util.chunker import chunk_text
from routers.search import perform_embedding_search

# Base directory where artifacts are stored
def get_base_dir():
    return Path(os.getenv("INDEXED_ARTIFACTS_DIR", "/srv/indexed-artifacts"))


# expected info_type and source_type for grist
WHITELIST_GRIST = "evidence"
WHITELIST_PROPOSAL = "propose_relationship"


whitelist_router = APIRouter()

async def get_whitelist_from_proposed_relationships_grist(execution_id: str):
    evidence_dir = get_base_dir() / WHITELIST_GRIST
    if not evidence_dir.exists():
        return {"error": f"{WHITELIST_GRIST} directory not found"}

    contents = []
    for file in evidence_dir.glob(f"{execution_id}_*.*"):
        if not file.is_file():
            continue

        try:
            with file.open(encoding="utf-8") as f:
                json_contents = json.load(f)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            continue

        if (
            isinstance(json_contents, dict)
            and json_contents.get("evidence_type") == WHITELIST_PROPOSAL
        ):
            contents.append(json_contents)

    return sorted(contents, key=lambda item: item.get("observed_at", ""))



def lower_camel_to_snake(text: str) -> str:
    try:
        return re.sub(r"(?<!^)(?=[A-Z])", "_", text).lower()
    except:
        return


#this was poor planning...
info_type_names = {"state": "AgentState",
                   "delta": "AgentStateDelta"}

def fix_info_type(s):
    if f := info_type_names.get(s):
        return f
    else:
        return s[0].upper()+s[1:]
        

@whitelist_router.get("/whitelist/proposed_relationships/{execution_id}")
async def whitelist_from_proposed_relationships(execution_id: str) -> list[dict]:
    """Return a list of all document identifiers with types for a given execution.

    The function recursively scans the directory ``BASE_DIR`` for files named
    ``{execution_id}*.*`` and returns the sorted list of
    identifiers.
    """
  
    whitelist_builder_map = defaultdict(lambda: WhitelistBuilder())
    
    for evidence_content in await get_whitelist_from_proposed_relationships_grist(execution_id):
      
        try:
            source_id = ArtifactId(evidence_content["metadata"]["args"]["source_id"])
            target_id = ArtifactId(evidence_content["metadata"]["args"]["target_id"])
            
            whitelist_builder_map[source_id.execution_id].allow_all_info(source_id.execution_id)
            
            whitelist_builder_map[source_id.execution_id].set_source_id(source_id.execution_id)
            
            whitelist_builder_map[source_id.execution_id].add_description("\n".join([f"### **hypothesis**: {evidence_content["metadata"]["args"]["about"]}",
                                                                                    f"**confidence** {evidence_content["metadata"]["args"]["confidence"]}",
                                                                                    "**suggests relationship**",
                                                                                    f"* source_id: {source_id}",
                                                                                    f"* relationship_type: {evidence_content["metadata"]["args"]["relationship_type"]}",
                                                                                    f"* target_id: {target_id}",
                                                                                    f"**because**: {evidence_content["metadata"]["args"]["explanation"]}"]))
            
            whitelist_builder_map[source_id.execution_id].allow_info_type(target_id.execution_id, fix_info_type(target_id.type_1), lower_camel_to_snake(target_id.type_2))
        except Exception as e:
            print(f"{evidence_content} caused {e}")
            
        
    results = []
    for execution_source, wlb in whitelist_builder_map.items():
        print("whitelist_from_proposed_relationships : source" , execution_source)
        whitelist, source_execution_id, description = wlb.build_for_edge_creation()
        
        results.append({"whitelist" : whitelist,
                        "source_execution_id" : source_execution_id,
                        "description" :  description})
        
    
    return results
        

@whitelist_router.post("/whitelist/context_expansion")
async def whitelist_from_task_for_context_expansion(payload: ContextExpansionRequest) -> dict:
    raw_chunks = chunk_text(payload.text)
    executions_to_allow = set()

    for idx, raw_chunk in enumerate(raw_chunks):
        search_for = SearchRequest(query=raw_chunk, info_type=["Task"])
        results = await perform_embedding_search(search_for)

        for result in results:
            # Filter by distance
            if result["distance"] <= payload.distance_cutoff:
                # Add execution_id to the set
                execution_id = result["properties"].get("execution_id")
                if execution_id:
                    executions_to_allow.add(execution_id)     

    wlb = WhitelistBuilder()

    incoming_whitelist = payload.whitelist or {"AgentState": [None]}
    for execution_id in executions_to_allow:
        for info_type, source_types in incoming_whitelist.items():
            for source_type in source_types:
                if source_type == "*":
                    source_type = None
                wlb.allow_info_type(execution_id, info_type, source_type)

        wlb.add_description(f"execution_id {execution_id} seems to have some related context")

    whitelist, description = wlb.build_for_context_expansion()
        
        
    return {"whitelist" : whitelist, "description" :  description}
        
        
        
