from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query string")
    top_k: int = Field(..., description="Number of top results to return")


class SearchResult(BaseModel):
    document_id: str = Field(..., description="Unique document ID")
    filename: str = Field(..., description="Document filename")
    content: str = Field(..., description="Document content snippet")
    score: Decimal = Field(..., description="Relevance score")
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional metadata (optional)"
    )


class ChatMessage(BaseModel):
    role: str = Field(
        ..., description="Role of the message sender: 'user' or 'assistant'"
    )
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = Field(
        None, description="Message timestamp (optional)"
    )


class ChatHistoryItem(BaseModel):
    role: str = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    question: str = Field(..., description="User's question (required)")
    chat_history: Optional[List[ChatMessage]] = Field(
        None,
        description="Previous chat messages (optional, list of ChatMessage objects)",
    )
    user_id: str = Field(
        "default_user", description="User ID for conversation tracking"
    )


class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI-generated answer")
    sources: List[SearchResult] = Field(..., description="Source documents used")
    confidence: Decimal = Field(..., description="Confidence score of the answer")
    timestamp: datetime = Field(..., description="Timestamp of response")
    processing_time: str = Field(..., description="Processing time (e.g., 'under_30s')")
    model: str = Field(..., description="Model used for response")


class HealthCheck(BaseModel):
    status: str = Field(..., description="Overall health status")
    services: Dict[str, str] = Field(
        ..., description="Health status of individual services"
    )
    timestamp: datetime = Field(..., description="Timestamp of health check")
    error: Optional[str] = Field(
        None, description="Error message if unhealthy (optional)"
    )


class FeedbackRequest(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID")
    feedback: int = Field(
        ..., description="Feedback score: 1 for thumbs up, -1 for thumbs down"
    )
    user_id: str = Field(..., description="User ID")


class FeedbackResponse(BaseModel):
    status: str = Field(..., description="Status of feedback submission")
    message: str = Field(..., description="Feedback result message")


class ConversationHistoryResponse(BaseModel):
    user_id: str = Field(..., description="User ID")
    conversations: List[Dict[str, Any]] = Field(
        ..., description="List of conversation items"
    )


class ConversationResponse(BaseModel):
    conversation_id: str = Field(..., description="Conversation ID")
    user_id: str = Field(..., description="User ID")
    question: str = Field(..., description="User's question")
    response: str = Field(..., description="AI-generated response")
