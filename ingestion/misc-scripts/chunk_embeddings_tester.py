import boto3
import json
from typing import List, Dict, Any, Optional
import tiktoken
from dataclasses import dataclass
from text_chunk_embedder import TextChunk, TextChunkerEmbedder


# Example usage function
def process_pdf_text(pdf_text: str, aws_region: str = 'us-east-1') -> List[Dict[str, Any]]:
    """
    Convenience function to process PDF text.

    Args:
        pdf_text: Extracted text from PDF
        aws_region: AWS region for Bedrock

    Returns:
        List of chunk dictionaries with embeddings
    """
    # Initialize the processor
    processor = TextChunkerEmbedder(
        aws_region=aws_region,
        model_id='amazon.titan-embed-text-v1',  # You can change this
        chunk_size=1000,
        chunk_overlap=200
    )

    # Process the text
    return processor.process_text(pdf_text)

# Example usage:
if __name__ == "__main__":
    # Assuming you have a function called extract_text_from_pdf
    # pdf_text = extract_text_from_pdf("your_document.pdf")

    # For demo purposes, using sample text
    sample_text = """
    This is a sample text that would be extracted from a PDF document.
    It contains multiple sentences and paragraphs that will be chunked
    and processed for embedding generation using AWS Bedrock.





    """

    # Process the text
    results = process_pdf_text(sample_text)

    # Print results
    for result in results:
        print(f"Chunk {result['chunk_id']}: {result['token_count']} tokens, "
              f"embedding dim: {result['embedding_dim']}")
