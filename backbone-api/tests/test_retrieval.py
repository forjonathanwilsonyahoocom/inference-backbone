from fastapi.testclient import TestClient
from routers.retrieval import retrieval_router
from main import app
import os
import tempfile
import shutil


# Override the application's base directory for testing
# Note: A more robust solution would inject this via dependency override in FastAPI
# For simplicity, we rely on the environment variable being read by the router
# We also need to ensure the router uses the correct base path for testing.

# We use the main app instance for TestClient
client = TestClient(app)

temp_dir = tempfile.mkdtemp()
    
def setup_test_data():
    # Set up a temporary indexed artifacts directory for testing
    # This simulates the environment variable fix
    os.environ["INDEXED_ARTIFACTS_DIR"] = temp_dir

    # Create a dummy artifact file for testing get_document_file
    dummy_doc_type = "claim"
    dummy_identifier = "0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0"
    dummy_file_path = os.path.join(temp_dir, dummy_doc_type, f"{dummy_identifier}.json")
    os.makedirs(os.path.dirname(dummy_file_path), exist_ok=True)
    with open(dummy_file_path, "w") as f:
        f.write('{"test": "dummy_claim_data"}')

def teardown_test_data():
    # Clean up the temporary directory
    shutil.rmtree(temp_dir)
    del os.environ["INDEXED_ARTIFACTS_DIR"]

def test_get_document_file_success():
    setup_test_data()
    try:
        response = client.get("/file/claim/0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0")
        assert response.status_code == 200
        assert '{"test": "dummy_claim_data"}' in response.text
    finally:
        teardown_test_data()

def test_get_document_file_not_found():
    setup_test_data()
    try:
        # Test with non-existent identifier
        response = client.get("/file/claim/0f2daae0-d8a7-4734-8766-d086baaaef18_claim_100")
        assert response.status_code == 404
    finally:
        teardown_test_data()

def test_list_document_files_success():
    setup_test_data()
    # Create a second dummy file for list test
    dummy_doc_type = "evidence"
    dummy_identifier = "0f2daae0-d8a7-4734-8766-d086baaaef18_evidence_1"
    dummy_file_path = os.path.join(temp_dir, dummy_doc_type, f"{dummy_identifier}.json")
    os.makedirs(os.path.dirname(dummy_file_path), exist_ok=True)
    with open(dummy_file_path, "w") as f:
        f.write('{"test": "dummy_evidence_data"}')
    
    try:
        # Test list endpoint
        response = client.get("/list/claim/0f2daae0-d8a7-4734-8766-d086baaaef18")
        assert response.status_code == 200
        assert response.json()["evidence_ids"] == ["0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0"]
    finally:
        teardown_test_data()


def test_list_full_trace_files_success():
    setup_test_data()
    # Create a second dummy file for list test
    dummy_doc_type = "evidence"
    dummy_identifier = "0f2daae0-d8a7-4734-8766-d086baaaef18_evidence_1"
    dummy_file_path = os.path.join(temp_dir, dummy_doc_type, f"{dummy_identifier}.json")
    os.makedirs(os.path.dirname(dummy_file_path), exist_ok=True)
    with open(dummy_file_path, "w") as f:
        f.write('{"test": "dummy_evidence_data"}')
    
    try:
        # Test list endpoint
        response = client.get("/full_trace/0f2daae0-d8a7-4734-8766-d086baaaef18")
        assert response.status_code == 200
        assert "0f2daae0-d8a7-4734-8766-d086baaaef18_claim_0" in response.json()["nodes"]["claim"]
        assert "0f2daae0-d8a7-4734-8766-d086baaaef18_evidence_1" in response.json()["nodes"]["evidence"]
    finally:
        teardown_test_data()


