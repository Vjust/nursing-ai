import json
import logging
import re
from decimal import Decimal
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import boto3
from src.models.document import ChatMessage, ChatResponse, SearchResult
from src.services.ai_models import (
    get_gpt_model_id,
    DEFAULT_GPT_MODEL_NAME,
)
from src.services.dynamodb_service import DynamoDBService

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self, opensearch_service, model_name: str = DEFAULT_GPT_MODEL_NAME):
        self.opensearch_service = opensearch_service

        # Bedrock client
        self.bedrock_client = boto3.client(
            "bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1")
        )

        # RAG configuration
        self.max_context_length = 4000
        self.temperature = 0.7
        self.model_name = model_name
        self.model_id = get_gpt_model_id(model_name)

        logger.info(f"Model ID in __init__ RAGService: {self.model_id}")
        logger.info(f"Model Name in __init__ RAGService: {self.model_name}")

        # DynamoDB logger
        self.dynamodb_logger = DynamoDBService()

    async def chat_generate_response(
        self,
        question: str,
        chat_history: Optional[List[ChatMessage]] = None,
        user_id: str = "default_user",
    ) -> ChatResponse:
        """Generate a RAG-based response using document context"""
        try:
            search_results = await self.opensearch_service.hybrid_search(
                query_text=question, top_k=5
            )

            if not search_results:
                return ChatResponse(
                    answer=(
                        "I don't have enough information to answer your question. "
                        "Please upload some documents first."
                    ),
                    sources=[],
                    confidence=Decimal("0.0"),
                    timestamp=datetime.now(timezone.utc),
                    processing_time="",
                    model=self.model_id,
                )

            context = self._prepare_context(search_results)
            conversation_history = self._prepare_conversation_history(chat_history)

            if "claude" in self.model_name:
                response = await self._generate_llm_response_claude(
                    question=question,
                    context=context,
                    conversation_history=conversation_history,
                )
                logger.info("CLAUDE LLM Response")
            else:
                response = await self._generate_llm_response(
                    question=question,
                    context=context,
                    conversation_history=conversation_history,
                )
                logger.info("GPTOSS LLM Response")

            sources = [
                SearchResult(
                    document_id=result["_id"],
                    filename=result["file_key"],
                    content=result["content"],
                    score=Decimal(str(result["score"])),
                    metadata=result.get("metadata", {}),
                )
                for result in search_results
            ]
            logger.info("generated Sources")

            # Convert to dicts before passing to insert_conversation
            # sources_dicts = [
            #     s.model_dump() if hasattr(s, "model_dump")
            #                    else vars(s) for s in sources
            # ]

            confidence = self._calculate_confidence(search_results)
            confidence = Decimal(str(confidence))

            # await self.dynamodb_logger.insert_conversation(
            #     question, sources_dicts, response, user_id=user_id
            # )
            return ChatResponse(
                answer=response,
                sources=sources,
                confidence=confidence,
                timestamp=datetime.now(timezone.utc),
                processing_time="",
                model=self.model_id,
            )

        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            raise Exception(f"Failed to generate response: {e}")

    def _prepare_context(self, search_results: List[Dict[str, Any]]) -> str:
        logger.info("Preparing context...")
        context_parts = []
        seen_files = set()
        for i, result in enumerate(search_results, 1):
            filename = result["file_key"]
            if filename in seen_files:
                continue  # Skip duplicate sources
            seen_files.add(filename)
            content = result["content"].strip()
            logger.info(f"Document {i} ({filename}) content length: {len(content)}")
            # if len(content) > 500:
            #     logger.info(f"Exceeds 500 Truncating {i} ({filename})")
            #     content = content[:500] + "..."
            context_parts.append(f"Document {i} ({filename}): \n{content}\n")
        return "\n".join(context_parts)

    def _prepare_conversation_history(
        self, chat_history: Optional[List[ChatMessage]]
    ) -> List[Dict[str, str]]:
        if not chat_history:
            return []
        history = []
        for message in chat_history[-5:]:
            history.append({"role": message.role, "content": message.content})
        return history

    async def _generate_llm_response(
        self,
        question: str,
        context: str,
        conversation_history: List[Dict[str, str]],
    ) -> str:
        """Generate response using AWS Bedrock"""
        try:
            logger.info(
                f"In _generate_llm_response {self.model_id}: {self.model_name}"
            )  # Prepare prompt for Bedrock
            prompt = (
                "You are a helpful AI assistant that answers questions "
                "based on the provided document context. "
                "Use only the information from the context to answer questions. "
                "If the context doesn't contain enough information, say so clearly. "
                "Always cite the source documents when providing information.\n\n"
                f"Context: \n{context}\n"
            )
            # # Add conversation history
            # for msg in conversation_history:
            #     prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
            prompt += f"User: {question}\nAssistant: "

            request_body = json.dumps(
                {
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 1000,
                    "temperature": 0.7,
                    "top_p": 1,
                }
            )

            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=request_body,
            )

            # Parse the response
            response_body = json.loads(response["body"].read())

            # OpenAI models return response in 'choices' format
            choices = response_body.get("choices", [])
            if choices and len(choices) > 0:
                message = choices[0].get("message", {})
                answer = message.get("content", "").strip()

                # Clean up reasoning tags if present (GPT-OSS sometimes includes these)
                answer = re.sub(
                    r"<reasoning>.*?</reasoning>", "", answer, flags=re.DOTALL
                ).strip()

                # Clean up Markdown table formatting
                answer = self._clean_markdown_table(answer)
            else:
                answer = "No response received"

            return answer

        except Exception as e:
            logger.error(f"Bedrock API error: {e}")
            raise Exception(f"Failed to generate response from Bedrock: {e}")

    async def _generate_llm_response_claude(
        self,
        question: str,
        context: str,
        conversation_history: List[Dict[str, str]],
    ) -> str:
        """Generate response using AWS Bedrock"""
        try:
            logger.info(
                f"In _generate_llm_response_claude {self.model_id}: {self.model_name}"
            )
            # Prepare prompt for Bedrock
            prompt = (
                "You are an expert nurse practitioner and nursing policy analyst. "
                "Respond as if you are advising a nurse practitioner "
                "working in a hospital setting. "
                "Tailor your response to practical, "
                "actionable guidance for clinical staff. "
                "Reference only the provided policy documents and "
                "cite document names or sections when giving recommendations. "
                "Be concise and avoid unnecessary repetition. "
                "Prioritize information that impacts patient care, safety, and "
                "compliance. "
                "Highlight steps, precautions, and "
                "decision points relevant to nursing workflow. "
                "Use numbered steps for procedures. "
                "Use tables for comparisons or grouped data. "
                "Use bold for critical warnings or important notes. "
                "If the context does not contain enough information, "
                "state this clearly and "
                "do not speculate.\n\n"
                "**Format Requirements:**\n"
                "- Use clear headings and subheadings\n"
                "- Present information in logical sections\n"
                "- Use bullet points for lists and procedures\n"
                "- Conclude with a brief clinical summary\n"
                "- If any part of your answer can be organized as a table "
                "(for grouped, comparative, or list data), always format it "
                "using **valid Markdown table syntax**. "
                "Each row must have the same number of columns, "
                "and do not add extra pipes at the end of rows. "
                "Use `<br>` for line breaks inside table cells. "
                "Prefer tables for summarizing guidelines, "
                "procedures, or comparisons.\n"
                "Write in a professional tone suitable for "
                "healthcare professionals.\n\n"
                f"Policy Context: \n{context}\n"
            )
            for msg in conversation_history:
                prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
            prompt += f"User: {question}\nAssistant: "

            request_body = json.dumps(
                {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1000,
                    "messages": [{"role": "user", "content": prompt}],
                }
            )

            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=request_body,
            )

            # Handle StreamingBody properly - read the bytes and decode
            streaming_body = response["body"]
            raw_response = streaming_body.read().decode("utf-8")

            response_body = json.loads(raw_response)

            # For Anthropic Claude models, the response structure is different
            if "content" in response_body:
                # Extract from the content array
                content = response_body["content"][0]["text"].strip()
            else:
                # Fallback for other response formats
                content = response_body.get("completion", "").strip()

            # Clean up Markdown table formatting for all cases
            content = self._clean_markdown_table(content)

            logger.info("Extracted content")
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

    def _clean_markdown_table(self, table_text: str) -> str:
        lines = table_text.splitlines()
        cleaned_lines = []
        max_cols = 0

        # First pass: find the max number of columns in any row
        for line in lines:
            if "|" in line:
                parts = [
                    part.strip() for part in line.strip().split("|") if part.strip()
                ]
                if len(parts) > max_cols:
                    max_cols = len(parts)

        # Second pass: clean each line
        for line in lines:
            if "|" in line:
                parts = [
                    part.strip() for part in line.strip().split("|") if part.strip()
                ]
                # Pad with empty strings if needed
                while len(parts) < max_cols:
                    parts.append("")
                cleaned_line = "| " + " | ".join(parts) + " |"
                cleaned_lines.append(cleaned_line)
            else:
                cleaned_lines.append(line)
        return "\n".join(cleaned_lines)
