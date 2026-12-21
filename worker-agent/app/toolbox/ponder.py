from langchain.tools import tool
from typing import  Any
import json



@tool
def ponder(about: str, 
           thoughts: str) -> str:
    
    """pass reasoning or information foreward to next agent

    Parameters
    ----------
    about : str
        A short description of what the call is about, hint for summarization and retrieval.
    thoughts : str
        any text you would like to pass forward to future reasoning.

    Returns
    -------
    str
        JSON‑encoded representation of arguments.
        
    """

    payload = {
        "originally_about": about,
        "thoughts": thoughts,
    }
   
    return json.dumps(payload, ensure_ascii=False, indent=2)
        

def compress_ponder(result: Any, limit: int) -> str:
    """Return unmodified."""
    
    return result
