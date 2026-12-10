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


# Base directory where artifacts are stored
def get_base_dir():
    return Path(os.getenv("INDEXED_ARTIFACTS_DIR", "/srv/indexed-artifacts"))


# expected info_type and source_type for grist
WHITELIST_GRIST = "evidence"
WHITELIST_PROPOSAL = "proposed_relationship"


whitelist_router = APIRouter()

async def get_whitelist_from_proposed_relationships_grist(execution_id: str):
    evidence_dir = get_base_dir() / WHITELIST_GRIST
    if not evidence_dir.exists():
        return {"error": f"{WHITELIST_GRIST} directory not found"}

    files = []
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
            files.append(json_contents)  # Append json_contents instead if you want the parsed data

    return sorted(files)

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
        
        
        
    results = []
    for execution_source, wlb in whitelist_builder_map.items():
        print("whitelist_from_proposed_relationships : source" , execution_source)
        whitelist, description = wlb.build()
        

        results.append({"whitelist" : whitelist, "description" :  whitelist})
        
    
    return results
        
    

