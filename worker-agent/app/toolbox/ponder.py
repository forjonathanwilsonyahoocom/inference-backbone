from langchain.tools import tool
from typing import Any, Optional
import json



@tool
def ponder(
    about: str,
    hypothesis: Optional[str] = None,
    decision: Optional[str] = None, 
) -> str:
    """
    pass reasoning or information foreward to next agent

    Parameters
    ----------
    about : str
        A short description of what the call is about, hint for summarization and retrieval.
    hypothesis : Optional[str]
        any hypothesis you would like to pass forward to future reasoning.
    decision : Optional[str]
        any decision or conclusion you want to forward.

    Returns
    -------
    str
        JSON‑encoded representation of arguments.
    """

    payload = {
        "about": about,
    }
    if hypothesis and hypothesis.strip():
        payload["hypothesis"] = hypothesis.strip()
    if decision and decision.strip():
        payload["decision"] = decision.strip()

    return json.dumps(payload, ensure_ascii=False, indent=2)


def compress_ponder(result: Any, limit: int) -> str:
    """Return unmodified."""
    return result