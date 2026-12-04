import re

from typing import Annotated, Literal
from pydantic import AfterValidator

from enum import Enum

"""
test_string1 = "0f2daae0-d8a7-4734-8766-d086baaaef18_state_23_observation_30"
test_string2 = "0f2daae0-d8a7-4734-8766-d086baaaef18_state_0"
test_string3 = "0f2daae0-d8a7-4734-8766-d086baaaef18_evidence_02"
test_string4 = "0f2daae0-d8a7-4734-8766-d086baaaef18"

print(validate_artifact_id(test_string1))  # Should match
print(validate_artifact_id(test_string2))  # Should match
print(validate_artifact_id(test_string3))  # Should not match
print(validate_artifact_id(test_string4))  # Should not match
"""

_ARTIFACT_ID_PATTERN = re.compile(
    r"[0-9a-f]{8}-"
    r"[0-9a-f]{4}-"
    r"4[0-9a-f]{3}-"
    r"[89abAB][0-9a-f]{3}-"
    r"[0-9a-f]{12}"
    r"(?:_[a-z]+_(?:0|[1-9][0-9]*))+"
)

def validate_artifact_id(value: str) -> str:
    if not _ARTIFACT_ID_PATTERN.fullmatch(value):
        raise ValueError("Expected UUID4[_type_number]+ identifier, EXAMPLES: [0f2daae0-d8a7-4734-8766-d086baaaef18_state_23, 0f2daae0-d8a7-4734-8766-d086baaaef18_state_23_observation_30]")
    return value


ArtifactId = Annotated[str, AfterValidator(validate_artifact_id)]


class ArtifactIdPart(str, Enum):
    EXECUTION_ID = 0
    TYPE_1 = 1
    TYPE_2 = 3

def get_artifact_id_part(id: ArtifactId, part: ArtifactIdPart) -> str:
    try:
        return id.split("_")[int(part.value)]
    except Exception as e:
        print(f"{e} get_artifact_id_part {part.value} unexpected id form {id}")
        return None

def get_artifact_id_number(id: ArtifactId, part: ArtifactIdPart) -> str:
    try:
        parts = id.split("_")
        if part == ArtifactIdPart.EXECUTION_ID:
            return parts[int(part.value)]
            
        return parts[int(part.value)+1]
    except Exception as e:
        print(f"{e} get_artifact_id_number {part} unexpected id form {id}")
        return None
