# import asyncio
# import os
# import sys

# # --- GLOBAL PATCHING: AWS and Service Classes ---
# from unittest.mock import AsyncMock, Mock, patch

# import pytest

# from fastapi.testclient import TestClient

# # Patch AWS-related services globally before any src/service imports
# patch("boto3.resource", Mock()).start()
# patch("boto3.client", Mock()).start()

# mock_os_service = Mock()
# mock_os_service.health_check = AsyncMock(return_value=True)
# mock_os_service.initialize_index = AsyncMock(return_value=True)
# mock_os_service.clear_index = AsyncMock(return_value=True)
# patch(
#     "src.services.opensearch_service.OpenSearchService", return_value=mock_os_service
# ).start()

# mock_rag = Mock()
# mock_rag.answer_with_sources = AsyncMock(return_value="Test response")
# patch("src.services.rag_service.RAGService", return_value=mock_rag).start()

# from src.api import OpenSearchAPI
# from src.services.opensearch_service import OpenSearchService
# from src.services.rag_service import RAGService

# # Add the src directory to the Python path
# sys.path.insert(
#     0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
# )


# @pytest.fixture
# def event_loop():
#     """Create an instance of the default event loop for the test session."""
#     loop = asyncio.get_event_loop_policy().new_event_loop()
#     yield loop
#     loop.close()


# @pytest.fixture
# def mock_ingestion_service():
#     """Mock ingestion service for testing."""
#     mock_service = Mock()
#     mock_service.process_pdfs = AsyncMock(
#         return_value={"status": "success", "count": 1}
#     )
#     return mock_service


# @pytest.fixture
# def client():
#     """Create a test client for the FastAPI src."""
#     app = OpenSearchAPI()
#     with TestClient(app) as c:
#         yield c


# @pytest.fixture
# def mock_opensearch_service():
#     """Mock OpenSearch service for testing."""
#     mock_service = Mock(spec=OpenSearchService)
#     # Async methods
#     mock_service.health_check = AsyncMock(return_value=True)
#     mock_service.initialize_index = AsyncMock(return_value=True)
#     mock_service.index_document_chunks = AsyncMock(return_value=True)
#     mock_service.search_documents = AsyncMock(return_value=[])  # Used in RAGService
#     mock_service.search = AsyncMock(return_value={"hits": {"hits": []}})
#     mock_service.delete_document = AsyncMock(return_value=True)
#     return mock_service


# @pytest.fixture
# def mock_rag_service(mock_opensearch_service):
#     """Mock RAG service for testing."""
#     mock_service = Mock(spec=RAGService)
#     mock_service.answer_with_sources = AsyncMock(return_value="Test response")
#     return mock_service


# @pytest.fixture
# def sample_document_data():
#     """Sample document data for testing."""
#     return {
#         "filename": "test.pdf",
#         "content": "This is a test document content for testing purposes.",
#         "file_type": "pdf",
#         "size": 1024,
#     }


# @pytest.fixture
# def sample_chat_request():
#     """Sample chat request for testing."""
#     return {"question": "What is the main topic of the documents?"}
