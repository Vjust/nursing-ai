import asyncio
import json
import logging
import os
import warnings

import uvicorn
from dotenv import load_dotenv
from src.models.document import (
    ChatRequest,
    ChatResponse,
    FeedbackRequest,
    FeedbackResponse,
)
from src.services.opensearch_service import OpenSearchService
from src.services.rag_service import RAGService

from fastapi import Body, FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware

warnings.filterwarnings("ignore", category=FutureWarning)
# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

# Load environment variables
load_dotenv()


class OpenSearchAPI(FastAPI):
    def __init__(self):
        super().__init__(
            title="RAG System API",
            description="RAG system with AWS OpenSearch and S3",
            version="1.0.0",
        )

        # CORS middleware - more permissive for development
        self.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Allow all origins for development
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Initialize services
        self.opensearch_service = OpenSearchService()
        self.rag_service = RAGService(self.opensearch_service)

        # Register event handlers and routes
        self.add_event_handler("startup", self.startup_event)
        self.add_event_handler("shutdown", self.shutdown_event)
        self.add_api_route("/", self.root, methods=["GET"])
        self.add_api_route("/health", self.health_check, methods=["GET"])
        self.add_api_route(
            "/chat",
            self.generate_response,
            methods=["POST"],
            response_model=ChatResponse,
        )
        self.add_api_route(
            "/documents/{document_id}/summary",
            self.get_document_summary,
            methods=["GET"],
            response_model=dict,  # Or create a DocumentSummaryResponse model
        )
        self.add_api_route(
            "/feedback",
            self.feedback,
            methods=["POST"],
            response_model=FeedbackResponse,
        )
        self.add_api_route(
            "/conversations/{user_id}", self.get_conversation_history, methods=["GET"]
        )
        self.add_api_route(
            "/conversations/{user_id}/{conversation_id}",
            self.get_conversation,
            methods=["GET"],
        )

        # Register CORS headers middleware
        @self.middleware("http")
        async def add_cors_header(request, call_next):
            response = await call_next(request)
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers[
                "Access-Control-Allow-Methods"
            ] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "*"
            return response

    async def startup_event(self):
        """Initialize services on startup with timeout and error handling"""
        try:
            await asyncio.wait_for(
                self.opensearch_service.initialize_index(), timeout=10
            )
            print("✅ OpenSearch index initialized successfully")
        except asyncio.TimeoutError:
            print("❌ OpenSearch index initialization timed out (10s)")
        except Exception as e:
            print(f"❌ Error initializing OpenSearch: {e}")

    async def shutdown_event(self):
        """Shutdown services on shutdown"""
        try:
            # Check if OpenSearch is healthy before clearing index
            opensearch_healthy = False
            try:
                opensearch_healthy = await self.opensearch_service.health_check()
            except Exception:
                opensearch_healthy = False
            if opensearch_healthy:
                await self.opensearch_service.clear_index()
                print("✅ OpenSearch index cleared successfully")
            else:
                print("⚠️ OpenSearch not healthy, skipping index clear on shutdown")
        except Exception as e:
            print(f"❌ Error during shutdown: {e}")

    async def root(self):
        """
        Health check endpoint.

        Returns a simple status message to verify the API is running.

        **GET /**

        **Response:**
        - 200: JSON with message and status
        """
        return {"message": "RAG System API is running", "status": "healthy"}

    async def health_check(self):
        """
        Basic health check.

        **GET /health**

        **Response:**
        - 200: JSON with status
        """
        return {"status": "healthy"}

    async def generate_response(self, chat: ChatRequest = Body(...)):
        """
        Generate a RAG-based answer to a user question using document context.
        Request body: ChatRequest
        Returns: dict with answer, sources, confidence, timestamp, etc.
        """
        try:
            # Validate request data
            question = chat.question
            chat_history = chat.chat_history  # Do not default to [] here
            # get logged in user id
            user_id = getattr(chat, "user_id", "default_user")  # New field for user ID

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
                        self.rag_service.answer_with_sources(
                            question, chat_history, user_id
                        ),
                        timeout=timeout_seconds,
                    )
                else:
                    response = await asyncio.wait_for(
                        self.rag_service.answer_with_sources(question),
                        timeout=timeout_seconds,
                    )

                if not response:
                    raise HTTPException(
                        status_code=500, detail="Empty response from RAG service"
                    )

                return response

            except asyncio.TimeoutError:
                logging.warning(
                    f"RAG processing timeout for question: {question[:100]}..."
                )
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

    async def get_document_summary(
        self, document_id: str = Path(..., description="Document ID to summarize")
    ):
        """
        Generate a summary for a specific document in Opensearch.
        Path parameter: document_id
        Returns: dict with document_id and summary.
        """
        summary = await self.rag_service.generate_summary(document_id)
        return {"document_id": document_id, "summary": summary}

    async def feedback(self, feedback: FeedbackRequest):
        """
        Submit feedback for a conversation
        (Feedback score: 1 for thumbs up, -1 for thumbs down).
        Request body: FeedbackRequest
        Returns: dict with status and message.
        """
        try:
            conversation_id = feedback.conversation_id
            feedback_score = feedback.feedback
            user_id = feedback.user_id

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

    async def get_conversation_history(self, user_id: str):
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

    async def get_conversation(self, user_id: str, conversation_id: str):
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
            (
                item
                for item in history
                if item.get("conversation_id") == conversation_id
            ),
            None,
        )
        if convo:
            return convo
        raise HTTPException(status_code=404, detail="Conversation not found")


app = OpenSearchAPI()

if __name__ == "__main__":
    uvicorn.run(
        "src.api:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8000)),
        reload=os.getenv("DEBUG", "False").lower() == "true",
        factory=True,  # Add this flag
    )
