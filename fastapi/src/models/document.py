from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    PDF = "pdf"


class Document(BaseModel):
    id: str
    filename: str
    file_type: DocumentType
    size: int
    upload_date: datetime
    s3_key: str
    metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: DocumentType
    size: int
    upload_date: datetime
    status: str = "processed"
    message: str = "Document uploaded and processed successfully"


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    top_k: int = Field(default=5, description="Number of results to return")


class SearchResult(BaseModel):
    document_id: str
    filename: str
    content: str
    score: float
    metadata: Optional[Dict[str, Any]] = None


class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the message sender (user/assistant)")
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    question: str = Field(..., description="User's question")
    chat_history: Optional[List[ChatMessage]] = Field(
        default=[], description="Previous chat messages"
    )


class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI-generated answer")
    sources: List[SearchResult] = Field(default=[], description="Source documents used")
    confidence: float = Field(..., description="Confidence score of the answer")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time: str = "under_30s"
    model: str = "rag-system"


class HealthCheck(BaseModel):
    status: str
    services: Dict[str, str]
    timestamp: datetime
    error: Optional[str] = None
