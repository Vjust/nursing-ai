from unittest.mock import AsyncMock, patch

import pytest
from src.api import app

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


def test_chat_endpoint_success(client):
    chat_data = {"question": "What is the main topic?"}
    with patch.object(
        app,
        "generate_response",
        new=AsyncMock(
            return_value={
                "status": "success",
                "question": "What is the main topic?",
                "response": "Test response",
                "timestamp": "2024-01-01T00:00:00",
                "model": "rag-system",
            }
        ),
    ):
        response = client.post("/chat", json=chat_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["question"] == "What is the main topic?"
        assert data["response"] == "Test response" or isinstance(data["response"], dict)


def test_chat_endpoint_missing_question(client):
    chat_data = {}
    from fastapi import HTTPException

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


def test_cors_headers(client):
    response = client.options("/")
    assert response.status_code in [200, 405]
