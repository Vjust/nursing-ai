import asyncio
import json
import logging
import os
import warnings
from datetime import datetime, timezone

import uvicorn
from dotenv import load_dotenv
from src.models.document import (
    ChatRequest,
    ChatResponse,
    FeedbackRequest,
)
from fastapi import FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.services.opensearch_service import OpenSearchService
from src.services.rag_service import RAGService
from src.services.ai_models import CheckRAGService
from src.mock_services.mock_opensearch_service import MockOpenSearchService
from src.services.dynamodb_service import DynamoDBService

RAG_DEFAULT_TIMEOUT = int(os.getenv("RAG_TIMEOUT", 30))


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

warnings.filterwarnings("ignore", category=FutureWarning)
# Load environment variables
load_dotenv()

app = FastAPI(
    title="RAG System API",
    description="RAG system with AWS OpenSearch and S3",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS middleware - more permissive for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register CORS headers middleware
# @app.middleware("http")
# async def add_cors_header(request, call_next):
# response = await call_next(request)
# response.headers["Access-Control-Allow-Origin"] = "*"
# response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
# response.headers["Access-Control-Allow-Headers"] = "*"
# return response


@app.post("/api/chat", response_model=ChatResponse)
async def do_chat(chat: ChatRequest):
    """
    Generate a RAG-based answer to a user question using document context.
    Request body: ChatRequest
    Returns: ChatResponse
    """
    try:
        opensearch_service = OpenSearchService()
        rag_service = RAGService(
            opensearch_service=opensearch_service, model_name="gpt-oss"
        )
        question = chat.question
        user_id = chat.user_id or "default_user"

        if not question or not question.strip():
            raise HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

        timeout_seconds = RAG_DEFAULT_TIMEOUT
        try:
            response = await asyncio.wait_for(
                rag_service.chat_generate_response(question, user_id=user_id),
                timeout=timeout_seconds,
            )
            if not response:
                raise HTTPException(
                    status_code=500, detail="Empty response from RAG service"
                )
            return response
        except asyncio.TimeoutError:
            logging.warning(f"RAG processing timeout for question: {question[:100]}...")
            raise HTTPException(
                status_code=408,
                detail="Request timeout - RAG processing took too long",
            )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/chat-claude", response_model=ChatResponse)
async def do_chat_claude(chat: ChatRequest):
    """
    Generate a RAG-based answer to a user question using document context.
    Request body: ChatRequest
    Returns: ChatResponse
    """
    try:
        opensearch_service = OpenSearchService()
        rag_service = RAGService(
            opensearch_service=opensearch_service,
            model_name="claude-sonnet-4.0",
        )
        question = chat.question
        user_id = chat.user_id or "default_user"

        if not question or not question.strip():
            raise HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

        timeout_seconds = RAG_DEFAULT_TIMEOUT
        try:
            response = await asyncio.wait_for(
                rag_service.chat_generate_response(question, user_id=user_id),
                timeout=timeout_seconds,
            )
            if not response:
                raise HTTPException(
                    status_code=500, detail="Empty response from RAG service"
                )
            return response
        except asyncio.TimeoutError:
            logging.warning(f"RAG processing timeout for question: {question[:100]}...")
            raise HTTPException(
                status_code=408,
                detail="Request timeout - RAG processing took too long",
            )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/chat-claude35", response_model=ChatResponse)
async def do_chat_claude35(chat: ChatRequest):
    """
    Generate a RAG-based answer to a user question using document context.
    Request body: ChatRequest
    Returns: ChatResponse
    """
    try:
        opensearch_service = OpenSearchService()
        rag_service = RAGService(
            opensearch_service=opensearch_service,
            model_name="claude-sonnet-3.5",
        )
        question = chat.question
        user_id = chat.user_id or "default_user"

        if not question or not question.strip():
            raise HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

        timeout_seconds = RAG_DEFAULT_TIMEOUT
        try:
            response = await asyncio.wait_for(
                rag_service.chat_generate_response(question, user_id=user_id),
                timeout=timeout_seconds,
            )
            if not response:
                raise HTTPException(
                    status_code=500, detail="Empty response from RAG service"
                )
            return response
        except asyncio.TimeoutError:
            logging.warning(f"RAG processing timeout for question: {question[:100]}...")
            raise HTTPException(
                status_code=408,
                detail="Request timeout - RAG processing took too long",
            )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/feedback")
async def feedback(request: FeedbackRequest):
    """
    Submit feedback for a conversation (thumbs up or thumbs down).

    **POST /feedback**

    **Request Body:**
    - conversation_id: str (required)
    - feedback: int (1 for thumbs_up, -1 for thumbs_down, required)
    - user_id: str (required)

    **Response:**
    - 200: JSON with status and message
    - 400: Invalid request
    """
    try:
        conversation_id = request.conversation_id
        feedback_score = request.feedback
        user_id = request.user_id

        if not conversation_id or feedback_score not in [1, -1]:
            raise HTTPException(
                status_code=400,
                detail="conversation_id and valid feedback (1 or -1) are required",
            )

        # Log feedback to DynamoDB using the service method
        dynamodb_service = DynamoDBService()

        await dynamodb_service.insert_feedback(conversation_id, user_id, feedback_score)

        return {
            "status": "success",
            "message": f"Feedback recorded for conversation {conversation_id}",
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error recording feedback: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/documents/{document_id}")
async def get_document(
    document_id: str = Path(..., description="Document ID to retrieve"),
):
    """
    Retrieve a specific document from Opensearch.

    **GET /documents/{document_id}**

    **Path Parameter:**
    - document_id: str (required)

    **Response:**
    - 200: JSON with document details
    - 404: Document not found
    """
    opensearch_service = OpenSearchService()
    document = await opensearch_service.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"document_id": document_id, "document": document}


@app.get("/api/documents/{document_id}/summary")
async def get_document_summary(
    document_id: str = Path(..., description="Document ID to summarize"),
):
    """
    Generate a summary for a specific document in Opensearch.

    Returns a concise summary of the document content.

    **GET /documents/{document_id}/summary**

    **Path Parameter:**
    - document_id: str (required)

    **Response:**
    - 200: JSON with document_id and summary
    - 404: Document not found
    """
    rag_service = RAGService(OpenSearchService(), "gpt-oss")
    summary = await rag_service.generate_summary(document_id)
    return {"document_id": document_id, "summary": summary}


@app.get("/api/conversations/{user_id}")
async def get_conversation_history(user_id: str):
    """
    Get conversation history for a user.

    **GET /conversations/{user_id}**

    **Path Parameter:**
    - user_id: str (required)

    **Response:**
    - 200: JSON list of conversation items
    """
    try:
        dynamodb_service = DynamoDBService()
        history = await dynamodb_service.get_conversation_history(user_id)
        return {"conversations": history}
    except Exception as e:
        logger.error(f"Error fetching conversation history: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/api/conversations/{user_id}/{conversation_id}")
async def get_conversation(user_id: str, conversation_id: str):
    """
    Get a specific conversation for a user.

    **GET /conversations/{user_id}/{conversation_id}**

    **Path Parameters:**
    - user_id: str (required)
    - conversation_id: str (required)

    **Response:**
    - 200: JSON with conversation item or 404 if not found
    """
    db_service = DynamoDBService()
    # Query by user_id using GSI, then filter for conversation_id
    history = await db_service.get_conversation_history(user_id)
    convo = next(
        (item for item in history if item.get("conversation_id") == conversation_id),
        None,
    )
    if convo:
        return convo
    raise HTTPException(status_code=404, detail="Conversation not found")


@app.get("/api/health")
async def health_check():
    """
    Comprehensive health check.

    Checks OpenSearch connectivity and returns service status.

    **GET /health**

    **Response:**
    - 200: JSON with status, services, and timestamp
    """
    try:
        # Check OpenSearch connectivity
        # opensearch_service = OpenSearchService()
        # opensearch_healthy = await opensearch_service.health_check()
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


@app.get("/api/opensearch-health")
async def opensearch_health():
    """
    Comprehensive health check.

    Checks OpenSearch connectivity and returns service status.

    **GET /health**

    **Response:**
    - 200: JSON with status, services, and timestamp
    """
    try:
        # Check OpenSearch connectivity
        opensearch_service = OpenSearchService()
        result = await opensearch_service.health_check()
        if result["status"] == "healthy":
            logger.info("OpenSearch is healthy.")

            return {
                "type": "opensearch_health",
                "result": json.dumps(result),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
    except Exception as e:
        return {
            "type": "opensearch_health",
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


@app.get("/api/chat-model-check")
async def chat_model_check():
    """
    Test endpoint to verify the hello_world_ai method works.

    Calls the RAGService hello_world_ai method which asks Bedrock "What is AI?"
    and returns the response.

    **GET /api/chat-test**

    **Response:**
    - 200: JSON with AI response and metadata
    - 500: Error occurred
    """
    try:
        rag_service = CheckRAGService()

        # Call the hello_world_ai method
        # ai_response = await rag_service.check_claude_35()
        # ai_response = await rag_service.check_gpt_oss()
        ai_response = await rag_service.check_claude_40()

        return {
            "status": "success",
            "message": "AI test completed",
            "ai_response": ai_response,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        logging.error(f"Error in chat-test endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Chat test failed: {str(e)}")


@app.get("/api/opensearch-query-docs")
async def search_documents_endpoint(query: str, top_k: int = 5):
    """
    Search documents using vector similarity in OpenSearch.

    **GET /api/search**

    **Query Parameters:**
    - query: str (required) - The search query text
    - top_k: int (optional, default=5) - Number of results to return (max 20)

    **Response:**
    - 200: JSON with search results and metadata
    - 400: Invalid query parameters
    - 500: Search error
    """
    try:
        # Validate parameters
        if not query or not query.strip():
            raise HTTPException(
                status_code=400,
                detail="Query parameter is required and cannot be empty",
            )

        if top_k < 1 or top_k > 20:
            raise HTTPException(
                status_code=400, detail="top_k must be between 1 and 20"
            )

        # Initialize OpenSearch service
        opensearch_service = OpenSearchService()

        # Perform search
        search_results = await opensearch_service.search_documents(
            query=query.strip(), top_k=top_k
        )

        # Get document stats for additional context
        try:
            stats = await opensearch_service.get_document_stats()
        except Exception as e:
            logger.warning(f"Could not fetch document stats: {e}")
            stats = {"error": "Stats unavailable"}

        return {
            "status": "success",
            "query": query,
            "top_k": top_k,
            "results_count": len(search_results),
            "results": search_results,
            "document_stats": stats,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in search documents endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post("/api/chat-mock", response_model=ChatResponse)
async def do_chat_mock(chat: ChatRequest):
    """
    Generate a RAG-based answer to a user question using document context.
    Request body: ChatRequest
    Returns: ChatResponse
    """
    try:
        opensearch_service = MockOpenSearchService()
        rag_service = RAGService(
            opensearch_service=opensearch_service, model_name="claude-sonnet-4.0"
        )
        question = chat.question
        user_id = chat.user_id or "default_user"

        if not question or not question.strip():
            raise HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

        timeout_seconds = RAG_DEFAULT_TIMEOUT
        try:
            response = await asyncio.wait_for(
                rag_service.chat_generate_response(question, user_id=user_id),
                timeout=timeout_seconds,
            )
            if not response:
                raise HTTPException(
                    status_code=500, detail="Empty response from RAG service"
                )
            return response
        except asyncio.TimeoutError:
            logging.warning(f"RAG processing timeout for question: {question[:100]}...")
            raise HTTPException(
                status_code=408,
                detail="Request timeout - RAG processing took too long",
            )
    except HTTPException:
        raise
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


# app is already created above

if __name__ == "__main__":
    uvicorn.run(
        "src.api:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8000)),
        reload=os.getenv("DEBUG", "False").lower() == "true",
        factory=True,  # Add this flag
    )
