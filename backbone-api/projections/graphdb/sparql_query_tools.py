
from rdflib import Literal
from typing import List

def transform_id_list_to_literal(id_list: List[str]) -> str:

    if not execution_ids:
        return []

    # Literal.n3() safely renders each value as a SPARQL literal,
    # including quotes and other characters that need escaping.
    return" ".join(Literal(item_id).n3() for item_id in id_list)

