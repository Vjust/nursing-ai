import logging
import os
from typing import Any, Dict, List, Optional

import openai
from openai.types.chat import (
    ChatCompletionAssistantMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)
from src.models.document import ChatMessage, ChatResponse, SearchResult
from src.services.dynamodb_service import DynamoDBService

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self, opensearch_service):
        self.opensearch_service = opensearch_service
        self.openai_api_key = os.getenv("OPENAI_API_KEY")

        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")

        openai.api_key = self.openai_api_key

        # RAG configuration
        self.max_context_length = 4000
        self.temperature = 0.7
        self.model = "gpt-oss-20b"

        # DynamoDB logger
        self.dynamodb_logger = DynamoDBService()

    async def generate_response(
        self,
        question: str,
        chat_history: Optional[List[ChatMessage]] = None,
        user_id: str = "default_user",
    ) -> ChatResponse:
        """Generate a RAG-based response using document context"""
        try:
            # Search for relevant documents
            search_results = await self.opensearch_service.search_documents(
                query=question, top_k=5
            )

            if not search_results:
                return ChatResponse(
                    answer=(
                        "I don't have enough information to answer your question. "
                        "Please upload some documents first."
                    ),
                    sources=[],
                    confidence=0.0,
                )

            # Prepare context from search results
            context = self._prepare_context(search_results)

            # Prepare conversation history
            conversation_history = self._prepare_conversation_history(chat_history)

            # Generate response using OpenAI
            response = await self._generate_llm_response(
                question=question,
                context=context,
                conversation_history=conversation_history,
            )

            # Convert search results to SearchResult objects
            sources = []
            for result in search_results:
                sources.append(
                    SearchResult(
                        document_id=result["document_id"],
                        filename=result["filename"],
                        content=result["content"],
                        score=result["score"],
                        metadata=result.get("metadata", {}),
                    )
                )

            # Calculate confidence based on search scores
            confidence = self._calculate_confidence(search_results)

            # Log chat question and response to DynamoDB
            self.dynamodb_logger.insert_conversation(
                question, sources, response, user_id=user_id
            )
            return ChatResponse(answer=response, sources=sources, confidence=confidence)

        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            raise Exception(f"Failed to generate response: {e}")

    def _prepare_context(self, search_results: List[Dict[str, Any]]) -> str:
        """Prepare context from search results"""
        context_parts = []

        for i, result in enumerate(search_results, 1):
            content = result["content"].strip()
            filename = result["filename"]

            # Truncate content if too long
            if len(content) > 500:
                content = content[:500] + "..."

            context_parts.append(f"Document {i} ({filename}): \n{content}\n")

        return "\n".join(context_parts)

    def _prepare_conversation_history(
        self, chat_history: Optional[List[ChatMessage]]
    ) -> List[Dict[str, str]]:
        """Prepare conversation history for OpenAI API"""
        if not chat_history:
            return []

        history = []
        for message in chat_history[-10:]:  # Keep last 10 messages
            history.append({"role": message.role, "content": message.content})

        return history

    async def _generate_llm_response(
        self, question: str, context: str, conversation_history: List[Dict[str, str]]
    ) -> str:
        """Generate response using OpenAI API"""
        try:
            # Prepare system message
            system_message = (
                "You are a helpful AI assistant that answers questions "
                "based on the provided document context. "
                "Use only the information from the context to answer questions. "
                "If the context doesn't contain enough information to answer the "
                "question, "
                "say so clearly. "
                "Always cite the source documents when providing information.\n\n"
                f"Context: \n{context}"
            )

            # Prepare messages as List[ChatCompletionMessageParam] for OpenAI API
            messages: list = [
                ChatCompletionSystemMessageParam(role="system", content=system_message)
            ]
            for msg in conversation_history:
                if msg["role"] == "system":
                    messages.append(
                        ChatCompletionSystemMessageParam(
                            role="system", content=msg["content"]
                        )
                    )
                elif msg["role"] == "user":
                    messages.append(
                        ChatCompletionUserMessageParam(
                            role="user", content=msg["content"]
                        )
                    )
                elif msg["role"] == "assistant":
                    messages.append(
                        ChatCompletionAssistantMessageParam(
                            role="assistant", content=msg["content"]
                        )
                    )
                # Skip 'tool' and 'function' roles for strict type compliance
            messages.append(
                ChatCompletionUserMessageParam(role="user", content=question)
            )

            # Call OpenAI API
            response = openai.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=1000,
                top_p=0.9,
                frequency_penalty=0.1,
                presence_penalty=0.1,
            )
            content = response.choices[0].message.content
            return content.strip() if content else ""

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise Exception(f"Failed to generate response from OpenAI: {e}")

    def _calculate_confidence(self, search_results: List[Dict[str, Any]]) -> float:
        """Calculate confidence score based on search results"""
        if not search_results:
            return 0.0

        # Calculate average score
        scores = [result["score"] for result in search_results]
        avg_score = sum(scores) / len(scores)

        # Normalize score (OpenSearch scores are typically between 0 and 1)
        confidence = min(avg_score, 1.0)

        return confidence

    async def generate_summary(self, document_id: str) -> str:
        """Generate a summary of a specific document"""
        try:
            # Search for chunks of the specific document
            search_results = await self.opensearch_service.search_documents(
                query="summary overview main points", top_k=10
            )

            # Filter results for the specific document
            document_chunks = [
                r for r in search_results if r["document_id"] == document_id
            ]

            if not document_chunks:
                return "No content found for this document."

            # Prepare context
            context = self._prepare_context(document_chunks)

            # Generate summary
            system_message = (
                "You are a helpful AI assistant that creates concise summaries of "
                "documents. "
                "Create a clear and informative summary of the following document "
                "content.\n\n"
                f"Document content: \n{context}"
            )

            response = openai.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_message},
                    {
                        "role": "user",
                        "content": "Please provide a concise summary of this document.",
                    },
                ],
                temperature=0.3,
                max_tokens=300,
            )
            content = response.choices[0].message.content
            return content.strip() if content else ""

        except Exception as e:
            logger.error(f"Error generating document summary: {e}")
            raise Exception(f"Failed to generate summary: {e}")

    async def answer_with_sources(
        self,
        question: str,
        chat_history: Optional[List[ChatMessage]] = None,
        user_id: str = "default_user",
    ) -> Dict[str, Any]:
        """Generate answer with detailed source information"""
        try:
            # Get RAG response
            if chat_history is not None:
                rag_response = await self.generate_response(
                    question, chat_history=chat_history, user_id=user_id
                )
            else:
                rag_response = await self.generate_response(question, user_id=user_id)

            # Prepare detailed source information
            detailed_sources = []
            for source in rag_response.sources:
                detailed_sources.append(
                    {
                        "document_id": source.document_id,
                        "filename": source.filename,
                        "content": source.content,
                        "score": source.score,
                        "metadata": source.metadata,
                    }
                )

            return {
                "answer": rag_response.answer,
                "sources": detailed_sources,
                "user_id": user_id,
                "confidence": rag_response.confidence,
                "timestamp": rag_response.timestamp,
            }

        except Exception as e:
            logger.error(f"Error generating answer with sources: {e}")
            raise Exception(f"Failed to generate answer with sources: {e}")
