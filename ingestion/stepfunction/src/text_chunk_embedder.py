import boto3
import json
from typing import List, Dict, Any
import sentencepiece as spm
from dataclasses import dataclass

@dataclass
class TextChunk:
    """Data class to represent a text chunk with metadata"""
    text: str
    start_index: int
    end_index: int
    chunk_id: int
    token_count: int

class TextChunkerEmbedder:
    def __init__(
        self,
        aws_region: str = 'us-east-1',
        model_id: str = 'amazon.titan-embed-text-v1',
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        sp_model_path: str = './spiece.model'  # Path to your SentencePiece model
    ):
        """
        Initialize the text chunker and embedder.

        Args:
            aws_region: AWS region for Bedrock
            model_id: Bedrock model ID for embeddings
            chunk_size: Maximum number of tokens per chunk
            chunk_overlap: Number of tokens to overlap between chunks
            encoding_name: Tokenizer encoding to use
        """
        self.bedrock_client = boto3.client(
            service_name='bedrock-runtime',
            region_name=aws_region
        )
        self.model_id = model_id
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        # Initialize tokenizer
        try:
            self.sp = spm.SentencePieceProcessor(model_file=sp_model_path)
        except Exception as e:
            print(f"Warning: Could not load SentencePiece model from {sp_model_path}: {e}")
            self.sp = None

    def count_tokens(self, text: str) -> int:
        """Count tokens in text using SentencePiece"""
        return len(self.sp.encode(text, out_type=int))

    def chunk_text(self, text: str) -> List[TextChunk]:
        """
        Split text into overlapping chunks based on token count.

        Args:
            text: Input text to chunk

        Returns:
            List of TextChunk objects
        """
        # Split text into sentences for better chunk boundaries
        sentences = self._split_into_sentences(text)

        chunks = []
        current_chunk = ""
        current_start_index = 0
        chunk_id = 0

        for i, sentence in enumerate(sentences):
            # Calculate tokens for current chunk + new sentence
            test_chunk = current_chunk + " " + sentence if current_chunk else sentence
            token_count = self.count_tokens(test_chunk)

            if token_count <= self.chunk_size:
                # Add sentence to current chunk
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
            else:
                # Current chunk is full, save it and start a new one
                if current_chunk:
                    chunk_token_count = self.count_tokens(current_chunk)
                    chunk = TextChunk(
                        text=current_chunk.strip(),
                        start_index=current_start_index,
                        end_index=current_start_index + len(current_chunk),
                        chunk_id=chunk_id,
                        token_count=chunk_token_count
                    )
                    chunks.append(chunk)
                    chunk_id += 1

                # Start new chunk with overlap
                if self.chunk_overlap > 0 and chunks:
                    # Get overlap text from previous chunk
                    overlap_text = self._get_overlap_text(chunks[-1].text, self.chunk_overlap)
                    current_chunk = overlap_text + " " + sentence if overlap_text else sentence
                else:
                    current_chunk = sentence

                current_start_index = chunks[-1].end_index if chunks else 0

        # Don't forget the last chunk
        if current_chunk:
            chunk_token_count = self.count_tokens(current_chunk)
            chunk = TextChunk(
                text=current_chunk.strip(),
                start_index=current_start_index,
                end_index=current_start_index + len(current_chunk),
                chunk_id=chunk_id,
                token_count=chunk_token_count
            )
            chunks.append(chunk)

        return chunks

    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using simple heuristics"""
        import re

        # Simple sentence splitting - you might want to use a more sophisticated method
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]

    def _get_overlap_text(self, text: str, max_overlap_tokens: int) -> str:
        """Get the last portion of text up to max_overlap_tokens using SentencePiece"""
        tokens = self.sp.encode(text, out_type=int)
        if len(tokens) <= max_overlap_tokens:
            return text
        overlap_tokens = tokens[-max_overlap_tokens:]
        return self.sp.decode(overlap_tokens)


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
                # Prepare the request body based on the model
                if 'titan' in self.model_id.lower():
                    # Amazon Titan Embed model format
                    body = json.dumps({
                        "inputText": chunk.text
                    })
                elif 'cohere' in self.model_id.lower():
                    # Cohere embed model format
                    body = json.dumps({
                        "texts": [chunk.text],
                        "input_type": "search_document"
                    })
                else:
                    # Generic format - adjust based on your specific model
                    body = json.dumps({
                        "inputText": chunk.text
                    })

                # Make the API call
                response = self.bedrock_client.invoke_model(
                    body=body,
                    modelId=self.model_id,
                    accept='application/json',
                    contentType='application/json'
                )

                # Parse response
                response_body = json.loads(response.get('body').read())

                # Extract embedding based on model type
                if 'titan' in self.model_id.lower():
                    embedding = response_body.get('embedding', [])
                elif 'cohere' in self.model_id.lower():
                    embedding = response_body.get('embeddings', [[]])[0]
                else:
                    embedding = response_body.get('embedding', [])

                result = {
                    'chunk_id': chunk.chunk_id,
                    'text': chunk.text,
                    'start_index': chunk.start_index,
                    'end_index': chunk.end_index,
                    'token_count': chunk.token_count,
                    'embedding': embedding,
                    'embedding_dim': len(embedding) if embedding else 0
                }
                results.append(result)

            except Exception as e:
                print(f"Error generating embedding for chunk {chunk.chunk_id}: {str(e)}")
                # Add a placeholder result to maintain order
                results.append({
                    'chunk_id': chunk.chunk_id,
                    'text': chunk.text,
                    'start_index': chunk.start_index,
                    'end_index': chunk.end_index,
                    'token_count': chunk.token_count,
                    'embedding': [],
                    'embedding_dim': 0,
                    'error': str(e)
                })

        return results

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
