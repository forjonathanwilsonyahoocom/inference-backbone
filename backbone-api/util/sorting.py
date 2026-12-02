from typing import List, Dict, Tuple
from contracts.inference_contracts.artifact_identifier import get_artifact_id_number, ArtifactIdPart
import re

def sort_by_type_1(s: str) -> Tuple[int, ...]:
    """
    Return a key that can be used to sort the string *s*.

    For strings of the form

        uuid_<t1>_<id1>
        uuid_<t1>_<id1>_uuid_<t1>_<id1>

    the key is

        (int(id1), int(id2))    # if both parts are present
        (int(id1),)             # if only one part

    Parameters
    ----------
    s : str
        One element from the list you want to sort.

    Returns
    -------
    tuple[int, ...]
        The sort key.
    """
    if '#' in s:
        first, second = s.split('#', 1)
        n1 = (int(get_artifact_id_number(first, ArtifactIdPart.TYPE_1)),)
        n2 = (int(get_artifact_id_number(second, ArtifactIdPart.TYPE_1)),)
        # Combine into a tuple that sorts by first then second
        return n1 + n2
    else:
        return (int(get_artifact_id_number(s, ArtifactIdPart.TYPE_1)))

def sort_identifiers(strings: List[str]) -> List[str]:
    """
    Return a new list sorted by the trailing number(s).

    Parameters
    ----------
    strings : list[str]
        The list to sort.

    Returns
    -------
    list[str]
        A new list, sorted in ascending order.
    """
    return sorted(strings, key=sort_by_type_1)

