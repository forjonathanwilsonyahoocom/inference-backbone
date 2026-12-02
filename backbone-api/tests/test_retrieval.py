import pytest
from fastapi.testclient import TestClient
from routers.retrieval import retrieval_router
from main import app
import os
import tempfile
import shutil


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
    dummy_identifier = "0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0"
    create_dummy_file(setup_test_data, dummy_doc_type, dummy_identifier, '{"test": "dummy_claim_data"}')
    
    # Test
    response = client.get("/file/claim/0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0")
    assert response.status_code == 200
    assert '{"test": "dummy_claim_data"}' in response.text

def test_get_document_file_not_found(setup_test_data):
    # Test with non-existent identifier
    response = client.get("/file/claim/0f2daae0-d8a7-4734-8766-d086baaaef18_claim_100")
    assert response.status_code == 404

def test_list_document_files_success(setup_test_data):
    # Setup data
    dummy_doc_type = "claim"
    base_id = "0f2daae0-d8a7-4734-8766-d086baaaef18"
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
    base_id = "0f2daae0-d8a7-4734-8766-d086baaaef18"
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

