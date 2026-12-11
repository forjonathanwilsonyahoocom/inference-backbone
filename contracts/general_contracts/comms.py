from pydantic import BaseModel
from typing import List

class SearchRequest(BaseModel):
    query: str
    limit: int = 8
    execution_id: List[str] | None = None
    source_type: List[str] | None = None
    instance_number: List[int] | None = None # numbering within the execution
    info_type: List[str] | None = None # for InfoChunks
    
class WebSearchRequest(BaseModel):
    query: str


class WebFetchRequest(BaseModel):
    url: str


class SearchGraphRequest(BaseModel):
    query_name: str
    limit: int = 8
    seed_ids: List[str]

class TextRequest(BaseModel):
    text: str
