import pytest
from fastapi.testclient import TestClient
from routers.retrieval import retrieval_router
from main import app
import os
import tempfile
import shutil
from contracts.inference_contracts.artifact_identifier import ArtifactId, is_execution_id

# Fixture for managing the temporary test environment
@pytest.fixture(scope="function")
def setup_test_data():
    # Create a temporary indexed artifacts directory for testing
    temp_dir = tempfile.mkdtemp()
    os.environ["INDEXED_ARTIFACTS_DIR"] = temp_dir

    # Yield the setup so tests can run
    yield temp_dir

    # Teardown: Clean up the temporary directory and environment variable
    shutil.rmtree(temp_dir)
    del os.environ["INDEXED_ARTIFACTS_DIR"]

client = TestClient(app)


def create_dummy_file(temp_dir: str, doc_type: str, identifier: str, content: str):
    """Helper function to create a dummy artifact file."""
    dummy_file_path = os.path.join(temp_dir, doc_type, f"{identifier}.json")
    os.makedirs(os.path.dirname(dummy_file_path), exist_ok=True)
    with open(dummy_file_path, "w") as f:
        f.write(content)

def test_get_document_file_success(setup_test_data):
    # Setup data
    dummy_doc_type = "claim"
    dummy_identifier = "01a242d6-d651-71e5-926b-b48655ae1e26_claim_0"
    create_dummy_file(setup_test_data, dummy_doc_type, dummy_identifier, '{"test": "dummy_claim_data"}')
    
    # Test
    response = client.get("/file/claim/01a242d6-d651-71e5-926b-b48655ae1e26_claim_0")
    assert response.status_code == 200
    assert '{"test": "dummy_claim_data"}' in response.text

def test_get_document_file_not_found(setup_test_data):
    # Test with non-existent identifier
    response = client.get("/file/claim/01a242d6-d651-71e5-926b-b48655ae1e26_claim_100")
    assert response.status_code == 404

def test_list_document_files_success(setup_test_data):
    # Setup data
    dummy_doc_type = "claim"
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    identifier_1 = f"{base_id}_claim_0"
    identifier_2 = f"{base_id}_claim_1"
    create_dummy_file(setup_test_data, dummy_doc_type, identifier_1, '{"test": "dummy_claim_data_1"}')
    create_dummy_file(setup_test_data, dummy_doc_type, identifier_2, '{"test": "dummy_claim_data_2"}')
    
    # Test
    response = client.get(f"/list/claim/{base_id}")
    assert response.status_code == 200
    # Check for sorted list
    assert response.json()["evidence_ids"] == [identifier_1, identifier_2]

def test_list_full_trace_files_success(setup_test_data):
    # Setup data
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    dummy_doc_type_1 = "evidence"
    dummy_doc_type_2 = "claim"
    identifier_1 = f"{base_id}_evidence_1"
    identifier_2 = f"{base_id}_claim_0"
    
    create_dummy_file(setup_test_data, dummy_doc_type_1, identifier_1, '{"test": "dummy_evidence_data"}')
    create_dummy_file(setup_test_data, dummy_doc_type_2, identifier_2, '{"test": "dummy_claim_data"}')
    
    # Test
    response = client.get(f"/full_trace/{base_id}")
    assert response.status_code == 200
    # Check that both types are present and sorted
    assert "evidence" in response.json()["nodes"]
    assert "claim" in response.json()["nodes"]
    assert identifier_1 in response.json()["nodes"]["evidence"]
    assert identifier_2 in response.json()["nodes"]["claim"]

def test_full_trace_returns_files_in_artifact_order(setup_test_data):
    """NOTE: this does not really happen, since the leading 0 is disallowed
    
    but the assertion that we use the numeric sort is useful
    
    Regression test: files must come back ordered by artifact number, not
    lexicographically.  "_10" sorts before "_2" as a plain string, so the
    sorted output must not be the identity permutation."""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    create_dummy_file(setup_test_data, "evidence", f"{base_id}_evidence_1", '{}')
    create_dummy_file(setup_test_data, "evidence", f"{base_id}_evidence_10", '{}')
    create_dummy_file(setup_test_data, "evidence", f"{base_id}_evidence_2", '{}')

    response = client.get(f"/full_trace/{base_id}")
    assert response.status_code == 200
    evidence = response.json()["nodes"]["evidence"]
    assert evidence == [
        f"{base_id}_evidence_1",
        f"{base_id}_evidence_2",
        f"{base_id}_evidence_10",
    ], f"evidence list returned out of artifact order: {evidence}"


def test_full_trace_returns_unknown_doc_type_error(setup_test_data):
    """A doc_type with no stored files must be absent from the response."""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    create_dummy_file(setup_test_data, "evidence", f"{base_id}_evidence_1", '{}')

    response = client.get(f"/full_trace/{base_id}")
    assert response.status_code == 200
    assert "evidence" in response.json()["nodes"]
    assert "claim" not in response.json()["nodes"]

def test_that_malfomed_id_throws(setup_test_data):
    """A doc_type with no stored files must be absent from the response."""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    create_dummy_file(setup_test_data, "evidence", f"{base_id}_evidence_01", '{}')

    crashed = False
    try:
        response = client.get(f"/full_trace/{base_id}")
    except Exception as e:
        crashed = True
    
    assert crashed


def test_that_execution_ids_can_be_detected():
    """A doc_type with no stored files must be absent from the response."""
    base_id = "01a242d6-d651-71e5-926b-b48655ae1e26"
    
    assert is_execution_id(base_id)

    assert not is_execution_id(f"Blah{base_id}")

    assert not is_execution_id(f"{base_id}_blah_1")


def test_that_item_0_is_allowed():
     item_id = "01a27d13-13e3-7534-bc82-fa857c19a4e5_state_6_completedSteps_0"

     artifact_id =ArtifactId(item_id)
     print(artifact_id)
     assert True