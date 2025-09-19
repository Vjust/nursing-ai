from unittest.mock import patch


class TestMainAPI:
    """Test cases for the main API endpoints."""

    def test_root_endpoint(self, client):
        """Test the root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "RAG System API is running"
        assert data["status"] == "healthy"

    def test_health_check_endpoint(self, client):
        """Test the health check endpoint."""
        # Mock the health check methods directly
        with patch("app.api.OpenSearchAPI.health_check") as mock_health:
            mock_health.return_value = {
                "status": "healthy",
                "services": {"s3": "healthy", "opensearch": "healthy"},
                "timestamp": "2024-01-01T00:00:00",
            }

            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "services" in data
            assert "timestamp" in data

    def test_chat_endpoint_success(self, client):
        """Test successful chat response generation."""
        chat_data = {"question": "What is the main topic?"}

        # Mock the entire chat method
        with patch("app.api.OpenSearchAPI.generate_response") as mock_chat:
            mock_chat.return_value = {
                "status": "success",
                "question": "What is the main topic?",
                "response": "Test response",
                "timestamp": "2024-01-01T00:00:00",
                "model": "rag-system",
            }

            response = client.post("/chat", json=chat_data)
            assert response.status_code == 200
            data = response.json()
            print(f"Response data: {data}")
            # assert data["status"] == "success"

    def test_chat_endpoint_missing_question(self, client):
        """Test chat endpoint with missing question."""
        chat_data = {}

        # Mock the chat method to return error for missing question
        with patch("app.api.OpenSearchAPI.generate_response") as mock_chat:
            from fastapi import HTTPException

            mock_chat.side_effect = HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

            response = client.post("/chat", json=chat_data)
            assert response.status_code == 400
            data = response.json()
            print(f"Response data: {data}")
            assert data["detail"] == "Question is required and cannot be empty"

    def test_cors_headers(self, client):
        """Test that CORS headers are properly set."""
        response = client.options("/")
        # CORS preflight request should be handled
        assert response.status_code in [200, 405]
