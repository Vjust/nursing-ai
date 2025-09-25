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

from fastapi import FastAPI, HTTPException, Request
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
        self.add_api_route("/chat", self.generate_response, methods=["POST"])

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
        """Initialize services on startup"""
        try:
            await self.opensearch_service.initialize_index()
            print("✅ OpenSearch index initialized successfully")
        except Exception as e:
            print(f"❌ Error initializing OpenSearch: {e}")

    async def shutdown_event(self):
        """Shutdown services on shutdown"""
        try:
            await self.opensearch_service.clear_index()
            print("✅ OpenSearch index cleared successfully")
        except Exception as e:
            print(f"❌ Error clearing OpenSearch index: {e}")

    async def root(self):
        """Health check endpoint"""
        return {"message": "RAG System API is running", "status": "healthy"}

    async def health_check(self):
        """Comprehensive health check"""
        try:
            # Check OpenSearch connectivity
            opensearch_healthy = await self.opensearch_service.health_check()
            return {
                "status": "healthy" if opensearch_healthy else "unhealthy",
                "services": {
                    "opensearch": "healthy" if opensearch_healthy else "unhealthy"
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    async def generate_response(self, request: Request):
        """Generate response using RAG system with timeout handling"""
        try:
            # Validate request data
            data = await request.json()
            question = data.get("question")
            chat_history = data.get("chat_history")  # Do not default to [] here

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
                        self.rag_service.answer_with_sources(question, chat_history),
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

                return {
                    "status": "success",
                    "question": question,
                    "response": response,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "processing_time": "under_30s",
                    "model": "rag-system",
                }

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


app = OpenSearchAPI()

if __name__ == "__main__":
    uvicorn.run(
        "src.api:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8000)),
        reload=os.getenv("DEBUG", "False").lower() == "true",
        factory=True,  # Add this flag
    )
