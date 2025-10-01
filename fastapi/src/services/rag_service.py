import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# from arrow import get
import boto3
from src.models.document import ChatMessage, ChatResponse, SearchResult
from src.services.ai_models import get_gpt_model
from src.services.dynamodb_service import DynamoDBService

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self, opensearch_service):
        self.opensearch_service = opensearch_service

        # Bedrock client
        self.bedrock_client = boto3.client(
            "bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1")
        )

        # RAG configuration
        self.max_context_length = 4000
        self.temperature = 0.7
        self.model_id = get_gpt_model()

        # DynamoDB logger
        self.dynamodb_logger = DynamoDBService()

    async def generate_response(
        self,
        question: str,
        chat_history: Optional[List[ChatMessage]] = None,
        user_id: str = "default_user",
    ) -> ChatResponse:
        """Generate a RAG-based response using document context"""

        import time

        start_time = time.time()
        try:
            search_results = await self.opensearch_service.search_documents(
                query=question, top_k=5
            )

            if not search_results:
                processing_time = f"{round(time.time() - start_time, 3)}s"
                return ChatResponse(
                    answer=(
                        "I don't have enough information to answer your question. "
                        "Please upload some documents first."
                    ),
                    sources=[],
                    confidence=0.0,
                    timestamp=datetime.now(timezone.utc),
                    processing_time=processing_time,
                    model=self.model_id,
                )

            context = self._prepare_context(search_results)
            conversation_history = self._prepare_conversation_history(chat_history)

            response = await self._generate_llm_response(
                question=question,
                context=context,
                conversation_history=conversation_history,
            )

            sources = [
                SearchResult(
                    document_id=result["document_id"],
                    filename=result["filename"],
                    content=result["content"],
                    score=result["score"],
                    metadata=result.get("metadata", {}),
                )
                for result in search_results
            ]

            confidence = self._calculate_confidence(search_results)

            self.dynamodb_logger.insert_conversation(
                question, sources, response, user_id=user_id
            )
            processing_time = f"{round(time.time() - start_time, 3)}s"
            return ChatResponse(
                answer=response,
                sources=sources,
                confidence=confidence,
                timestamp=datetime.now(timezone.utc),
                processing_time=processing_time,
                model=self.model_id,
            )

        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            raise Exception(f"Failed to generate response: {e}")

    def _prepare_context(self, search_results: List[Dict[str, Any]]) -> str:
        context_parts = []
        for i, result in enumerate(search_results, 1):
            content = result["content"].strip()
            filename = result["filename"]
            if len(content) > 500:
                content = content[:500] + "..."
            context_parts.append(f"Document {i} ({filename}): \n{content}\n")
        return "\n".join(context_parts)

    def _prepare_conversation_history(
        self, chat_history: Optional[List[ChatMessage]]
    ) -> List[Dict[str, str]]:
        if not chat_history:
            return []
        history = []
        for message in chat_history[-10:]:
            history.append({"role": message.role, "content": message.content})
        return history

    async def _generate_llm_response(
        self, question: str, context: str, conversation_history: List[Dict[str, str]]
    ) -> str:
        """Generate response using AWS Bedrock"""
        try:
            # Prepare prompt for Bedrock
            prompt = (
                "You are a helpful AI assistant that answers questions "
                "based on the provided document context. "
                "Use only the information from the context to answer questions. "
                "If the context doesn't contain enough information, say so clearly. "
                "Always cite the source documents when providing information.\n\n"
                f"Context: \n{context}\n"
            )
            # Add conversation history
            for msg in conversation_history:
                prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
            prompt += f"User: {question}\nAssistant: "

            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(
                    {
                        "prompt": prompt,
                        "max_tokens_to_sample": 1000,
                        "temperature": self.temperature,
                    }
                ),
            )
            response_body = json.loads(response["body"].read())
            content = response_body.get("completion", "").strip()
            return content

        except Exception as e:
            logger.error(f"Bedrock API error: {e}")
            raise Exception(f"Failed to generate response from Bedrock: {e}")

    def _calculate_confidence(self, search_results: List[Dict[str, Any]]) -> float:
        if not search_results:
            return 0.0
        scores = [result["score"] for result in search_results]
        avg_score = sum(scores) / len(scores)
        confidence = min(avg_score, 1.0)
        return confidence

    async def generate_summary(self, document_id: str) -> str:
        """Generate a summary of a specific document using Bedrock"""
        try:
            search_results = await self.opensearch_service.search_documents(
                query="summary overview main points", top_k=10
            )
            document_chunks = [
                r for r in search_results if r["document_id"] == document_id
            ]
            if not document_chunks:
                return "No content found for this document."
            context = self._prepare_context(document_chunks)
            prompt = (
                "You are an AI assistant that creates concise summaries of documents. "
                "Create clear and informative summary of the document content.\n\n"
                f"Document content: \n{context}\nAssistant: "
            )
            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(
                    {"prompt": prompt, "max_tokens_to_sample": 300, "temperature": 0.3}
                ),
            )
            response_body = json.loads(response["body"].read())
            content = response_body.get("completion", "").strip()
            return content

        except Exception as e:
            logger.error(f"Error generating document summary: {e}")
            raise Exception(f"Failed to generate summary: {e}")

    async def answer_with_sources(
        self,
        question: str,
        chat_history: Optional[List[ChatMessage]] = None,
        user_id: str = "default_user",
    ) -> ChatResponse:
        try:
            if chat_history is not None:
                rag_response = await self.generate_response(
                    question, chat_history=chat_history, user_id=user_id
                )
            else:
                rag_response = await self.generate_response(question, user_id=user_id)
            return rag_response
        except Exception as e:
            logger.error(f"Error generating answer with sources: {e}")
            raise Exception(f"Failed to generate answer with sources: {e}")
