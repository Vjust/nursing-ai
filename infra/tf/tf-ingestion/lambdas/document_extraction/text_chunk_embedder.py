import os
import re
from typing import List, Dict, Any
import tiktoken
import boto3
from dataclasses import dataclass
import json

# need to come from system-wide config
# TODO pull from config table
TEXT_EMBEDDINGS_MODEL = "amazon.titan-embed-text-v1"
ENCODING_NAME = "cl100k_base"  # OpenAI's encoding for text-embedding models
CHUNK_SIZE = 1000  # Max tokens per chunk
CHUNK_OVERLAP = 200  # Overlap tokens between chunks
AWS_REGION = os.environ["AWS_REGION"]


@dataclass
class TextChunk:
    text: str
    start_index: int
    end_index: int
    chunk_id: int
    token_count: int


class TextChunkerEmbedder:
    def __init__(self):
        self.bedrock_client = boto3.client(
            service_name="bedrock-runtime", region_name=AWS_REGION
        )
        self.embeddings_model_id = TEXT_EMBEDDINGS_MODEL
        self.chunk_size = CHUNK_SIZE
        self.chunk_overlap = CHUNK_OVERLAP
        self.sentence_split_pattern = re.compile(r"(?<=[.!?])\s+")
        try:
            self.encoding = tiktoken.get_encoding(ENCODING_NAME)
        except Exception as e:
            self.encoding = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        return len(self.encoding.encode(text))

    def chunk_text(self, text: str) -> List[TextChunk]:
        sentences = self._split_into_sentences(text)
        chunks = []
        current_chunk = ""
        current_start_index = 0
        chunk_id = 0

        for i, sentence in enumerate(sentences):
            if self.count_tokens(sentence) > self.chunk_size:
                if current_chunk:
                    chunk_token_count = self.count_tokens(current_chunk)
                    chunk = TextChunk(
                        text=current_chunk.strip(),
                        start_index=current_start_index,
                        end_index=current_start_index + len(current_chunk),
                        chunk_id=chunk_id,
                        token_count=chunk_token_count,
                    )
                    chunks.append(chunk)
                    chunk_id += 1
                    current_start_index = chunks[-1].end_index
                    current_chunk = ""

                sub_chunks = self._split_oversized_sentence(
                    sentence, chunk_id, current_start_index
                )
                chunks.extend(sub_chunks)
                chunk_id += len(sub_chunks)
                current_start_index = chunks[-1].end_index if chunks else 0
                continue

            test_chunk = current_chunk + " " + sentence if current_chunk else sentence
            token_count = self.count_tokens(test_chunk)

            if token_count <= self.chunk_size:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
            else:
                if current_chunk:
                    chunk_token_count = self.count_tokens(current_chunk)
                    chunk = TextChunk(
                        text=current_chunk.strip(),
                        start_index=current_start_index,
                        end_index=current_start_index + len(current_chunk),
                        chunk_id=chunk_id,
                        token_count=chunk_token_count,
                    )
                    chunks.append(chunk)
                    chunk_id += 1

                if self.chunk_overlap > 0 and chunks:
                    overlap_text = self._get_overlap_text(
                        chunks[-1].text, self.chunk_overlap
                    )
                    current_chunk = (
                        overlap_text + " " + sentence if overlap_text else sentence
                    )
                else:
                    current_chunk = sentence

                current_start_index = chunks[-1].end_index if chunks else 0

        if current_chunk:
            chunk_token_count = self.count_tokens(current_chunk)
            chunk = TextChunk(
                text=current_chunk.strip(),
                start_index=current_start_index,
                end_index=current_start_index + len(current_chunk),
                chunk_id=chunk_id,
                token_count=chunk_token_count,
            )
            chunks.append(chunk)

        return chunks

    # return stats from chunking (helps in testing)
    def get_stats(self, chunks: List[TextChunk], file_size: int = 0) -> Dict[str, Any]:
        if not chunks:
            return {
                "num_chunks": 0,
                "total_tokens": 0,
                "total_chars": 0,
                "file_size": file_size,
            }

        total_tokens = sum(chunk.token_count for chunk in chunks)
        total_chars = sum(len(chunk.text) for chunk in chunks)
        token_counts = [chunk.token_count for chunk in chunks]

        return {
            "num_chunks": len(chunks),
            "total_tokens": total_tokens,
            "total_chars": total_chars,
            "avg_tokens_per_chunk": total_tokens / len(chunks),
            "min_tokens": min(token_counts),
            "max_tokens": max(token_counts),
            "file_size": file_size,
        }

    def _split_into_sentences(self, text: str) -> List[str]:
        sentences = self.sentence_split_pattern.split(text)
        return [s.strip() for s in sentences if s.strip()]

    def _get_overlap_text(self, text: str, max_overlap_tokens: int) -> str:
        tokens = self.encoding.encode(text)
        if len(tokens) <= max_overlap_tokens:
            return text
        overlap_tokens = tokens[-max_overlap_tokens:]
        return self.encoding.decode(overlap_tokens)

    def _split_oversized_sentence(
        self, sentence: str, start_chunk_id: int, start_index: int
    ) -> List[TextChunk]:
        words = sentence.split()
        chunks = []
        current_chunk = ""
        chunk_id = start_chunk_id

        for word in words:
            test_chunk = current_chunk + " " + word if current_chunk else word
            if self.count_tokens(test_chunk) <= self.chunk_size:
                current_chunk = test_chunk
            else:
                if current_chunk:
                    chunk = TextChunk(
                        text=current_chunk.strip(),
                        start_index=start_index,
                        end_index=start_index + len(current_chunk),
                        chunk_id=chunk_id,
                        token_count=self.count_tokens(current_chunk),
                    )
                    chunks.append(chunk)
                    chunk_id += 1
                    start_index += len(current_chunk)
                current_chunk = word

        if current_chunk:
            chunk = TextChunk(
                text=current_chunk.strip(),
                start_index=start_index,
                end_index=start_index + len(current_chunk),
                chunk_id=chunk_id,
                token_count=self.count_tokens(current_chunk),
            )
            chunks.append(chunk)

        return chunks

    def process_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Complete pipeline: chunk text and generate embeddings.

        Args:
            text: Input text from PDF extraction

        Returns:
            List of dictionaries with chunks and embeddings
        """
        print(f"Processing text with {self.count_tokens(text)} tokens...")

        # Step 1: Chunk the text
        chunks = self.chunk_text(text)
        print(f"Created {len(chunks)} chunks")

        # Step 2: Generate embeddings
        print("Generating embeddings...")
        results = self.generate_embeddings(chunks)

        return results

    def generate_embeddings(self, chunks: List[TextChunk]) -> List[Dict[str, Any]]:
        """
        Generate embeddings for text chunks using AWS Bedrock.

        Args:
            chunks: List of TextChunk objects

        Returns:
            List of dictionaries containing chunk info and embeddings
        """
        results = []

        for chunk in chunks:
            try:
                body = json.dumps({"inputText": chunk.text})

                # Make the API call
                response = self.bedrock_client.invoke_model(
                    body=body,
                    modelId=self.embeddings_model_id,
                    accept="application/json",
                    contentType="application/json",
                )

                # Parse response
                response_body = json.loads(response.get("body").read())
                embedding = response_body.get("embedding", [])

                result = {
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "start_index": chunk.start_index,
                    "end_index": chunk.end_index,
                    "token_count": chunk.token_count,
                    "embedding": embedding,
                    "embedding_dim": len(embedding) if embedding else 0,
                }
                results.append(result)

            except Exception as e:
                print(
                    f"Error generating embedding for chunk {chunk.chunk_id}: {str(e)}"
                )
                # Add a placeholder result to maintain order
                results.append(
                    {
                        "chunk_id": chunk.chunk_id,
                        "text": chunk.text,
                        "start_index": chunk.start_index,
                        "end_index": chunk.end_index,
                        "token_count": chunk.token_count,
                        "embedding": [],
                        "embedding_dim": 0,
                        "error": str(e),
                    }
                )

        return results
