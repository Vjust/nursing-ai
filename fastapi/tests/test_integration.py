import asyncio
import warnings
from unittest.mock import AsyncMock, patch

import pytest
from src.api import app
from src.services.dynamodb_service import DynamoDBService

from fastapi.testclient import TestClient

warnings.filterwarnings("ignore", category=DeprecationWarning)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_chat_endpoint_missing_question(client):
    chat_data = {}
    response = client.post("/chat", json=chat_data)
    assert response.status_code == 422
    data = response.json()
    # FastAPI returns a 'detail' key with a list of validation errors
    assert any(
        err["loc"] == ["body", "question"] and err["msg"].startswith("Field required")
        for err in data["detail"]
    )


def test_chat_endpoint_invalid_json(client):
    with patch.object(
        app.rag_service,
        "answer_with_sources",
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


def test_cors_headers(client):
    response = client.options("/")
    assert response.status_code in [200, 405]
    assert response.headers.get("Access-Control-Allow-Origin") == "*"


def test_health_check_endpoint(client):
    with patch.object(
        client.app,
        "health_check",
        new=AsyncMock(return_value={"status": "healthy"}),
    ):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


def test_root_endpoint(client):
    """Test the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "RAG System API is running"
    assert data["status"] == "healthy"


# --- FEEDBACK ENDPOINT TESTS ---


def test_feedback_endpoint_success(client):
    feedback_data = {
        "conversation_id": "test-conv-id",
        "user_id": "test-user",
        "feedback": 1,
    }
    from unittest.mock import Mock

    with patch.object(DynamoDBService, "__init__", return_value=None), patch.object(
        DynamoDBService, "insert_feedback", new=Mock(return_value=None)
    ) as mock_insert:
        response = client.post("/feedback", json=feedback_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["message"] == "Feedback recorded for conversation test-conv-id"
        mock_insert.assert_called_once()


def test_feedback_endpoint_missing_fields(client):
    feedback_data = {"conversation_id": "test-conv-id", "user_id": "default_user"}
    response = client.post("/feedback", json=feedback_data)
    assert response.status_code == 422


# --- CONVERSATION HISTORY ENDPOINT TESTS ---
def test_get_conversation_history(client):
    user_id = "test-user"
    mock_history = [
        {
            "conversation_id": "conv1",
            "user_id": user_id,
            "question": "Q1",
            "response": "A1",
        },
        {
            "conversation_id": "conv2",
            "user_id": user_id,
            "question": "Q2",
            "response": "A2",
        },
    ]
    with patch.object(DynamoDBService, "__init__", return_value=None), patch.object(
        DynamoDBService, "get_conversation_history", return_value=mock_history
    ):
        response = client.get(f"/conversations/{user_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == user_id
        assert data["conversations"] == mock_history


def test_get_conversation(client):
    user_id = "test-user"
    conversation_id = "conv1"
    mock_history = [
        {
            "conversation_id": "conv1",
            "user_id": user_id,
            "question": "Q1",
            "response": "A1",
        },
        {
            "conversation_id": "conv2",
            "user_id": user_id,
            "question": "Q2",
            "response": "A2",
        },
    ]
    with patch.object(DynamoDBService, "__init__", return_value=None), patch.object(
        DynamoDBService, "get_conversation_history", return_value=mock_history
    ):
        response = client.get(f"/conversations/{user_id}/{conversation_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conversation_id
        assert data["user_id"] == user_id


def test_get_conversation_not_found(client):
    user_id = "test-user"
    conversation_id = "notfound"
    mock_history = [
        {
            "conversation_id": "conv1",
            "user_id": user_id,
            "question": "Q1",
            "response": "A1",
        },
    ]
    with patch.object(DynamoDBService, "__init__", return_value=None), patch.object(
        DynamoDBService, "get_conversation_history", return_value=mock_history
    ):
        response = client.get(f"/conversations/{user_id}/{conversation_id}")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
