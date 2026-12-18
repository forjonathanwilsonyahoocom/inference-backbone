
#this `state` here is an ExtendedAgentState that is carrying 
#the canonical ids

def agent_state_extractor(observed_keys: set, to_dict: dict, state: dict):
    collected = []
       
    if state["contains"]["state_parts"].get("observations",[]):
        collected.append("## observations on this range: ")
        for item in state["contains"]["state_parts"].get("observations",[]):
            collected.append(f"""* id `{item["id"]}`: {item["contains"]["statement"]} based on {item["contains"]["source"]} confidence: {item["contains"]["confidence"]}""")

    if state["contains"]["state_parts"].get("understandings",[]):
        collected.append("## formed ideas on this range: ")
        for item in state["contains"]["state_parts"].get("understandings",[{"concept" : "we learned nothing", "detail" : "no evidence"}]):
            collected.append(f"""* id `{item["id"]}`: {item["contains"]["concept"]} is {item["contains"]["detail"]} confidence: {item["contains"]["confidence"]}""")
    
    if state["contains"]["state_parts"].get("hypotheses",[]):
        collected.append("## info on this range suggests: ")
        for item in state["contains"]["state_parts"].get("hypotheses",[{"hypothesis" : "we learned nothing", "confidence" : 0.1}]):
            collected.append(f"""* id `{item["id"]}`: {item["contains"]["hypothesis"]} confidence: {item["contains"]["confidence"]}""")

    if state["contains"]["state_parts"].get("completed_steps",[]):
        collected.append("## on this range agent appears to have: ")
        for item in state["contains"]["state_parts"].get("completed_steps",[{"step" : "nothing", "result" : "nothing"}]):
            collected.append(f"""* id `{item["id"]}`: tried: {item["contains"]["step"]} saw: {item["contains"]["result"]} confidence: {item["contains"]["confidence"]}""")
                
    
    if state["contains"]["state_parts"].get("decisions",[]):
        collected.append("## on this range agent appears to have: ")
        for item in state["contains"]["state_parts"].get("decisions",[{"decided" : "nothing", "status" : "none"}]):
            collected.append(f"""* id `{item["id"]}`: considered: {item["contains"]["subject"]} specifically: {item["contains"]["question"]} with status: {item["contains"]["status"]} confidence: {item["contains"]["confidence"]}""")
                
    
    to_dict["from"] = state["info"]["instance_number_start"]
    to_dict["to"] = state["info"]["instance_number_end"]
    to_dict["summary"] = "\n\n".join(collected)
        
    return observed_keys,  to_dict
