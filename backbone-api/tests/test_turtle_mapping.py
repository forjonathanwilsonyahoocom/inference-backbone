"""
Tests for the pydantic-to-Turtle mapping in projections/graphdb/turtle.py.

Covers the evidence contract (contracts/inference_contracts/evidence.py) and
the InfoContainer shape used by write_object_to_graphdb.

These tests exercise the pure projection layer (field_mapping_from_model,
get_nested_attr, build_node_turtle, object_to_turtle) without any network or
GraphDB transport, so they run fully offline.
"""

import pytest
from datetime import datetime
from typing import List, Optional, Dict
from pydantic import BaseModel

from rdflib import RDF, Graph, Literal, URIRef, BNode

from contracts.inference_contracts.evidence import Evidence
from contracts.inference_contracts.info import InfoContainer, InfoNode
from contracts.inference_contracts.artifact_identifier import camelcase

from projections.graphdb.turtle import (
    file_iri,
    field_mapping_from_model,
    get_nested_attr,
    build_node_turtle,
    object_to_turtle,
    EX,
)


# A fresh namespace + type URI used across the tests.
TEST_EX = URIRef("http://example.org/")
TEST_TYPE = URIRef("http://example.org/Evidence")

def make_evidence(**overrides) -> Evidence:
    """Build a valid Evidence instance with sensible defaults."""
    base = {
        "evidence_id": "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1",
        "execution_id": "01a242d6-d651-71e5-926b-b48655ae1e26",
        "instance_number": 0,
        "iteration": 0,
        "evidence_type": "DocumentExcerpt",
        "content": "The quick brown fox jumps over the lazy dog.",
        "content_hash": "abc123",
        "model_name": "gpt-4",
        "source_type": "File",
        "source_name": "report.txt",
        "observed_at": datetime(2024, 1, 2, 3, 4, 5),
        "retrieved_at": datetime(2024, 1, 2, 3, 5, 5),
        "extraction_method": "Regex",
        "worker_version": "1.2.3",
    }
    base.update(overrides)
    return Evidence.model_validate(base)


def make_info_container_with_evidence(evidence: Evidence) -> InfoContainer[Evidence]:
    base = InfoContainer(info=InfoNode( id= "01a242d6-d651-71e5-926b-b48655ae1e26_someinfo_1",
                                        source_id= "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1",
                                        execution_id = "01a242d6-d651-71e5-926b-b48655ae1e26",
                                        model = "ornith",
                                        instance_number_start = 0,
                                        instance_number_end = 1,
                                        content_hash = "somehash"
                                    ),
                         contains=evidence)
    return base

# ---------------------------------------------------------------------------
# file_iri
# ---------------------------------------------------------------------------


def test_file_iri_encodes_location_and_identifier():
    iri = file_iri("report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1")
    assert isinstance(iri, URIRef)
    assert str(iri) == (
        "http://backbone-api:8000/file/report.txt/"
        "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1"
    )


# ---------------------------------------------------------------------------
# field_mapping_from_model
# ---------------------------------------------------------------------------


def test_field_mapping_covers_every_evidence_field():
    mapping = field_mapping_from_model(make_evidence(), EX)
    # One entry per declared field on the Evidence model.
    assert len(mapping) == len(Evidence.model_fields)
    # Entries are ordered (attr_name, predicate, transform) tuples.
    assert all(isinstance(entry, tuple) and len(entry) == 3 for entry in mapping)
    # attr_names are just the field names (no nested prefix here).
    assert [name for name, _, _ in mapping] == list(Evidence.model_fields)


def test_default_predicate_is_has_camelcase_field():
    mapping = field_mapping_from_model(make_evidence(), EX)
    # First field, no prefix -> has<CamelCaseField>.
    name, predicate, _ = mapping[0]
    assert name == "evidence_id"
    assert camelcase("has_evidence_id") == "hasEvidenceId"
    assert predicate == EX["hasEvidenceId"]


def test_datetime_fields_get_isodate_transform():
    mapping = field_mapping_from_model(make_evidence(), EX)
    for name, _, transform in mapping:
        if name == "observed_at":
            dt = datetime(2024, 1, 2, 3, 4, 5)
            result = transform(dt)
            # The datetime transform returns an ISO string; build_node_turtle
            # wraps it in a Literal when adding to the graph.
            assert isinstance(result, str)
            assert result == "2024-01-02T03:04:05"


def test_field_mapping_from_model_handles_nested_prefix():
    mapping = field_mapping_from_model(make_info_container_with_evidence(make_evidence()), EX, "info.")
    names = [name for name, _, _ in mapping]
    assert "info.info" in names
    assert "info.contains" in names
    # Nested fields keep the "info." prefix.
    info_entry = next(n for n in names if n.startswith("info."))
    assert info_entry == "info.info"


# ---------------------------------------------------------------------------
# get_nested_attr
# ---------------------------------------------------------------------------


def test_get_nested_attr_traverses_nested_object():
    container = InfoContainer[Dict](
        info=InfoNode(id="01a242d6-d651-71e5-926b-b48655ae1e26_state_0", execution_id="01a242d6-d651-71e5-926b-b48655ae1e26"),
        contains={"key": "value"},
    )
    # info.* paths traverse into the nested InfoNode.
    assert get_nested_attr(container, "info.id") == "01a242d6-d651-71e5-926b-b48655ae1e26_state_0"
    assert get_nested_attr(container, "info.execution_id") == "01a242d6-d651-71e5-926b-b48655ae1e26"
    # contains.* traverses into the dict.
    assert get_nested_attr(container, "contains.key") == "value"


def test_get_nested_attr_returns_default_when_missing():
    container = InfoContainer[Dict](
        info=InfoNode(id="01a242d6-d651-71e5-926b-b48655ae1e26_state_0", execution_id="01a242d6-d651-71e5-926b-b48655ae1e26"),
        contains={},
    )
    assert get_nested_attr(container, "info.missing", default="SENTINEL") == "SENTINEL"
    assert get_nested_attr(container, "contains.empty", default=None) is None


# ---------------------------------------------------------------------------
# build_node_turtle
# ---------------------------------------------------------------------------


def test_build_node_adds_type_and_scalar_triples():
    g = Graph()
    entity = make_evidence(content="hello world")
    mapping = field_mapping_from_model(entity, EX)

    build_node_turtle(g, file_iri("report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1"),
                      TEST_TYPE, entity, mapping)

    subject = file_iri("report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1")
    # rdf:type triple present.
    type_triples = [(s, p, o) for (s, p, o) in g if s == subject and p == RDF.type]
    assert len(type_triples) == 1
    assert type_triples[0][2] == TEST_TYPE

    # hasEvidenceId present.
    id_triples = [(s, p, o) for (s, p, o) in g if s == subject and p == EX["hasEvidenceId"]]
    assert len(id_triples) == 1
    assert id_triples[0][2].toPython() == "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1"

    # hasContent present and stringified.
    content_triples = [(s, p, o) for (s, p, o) in g if s == subject and p == EX["hasContent"]]
    assert len(content_triples) == 1
    assert content_triples[0][2].toPython() == "hello world"


def test_build_node_skips_none_values():
    g = Graph()
    entity = make_evidence(source_name=None)
    mapping = field_mapping_from_model(entity, EX)

    build_node_turtle(g, file_iri("report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1"),
                      TEST_TYPE, entity, mapping)

    subject = file_iri("report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1")
    source_name = EX["hasSourceName"]
    source_triples = [(s, p, o) for (s, p, o) in g if s == subject and p == source_name]
    assert source_triples == []


def test_build_node_skips_none_inside_collection():
    """A collection containing a None entry should skip only that entry."""
    g = Graph()

    # Build a small custom model with a list field for a targeted test.
    class WithList(BaseModel):
        values: List[Optional[str]] = []
    WithList.model_rebuild()
    
    entity = WithList(values=["a", None, "b"])

    mapping = field_mapping_from_model(entity, EX)
    
    build_node_turtle(g, file_iri("f.txt", "id"), TEST_TYPE, entity, mapping)
    
    subject = file_iri("f.txt", "id")
    # The single mapping entry carries the dotted attr_name; derive the predicate
    # from the mapping rather than hard-coding it.
    _, predicate, _ = mapping[0]
    terms = sorted(
        o.toPython()
        for (s, p, o) in g
        if s == subject and p == predicate
    )
    assert terms == ["a", "b"]


# ---------------------------------------------------------------------------
# object_to_turtle
# ---------------------------------------------------------------------------


def test_object_to_turtle_serializes_to_string():
    entity = make_evidence(content="The quick brown fox.")
    mapping = field_mapping_from_model(entity, EX)

    turtle = object_to_turtle(entity, mapping, "report.txt", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1", "Evidence")

    assert isinstance(turtle, str)
    # rdflib auto-generates an anonymous prefix label (ns1:, ns2:, ...).
    assert "a " in turtle  # rdf:type -> rendered as "a ns1:..."
    assert "ns1:hasEvidenceId" in turtle
    assert "ns1:hasContent" in turtle
    assert "The quick brown fox." in turtle


def test_object_to_turtle_reuses_shared_graph_for_batching():
    """Passing an existing graph accumulates triples across calls."""
    shared = Graph()
    mapping = field_mapping_from_model(make_evidence(), EX)

    object_to_turtle(make_evidence(content="first", evidence_id="01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1"), mapping, "report.txt", "id_1", "Evidence", graph=shared)
    object_to_turtle(make_evidence(content="second", evidence_id="01a242d6-d651-71e5-926b-b48655ae1e26_evidence_2"), mapping, "report.txt", "id_2", "Evidence", graph=shared)

    #subjects will end up being the set of uri refs
    subjects = {s for (s, _, _) in shared}
    assert len(subjects) == 2
    # 2 rdf:type + 2 * len(mapping) predicates across two distinct subjects.
    assert len(shared) == 2 * len(mapping) + 2


def test_object_to_turtle_without_graph_is_fresh():
    mapping = field_mapping_from_model(make_evidence(), EX)
    turtle = object_to_turtle(make_evidence(content="solo"), mapping, "report.txt", "id_1", "Evidence")
    # Fresh graph each call -> exactly one rdf:type triple.
    assert turtle.count("\n") >= 1
    assert turtle.count("a ns1:") == 1


# ---------------------------------------------------------------------------
# write_object_to_graphdb mapping selection
# ---------------------------------------------------------------------------


def test_write_object_to_graphdb_uses_evidence_mapping():
    # We only assert the projection (mapping + turtle) happens correctly;
    # the network POST is not exercised here.
    entity = make_evidence(content="network free", extraction_method=None)
    mapping = field_mapping_from_model(entity, EX)

    turtle = object_to_turtle(entity, mapping, "evidence", "01a242d6-d651-71e5-926b-b48655ae1e26_evidence_1", "Evidence")

    assert "ns1:hasEvidenceId" in turtle
    assert "ns1:hasContent" in turtle
    # extraction_method was None -> no hasExtractionMethod triple.
    assert "hasExtractionMethod" not in turtle


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
