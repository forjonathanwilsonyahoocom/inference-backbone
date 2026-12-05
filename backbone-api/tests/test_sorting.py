import pytest
from util.sorting import sort_identifiers


def test_basic_type_1_id_sorting():
    """regular type 1 identifiers can be sorted"""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    sort_this = [f"{base_id}_evidence_10",
                f"{base_id}_evidence_4",
                f"{base_id}_evidence_1",
                f"{base_id}_evidence_2",
                 ]

    sorted_list = sort_identifiers(sort_this)
    
    assert f"{base_id}_evidence_10" == sorted_list[-1]
    assert f"{base_id}_evidence_1" == sorted_list[0]
    assert f"{base_id}_evidence_2" == sorted_list[1]
    assert f"{base_id}_evidence_4" == sorted_list[2]


def test_type_1_id_sorting_when_a_type_2_is_present():
    """regular type 1 identifiers can be sorted without regards to type 2"""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    sort_this = [f"{base_id}_evidence_10_anothertype_1",
                f"{base_id}_evidence_4_anothertype_2",
                f"{base_id}_evidence_1_anothertype_10",
                f"{base_id}_evidence_2_anothertype_4",
                 ]

    sorted_list = sort_identifiers(sort_this)
    
    assert f"{base_id}_evidence_10_anothertype_1" == sorted_list[-1]
    assert f"{base_id}_evidence_1_anothertype_10" == sorted_list[0]
    assert f"{base_id}_evidence_2_anothertype_4" == sorted_list[1]
    assert f"{base_id}_evidence_4_anothertype_2" == sorted_list[2]

def test_type_1_id_sorting_when_a_type_3_is_present():
    """regular type 1 identifiers can be sorted without regards to type 2"""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    sort_this = [f"{base_id}_evidence_10_anothertype_1_imaginedtype_50",
                f"{base_id}_evidence_4_anothertype_2_imaginedtype_50",
                f"{base_id}_evidence_1_anothertype_10_imaginedtype_50",
                f"{base_id}_evidence_2_anothertype_4_imaginedtype_50",
                 ]

    sorted_list = sort_identifiers(sort_this)
    
    assert f"{base_id}_evidence_10_anothertype_1_imaginedtype_50" == sorted_list[-1]
    assert f"{base_id}_evidence_1_anothertype_10_imaginedtype_50" == sorted_list[0]
    assert f"{base_id}_evidence_2_anothertype_4_imaginedtype_50" == sorted_list[1]
    assert f"{base_id}_evidence_4_anothertype_2_imaginedtype_50" == sorted_list[2]




def test_basic_type_1_id_edge_sorting():
    """regular type 1 identifiers can be sorted"""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    sort_this = [f"{base_id}_evidence_10~supports~{base_id}_evidence_10~{base_id}",
                f"{base_id}_evidence_4~supports~{base_id}_evidence_10~{base_id}",
                f"{base_id}_evidence_4~supports~{base_id}_evidence_2~{base_id}",
                f"{base_id}_evidence_4~supports~{base_id}_evidence_1~{base_id}",
                f"{base_id}_evidence_1~supports~{base_id}_evidence_10~{base_id}",
                f"{base_id}_evidence_2~supports~{base_id}_evidence_10~{base_id}",
                 ]

    sorted_list = sort_identifiers(sort_this)
    
    assert f"{base_id}_evidence_10~supports~{base_id}_evidence_10~{base_id}" == sorted_list[-1]
    assert f"{base_id}_evidence_1~supports~{base_id}_evidence_10~{base_id}" == sorted_list[0]
    assert f"{base_id}_evidence_2~supports~{base_id}_evidence_10~{base_id}" == sorted_list[1]
    assert f"{base_id}_evidence_4~supports~{base_id}_evidence_1~{base_id}" == sorted_list[2]
    assert f"{base_id}_evidence_4~supports~{base_id}_evidence_2~{base_id}" == sorted_list[3]
    assert f"{base_id}_evidence_4~supports~{base_id}_evidence_10~{base_id}" == sorted_list[4]
    


def test_basic_type_1_edge_sorting_when_type_2_is_present():
    """regular type 1 identifiers can be sorted"""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    sort_this = [f"{base_id}_evidence_10_part_2~supports~{base_id}_evidence_10~{base_id}",
                f"{base_id}_evidence_4_part_2~supports~{base_id}_evidence_10~{base_id}",
                f"{base_id}_evidence_1~supports~{base_id}_evidence_10_part_2~{base_id}",
                f"{base_id}_evidence_1~supports~{base_id}_evidence_1_part_2~{base_id}",
                f"{base_id}_evidence_1~derived_from~{base_id}_evidence_3_part_2~{base_id}",
                f"{base_id}_evidence_2~supports~{base_id}_evidence_10~{base_id}",
                 ]

    sorted_list = sort_identifiers(sort_this)
    
    assert f"{base_id}_evidence_10_part_2~supports~{base_id}_evidence_10~{base_id}" == sorted_list[-1]
    assert f"{base_id}_evidence_1~supports~{base_id}_evidence_1_part_2~{base_id}" == sorted_list[0]
    assert f"{base_id}_evidence_1~derived_from~{base_id}_evidence_3_part_2~{base_id}" == sorted_list[1]
    assert f"{base_id}_evidence_1~supports~{base_id}_evidence_10_part_2~{base_id}" == sorted_list[2]
    assert f"{base_id}_evidence_2~supports~{base_id}_evidence_10~{base_id}" == sorted_list[3]
    assert f"{base_id}_evidence_4_part_2~supports~{base_id}_evidence_10~{base_id}" == sorted_list[4]
