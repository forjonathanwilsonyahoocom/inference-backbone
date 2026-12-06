import re

from typing import Annotated, Literal
from pydantic import AfterValidator
from pydantic_core import core_schema
from enum import Enum

"""
test_string1 = "01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30"
test_string2 = "01a242d6-d651-71e5-926b-b48655ae1e26_state_0"
test_string3 = "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_02"
test_string4 = "01a242d6-d651-71e5-926b-b48655ae1e26"

print(validate_artifact_id(test_string1))  # Should match
print(validate_artifact_id(test_string2))  # Should match
print(validate_artifact_id(test_string3))  # Should not match
print(validate_artifact_id(test_string4))  # Should not match
"""

_ARTIFACT_ID_PATTERN = re.compile(
    r"[0-9a-f]{8}-"
    r"[0-9a-f]{4}-"
    r"7[0-9a-f]{3}-"
    r"[89ab][0-9a-f]{3}-"
    r"[0-9a-f]{12}"
    r"(?:_[a-z]+_(?:0|[1-9][0-9]*))+"
)

VALIDATION_ERROR_MESSAGE = "Expected UUID7[_type_number]+ identifier, EXAMPLES: [01a242d6-d651-71e5-926b-b48655ae1e26_state_23, 01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30]"

def validate_artifact_id(value: str) -> str:
    if not _ARTIFACT_ID_PATTERN.fullmatch(value):
        raise ValueError(VALIDATION_ERROR_MESSAGE)
    return value


class ArtifactId(str):

    def __new__(cls, value: str):
        if not isinstance(value, str):
            raise TypeError("ArtifactId must be constructed from a string")

        if not _ARTIFACT_ID_PATTERN.fullmatch(value):
            raise ValueError(VALIDATION_ERROR_MESSAGE)

        return super().__new__(cls, value)

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        return core_schema.no_info_after_validator_function(
            cls,
            core_schema.str_schema()
        )

    @property
    def execution_id(self) -> str:
        return self.split("_")[0]

    @property
    def components(self) -> list[tuple[str, int]]:
        parts = self.split("_")
        return [
            (parts[i], int(parts[i + 1]))
            for i in range(1, len(parts), 2)
        ]

    @property
    def type_1(self) -> str:
        return self.split("_")[1]

    @property
    def number_1(self) -> int:
        return int(self.split("_")[2])

    @property
    def type_2(self) -> Optional[str]:
        parts = self.split("_")
        return parts[3] if len(parts) > 3 else None

    @property
    def number_2(self) -> Optional[int]:
        parts = self.split("_")
        return int(parts[4]) if len(parts) > 4 else None


class ArtifactIdPart(str, Enum):
    EXECUTION_ID = 0
    TYPE_1 = 1
    TYPE_2 = 3

def get_artifact_id_part(id: ArtifactId, part: ArtifactIdPart) -> str:
    if part == ArtifactIdPart.EXECUTION_ID:
        return id.execution_id
    elif part == ArtifactIdPart.TYPE_1:
        return id.type_1
    elif part == ArtifactIdPart.TYPE_2:
        return id.type_2
    else:
        raise ValueError(f"get_artifact_id_part {part} unexpected id form {id}")    

def get_artifact_id_number(id: ArtifactId, part: ArtifactIdPart) -> str:
    if part == ArtifactIdPart.EXECUTION_ID:
        return id.execution_id
    elif part == ArtifactIdPart.TYPE_1:
        return id.number_1
    elif part == ArtifactIdPart.TYPE_2:
        return id.number_2
    else:
        raise ValueError(f"get_artifact_id_number {part} unexpected id form {id}")    
