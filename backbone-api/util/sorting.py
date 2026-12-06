from typing import List, Dict, Tuple
from contracts.inference_contracts.artifact_identifier import  ArtifactId
import re

def sort_by_type_1_id(s: str) -> Tuple[int, ...]:
    """
    Return a key that can be used to sort the string *s*.

    For strings of the form

        uuid_<t1>_<id1>
        uuid_<t1>_<id1>~<edge_type>~uuid_<t1>_<id2>~<edge_id>
        uuid_<t1>_<id1>_<t2>_<id3>~<edge_type>~uuid_<t1>_<id2>_<t2>_<id4>~<edge_id>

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
    if '~' in s:
        first, edge_type ,second, edge_id = s.split('~')
        source_id = ArtifactId(first)
        target_id = ArtifactId(second)

        n1 = (source_id.number_1, )
        n2 = (target_id.number_1, )
        # Combine into a tuple that sorts by first then second
        return n1 + n2
    else:
        solo = ArtifactId(s)
        return solo.number_1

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
    return sorted(strings, key=sort_by_type_1_id)

