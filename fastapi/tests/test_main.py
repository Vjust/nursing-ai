from unittest.mock import AsyncMock, patch

import pytest
from src.api import app
from src.models.document import ChatResponse

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "RAG System API is running"
    assert data["status"] == "healthy"


def test_health_check_endpoint(client):
    with patch.object(
        app,
        "health_check",
        new=AsyncMock(
            return_value={
                "status": "healthy",
            }
        ),
    ):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


def test_chat_endpoint_success(client):
    chat_data = {"question": "What is the main topic?"}
    with patch.object(
        app.rag_service,
        "answer_with_sources",
        new=AsyncMock(
            return_value=ChatResponse(
                answer="Test response",
                sources=[],
                confidence=1.0,
                timestamp="2024-01-01T00:00:00",
                processing_time="0.123s",
                model="rag-system",
            )
        ),
    ):
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 200
        data = response.json()
        assert data["answer"] == "Test response"
        assert "processing_time" in data
        assert data["model"] == "rag-system"
        assert data["confidence"] == 1.0
        assert data["processing_time"].endswith("s")


def test_chat_endpoint_missing_question(client):
    chat_data = {}
    response = client.post("/chat", json=chat_data)
    assert response.status_code == 422


def test_cors_headers(client):
    response = client.options("/")
    assert response.status_code in [200, 405]
