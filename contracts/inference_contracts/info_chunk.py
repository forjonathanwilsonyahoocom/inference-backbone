from pydantic import BaseModel

class InfoChunk(BaseModel):
    chunk_id: str | None = None #a content based uuid
    execution_id: str #everything comes from executions
    source_id: str #the id of the source this was derived from
    source_type: str | None = None #subtype, toolname or agent state section
    item_id: str | None = None #id assigned to derived item 
    info_type: str #the source object type
    instance_number_start: int = 0 #only used as lower bound when range of iterations results in this
    instance_number: int # source object numbering within the execution
    
    chunk_size: int = 1000
    chunk_overlap_start: int = 200
    chunk_overlap_end: int = 200
    
    content: str

    chunk_index: int
    chunk_count: int

    embedding_model: str | None = None

