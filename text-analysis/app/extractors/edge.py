
def evidence_claim_edge_extractor(observed_keys: set, to_dict: dict, v: dict):
    for k in v.keys():
        observed_keys.add(k)
        
    to_dict["claim_id"] = v["target_id"]
    to_dict["evidence_id"] = v["source_id"]
    to_dict["support"] = v["weight"]
    
    return observed_keys,  to_dict
