import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from src.api import app

from fastapi import HTTPException
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_chat_endpoint_missing_question(client):
    chat_data = {}
    with patch.object(
        app,
        "generate_response",
        new=AsyncMock(
            side_effect=HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )
        ),
    ):
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 400
        data = response.json()
        assert data["detail"] == "Question is required and cannot be empty"


def test_chat_endpoint_invalid_json(client):
    with patch.object(
        app,
        "generate_response",
        new=AsyncMock(side_effect=Exception("Invalid JSON format")),
    ):
        response = client.post("/chat", data="not a json")
        assert response.status_code == 400 or response.status_code == 422


def test_chat_endpoint_timeout(client):
    with patch.object(
        app.rag_service,
        "answer_with_sources",
        new=AsyncMock(side_effect=asyncio.TimeoutError()),
    ):
        chat_data = {"question": "timeout"}
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 408
        data = response.json()
        assert "timeout" in data["detail"].lower()


def test_chat_endpoint_empty_response(client):
    with patch.object(
        app.rag_service, "answer_with_sources", new=AsyncMock(return_value=None)
    ):
        chat_data = {"question": "empty"}
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 500
        data = response.json()
        assert "empty response" in data["detail"].lower()


def test_chat_endpoint_unexpected_error(client):
    with patch.object(
        app.rag_service,
        "answer_with_sources",
        new=AsyncMock(side_effect=Exception("Unexpected error")),
    ):
        chat_data = {"question": "error"}
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 500
        data = response.json()
        assert "internal server error" in data["detail"].lower()


def test_health_check_unhealthy(client):
    with patch.object(
        app.opensearch_service, "health_check", new=AsyncMock(return_value=False)
    ):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["services"]["opensearch"] == "unhealthy"


def test_health_check_exception(client):
    with patch.object(
        app.opensearch_service,
        "health_check",
        new=AsyncMock(side_effect=Exception("Service error")),
    ):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert "error" in data


def test_cors_headers(client):
    response = client.options("/")
    assert response.status_code in [200, 405]
    assert response.headers.get("Access-Control-Allow-Origin") == "*"


def test_health_check_endpoint(client):
    with patch.object(
        client.app,
        "health_check",
        new=AsyncMock(
            return_value={
                "status": "healthy",
                "services": {"opensearch": "healthy"},
                "timestamp": "2024-01-01T00:00:00",
            }
        ),
    ):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "services" in data
        assert "timestamp" in data


def test_root_endpoint(client):
    """Test the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "RAG System API is running"
    assert data["status"] == "healthy"


def test_chat_endpoint_success(client):
    chat_data = {"question": "What is the main topic?"}
    # Patch answer_with_sources for first scenario
    with patch.object(
        app.rag_service,
        "answer_with_sources",
        new=AsyncMock(return_value="Test response"),
    ):
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["question"] == "What is the main topic?"
        assert data["response"] == "Test response" or isinstance(data["response"], dict)

    chat_data_with_history = {
        "question": "What is the main topic?",
        "chat_history": [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi! How can I help you?"},
        ],
    }
    # Patch answer_with_sources for second scenario
    with patch.object(
        app.rag_service,
        "answer_with_sources",
        new=AsyncMock(return_value="Test response with history"),
    ):
        response = client.post("/chat", json=chat_data_with_history)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["question"] == "What is the main topic?"
        assert data["response"] == "Test response with history" or isinstance(
            data["response"], dict
        )
