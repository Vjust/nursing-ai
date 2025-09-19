import asyncio
import os
import sys
from unittest.mock import AsyncMock, Mock

import pytest
from src.api import app
from src.services.rag_service import RAGService

from fastapi.testclient import TestClient

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_rag_service(mock_opensearch_service):
    """Mock RAG service for testing."""
    mock_service = Mock(spec=RAGService)
    mock_service.answer_with_sources = AsyncMock(return_value="Test response")
    return mock_service


@pytest.fixture
def sample_document_data():
    """Sample document data for testing."""
    return {
        "filename": "test.pdf",
        "content": "This is a test document content for testing purposes.",
        "file_type": "pdf",
        "size": 1024,
    }


@pytest.fixture
def sample_chat_request():
    """Sample chat request for testing."""
    return {"question": "What is the main topic of the documents?"}
