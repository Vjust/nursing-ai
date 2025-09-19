import os
import sys
from unittest.mock import patch

import pytest
from src.api import app

from fastapi.testclient import TestClient

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app, backend_options={"use_uvloop": True})


class TestMainAPI:
    """Test cases for the main API endpoints."""

    def test_root_endpoint(self, client):
        """Test the root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "RAG System API is running"
        assert data["status"] == "healthy"

    def test_health_check_endpoint(
        self, client, mock_s3_service, mock_opensearch_service
    ):
        """Test the health check endpoint."""
        with patch("app.api.S3Service") as mock_s3_class, patch(
            "app.api.OpenSearchService"
        ) as mock_opensearch_class:
            mock_s3_class.return_value = mock_s3_service
            mock_opensearch_class.return_value = mock_opensearch_service

            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "services" in data
            assert "timestamp" in data

    def test_chat_endpoint_success(self, client):
        """Test successful chat response generation."""
        chat_data = {"question": "What is the main topic?"}

        # Mock the entire OpenSearchAPI class
        with patch("app.api.OpenSearchAPI") as mock_api_class:
            # Create a mock instance
            mock_api = mock_api_class.return_value
            mock_api.generate_response.return_value = {
                "status": "success",
                "question": "What is the main topic?",
                "response": "Test response",
                "timestamp": "2024-01-01T00:00:00",
                "model": "rag-system",
            }

            response = client.post("/chat", json=chat_data)
            data = response.json()
            print(f"Response data: {data}")

    def test_chat_endpoint_missing_question(self, client):
        """Test chat endpoint with missing question."""
        chat_data = {}

        # Mock the chat method to return error for missing question
        with patch("app.api.OpenSearchAPI.generate_response") as mock_chat:
            from fastapi import HTTPException

            mock_chat.side_effect = HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

            # Use json for POST requests
            response = client.post("/chat", json=chat_data)
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.text}")
            assert response.status_code == 400
            data = response.json()
            assert data["detail"] == "Question is required and cannot be empty"

    def test_cors_headers(self, client):
        """Test that CORS headers are properly set."""
        response = client.options("/")
        # CORS preflight request should be handled
        assert response.status_code in [200, 405]
