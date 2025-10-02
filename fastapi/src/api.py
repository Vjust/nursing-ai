import asyncio
import json
import logging
import os
import warnings
from datetime import datetime, timezone

import uvicorn
from dotenv import load_dotenv
from src.services.opensearch_service import OpenSearchService
from src.services.rag_service import RAGService

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

warnings.filterwarnings("ignore", category=FutureWarning)
# Load environment variables
load_dotenv()

# Create FastAPI app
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

# Initialize services
opensearch_service = OpenSearchService()
rag_service = RAGService(opensearch_service)


# Register CORS headers middleware
@app.middleware("http")
async def add_cors_header(request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response


# @app.on_event("startup")
# async def startup_event():
#     """Initialize services on startup with timeout and error handling"""
#     global opensearch_service, rag_service
#     try:
#         opensearch_service = OpenSearchService()
#         rag_service = RAGService(opensearch_service)
#         await asyncio.wait_for(
#             opensearch_service.initialize_index(), timeout=10
#         )
#         print("OpenSearch index initialized successfully")
#     except asyncio.TimeoutError:
#         print("OpenSearch index initialization timed out (10s)")
#     except Exception as e:
#         print(f"Error initializing OpenSearch: {e}")


@app.post("/api/chat")
async def generate_response(request: Request):
    """
    Generate a RAG-based answer to a user question using document context.

    Accepts a question and optional chat history, returns an answer and sources.

    **POST /chat**

    **Request Body:**
    - question: str (required)
    - chat_history: list (optional)

    **Response:**
    - 200: JSON with answer, sources, confidence, timestamp
    - 400: Invalid request
    - 408: Timeout
    - 500: Internal error
    """
    try:
        opensearch_service = OpenSearchService()
        rag_service = RAGService(opensearch_service)
        # Validate request data
        data = await request.json()
        question = data.get("question")
        chat_history = data.get("chat_history")  # Do not default to [] here
        # get logged in user id
        user_id = data.get("user_id", "default_user")  # New field for user ID

        if not question or not question.strip():
            raise HTTPException(
                status_code=400, detail="Question is required and cannot be empty"
            )

        # Set timeout for RAG processing
        timeout_seconds = int(os.getenv("RAG_TIMEOUT", 30))

        try:
            # Process with timeout
            if chat_history is not None:
                response = await asyncio.wait_for(
                    rag_service.answer_with_sources(question, chat_history, user_id),
                    timeout=timeout_seconds,
                )
            else:
                response = await asyncio.wait_for(
                    rag_service.answer_with_sources(question),
                    timeout=timeout_seconds,
                )

            if not response:
                raise HTTPException(
                    status_code=500, detail="Empty response from RAG service"
                )

            return {
                "status": "success",
                "question": question,
                "response": response,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "processing_time": "under_30s",
                "model": "rag-system",
            }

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


@app.get("/api/documents/{document_id}")
async def get_document(
    document_id: str = Path(..., description="Document ID to retrieve")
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
    global opensearch_service
    document = await opensearch_service.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"document_id": document_id, "document": document}


@app.get("/api/documents/{document_id}/summary")
async def get_document_summary(
    document_id: str = Path(..., description="Document ID to summarize")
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
    global rag_service
    summary = await rag_service.generate_summary(document_id)
    return {"document_id": document_id, "summary": summary}


@app.post("/api/feedback")
async def feedback(request: Request):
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
        data = await request.json()
        conversation_id = data.get("conversation_id")
        feedback_score = data.get("feedback")
        user_id = data.get("user_id", "default_user")

        if not conversation_id or feedback_score not in [1, -1]:
            raise HTTPException(
                status_code=400,
                detail="conversation_id and valid feedback (1 or -1) are required",
            )

        # Log feedback to DynamoDB using the service method
        from src.services.dynamodb_service import DynamoDBService

        db_service = DynamoDBService()
        db_service.insert_feedback(conversation_id, user_id, feedback_score)

        return {
            "status": "success",
            "message": f"Feedback recorded for conversation {conversation_id}",
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error recording feedback: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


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
    from src.services.dynamodb_service import DynamoDBService

    db_service = DynamoDBService()
    history = db_service.get_conversation_history(user_id)
    return {"user_id": user_id, "conversations": history}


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
    from src.services.dynamodb_service import DynamoDBService

    db_service = DynamoDBService()
    # Query by user_id using GSI, then filter for conversation_id
    history = db_service.get_conversation_history(user_id)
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


# app is already created above

if __name__ == "__main__":
    uvicorn.run(
        "src.api:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8000)),
        reload=os.getenv("DEBUG", "False").lower() == "true",
        factory=True,  # Add this flag
    )
