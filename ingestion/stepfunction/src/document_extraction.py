"""
Text Extraction Lambda Function
Extracts text from various file types with semantic and syntactic chunking
"""

from datetime import datetime
from typing import Dict, Any
import json
import logging
import uuid
import urllib.parse
import os
import io
import re

import boto3
from aws_requests_auth.aws_auth import AWSRequestsAuth
import mammoth
from docx import Document
import docx2txt

from opensearchpy import OpenSearch, RequestsHttpConnection

# from lib import opensearch
from utils import log_to_dynamodb, create_response
from pypdf import PdfReader
from io import BytesIO
from text_chunk_embedder import TextChunkerEmbedder

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource("dynamodb")


embedding_table_name = os.environ["EMBEDDING_TABLE_NAME"]
ingestion_log_table_name = os.environ["INGESTION_LOG_TABLE_NAME"]
opensearch_endpoint = os.environ["OPENSEARCH_DOMAIN_ENDPOINT"]
aws_region = os.environ["AWS_REGION"]
opensearch_index_name = os.environ["OPENSEARCH_INDEX_NAME"]

embeddings_table = dynamodb.Table(embedding_table_name)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for PDF text extraction and chunking

    Expected event structure:
    {
        "unique_files": [
            {
                "key": "document1.pdf",
                "checksum": "abc123...",
                "size": 1024,
                "content_type": "application/pdf"
            }
        ]
    }
    """
    try:
        # If event comes from duplicate_check with json.dumps
        body = event.get("body")
        # First parse: decode the outer string
        if isinstance(body, str):
            body = json.loads(body)
            # Second parse: decode the inner string if still a string
            if isinstance(body, str):
                body = json.loads(body)
        unique_files = body.get("unique_files", [])

        logger.info(f"Starting Document text extraction for {len(unique_files)} files")

        processed_files = []

        # Initialize the processor
        processor = TextChunkerEmbedder()

        # Initialize client
        OPENSEARCH_ENDPOINT = opensearch_endpoint
        REGION = aws_region
        opensearch_client = get_opensearch_client(OPENSEARCH_ENDPOINT, REGION)

        for file_data in unique_files:
            file_key = file_data["key"]
            file_content = extract_content_from_s3(file_data["key"])
            checksum = file_data["checksum"]

            try:
                # Determine file type from extension
                file_type = file_key.split(".")[-1].lower()

                # Extract text from file
                extracted_text = extract_text_from_file(
                    file_content, file_type, file_key
                )

                logger.info(
                    f"finished extract_text_from_file {file_key} length {len(extracted_text)}"
                )

                if not extracted_text.strip():
                    logger.warning(
                        f"No text extracted from {file_key} -\
                                    likely image-based PDF"
                    )
                    log_to_dynamodb(
                        ingestion_log_table_name,
                        "doc_extraction",
                        "no_text",
                        file_key,
                        checksum,
                        {
                            "file_size": file_data.get("size", 0),
                            "reason": "image_based_pdf_no_ocr",
                            "suggestion": "Install tesseract-ocr for OCR support",
                        },
                    )
                    continue

                result_chunk_embeddings = processor.process_text(extracted_text)

                logger.info(
                    f"finished Extracted embeddings from {file_key} length {len(result_chunk_embeddings)}"
                )

                processed_file = {
                    "key": file_key,
                    "checksum": checksum,
                    "chunks": result_chunk_embeddings,
                    "metadata": {
                        "file_size": file_data.get("size", 0),
                        "content_type": file_data.get("content_type", ""),
                        "text_length": len(extracted_text),
                        "chunk_count": len(result_chunk_embeddings),
                    },
                }

                processed_files.append(processed_file)

                # Embed each chunk to DynamoDB

                for chunk in result_chunk_embeddings:
                    chunk["file_key"] = file_key
                    chunk["file_path"] = ""
                    # chunk['document_id'] = str(uuid.uuid4())
                    chunk["timestamp"] = datetime.now().isoformat()
                    chunk["embedding_id"] = str(uuid.uuid4())
                    response = insert_into_opensearch(
                        opensearch_client, opensearch_index_name, chunk
                    )
                    if response.get("status") != 200:
                        logger.error(
                            f"Failed to index chunk {chunk['chunk_id']} \
                                     into OpenSearch"
                        )
                        raise ValueError("Failed to index document into OpenSearch")
                    else:
                        chunk["_id"] = response.get("_id")
                        embed_to_dynamodb(chunk)

                logger.info(
                    f"Stored {len(result_chunk_embeddings)} \
                            chunks for {file_key} to DynamoDB"
                )
                # Log successful extraction
                log_to_dynamodb(
                    ingestion_log_table_name,
                    "doc_extraction",
                    "success",
                    file_key,
                    checksum,
                    {
                        "text_length": len(extracted_text),
                        "chunk_count": len(result_chunk_embeddings),
                        "file_size": file_data.get("size", 0),
                    },
                )

                logger.info(
                    f"Successfully processed {file_key}: \
                            {len(result_chunk_embeddings)} chunks"
                )
            except Exception as e:
                logger.error(f"Failed to extract text from {file_key}: {str(e)}")
                log_to_dynamodb(
                    ingestion_log_table_name,
                    "doc_extraction",
                    "error",
                    file_key,
                    checksum,
                    {"file_size": file_data.get("size", 0)},
                    str(e),
                )

        logger.info(
            f"Document extraction completed: \
                    {len(processed_files)} files processed"
        )

        return create_response(
            200,
            {
                "status": "success",
                "message": f"Processed {len(processed_files)} files",
                "processed_files": processed_files,
            },
        )

    except Exception as e:
        logger.error(f"Error in PDF extraction handler: {str(e)}")
        return create_response(500, {"status": "error", "message": str(e)})


def extract_content_from_s3(file_key: str) -> bytes:
    """
    Fetch file content from S3 using the file key.
    Assumes environment variables S3_BUCKET_NAME is set.
    """
    bucket_name = os.environ["S3_BUCKET_NAME"]
    s3_client = boto3.client("s3")

    try:
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        file_content = response["Body"].read()
        return file_content
    except Exception as e:
        logger.error(f"Error fetching {file_key} from S3: {str(e)}")
        raise


def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from PDF file content with OCR fallback"""
    try:
        text_content = []
        pdf_stream = BytesIO(file_content)
        reader = PdfReader(pdf_stream)

        for page_num, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_content.append(f"Page {page_num}:\n{page_text}")
            else:
                logger.warning(f"No text extracted from page {page_num}")
        return "\n\n".join(text_content)

    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise


def extract_text_from_doc(file_content: bytes) -> str:
    """Extract text from DOC file content (older Word format)"""
    try:
        # Create a BytesIO object from the file content
        doc_file = io.BytesIO(file_content)

        # Extract text using docx2txt
        text = docx2txt.process(doc_file)

        return text if text else ""

    except ImportError:
        logger.warning("docx2txt not installed. Install with: pip install docx2txt")
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOC: {str(e)}")
        return ""


def extract_text_from_docx(file_content: bytes) -> str:
    """Extract text from DOCX file content"""
    try:
        # Create a BytesIO object from the file content
        logger.info("extracting text from docx: extract_")
        docx_bytes = io.BytesIO(file_content)
        result = mammoth.extract_raw_text(docx_bytes)
        text = result.value
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r" {2,}", " ", text)
        text = text.strip()
        return text

    except ImportError:
        logger.warning(
            "python-docx not installed. \
                       Install with: pip install python-docx"
        )
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOCX: {str(e)}")
        return ""


def extract_text_from_plain_text(file_content: bytes) -> str:
    """Extract text from plain text files"""
    try:
        return file_content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return file_content.decode("latin-1")
        except UnicodeDecodeError:
            logger.warning("Could not decode file content as text")
            return ""


def extract_text_from_structured_text(file_content: bytes, file_type: str) -> str:
    """Extract text from structured text files (JSON, XML, HTML)"""
    try:
        text = file_content.decode("utf-8")

        if file_type == "json":
            # Validate JSON format
            json.loads(text)
        elif file_type in ["xml", "html", "htm"]:
            # Basic validation - check for opening tags
            if "<" not in text:
                logger.warning(f"File does not appear to be valid {file_type}")
                return ""

        return text
    except Exception as e:
        logger.error(f"Error extracting text from {file_type}: {str(e)}")
        return ""


def extract_text_from_csv(file_content: bytes) -> str:
    """Extract text from CSV files"""
    try:
        text = file_content.decode("utf-8")
        # Basic CSV validation - check for common delimiters
        if "," not in text and "\t" not in text:
            logger.warning("File does not appear to be valid CSV")
            return ""
        return text
    except Exception as e:
        logger.error(f"Error extracting text from CSV: {str(e)}")
        return ""


def extract_text_from_file(file_content: bytes, file_type: str, file_key: str) -> str:
    """Extract text from various file types"""
    try:
        if file_type == "pdf":
            logger.info(f"in extract_text_from_file text from PDF: {file_key}")
            return extract_text_from_pdf(file_content)
        elif file_type == "docx":
            logger.info(f"in extract_text_from_file text from DOCX: {file_key}")
            return extract_text_from_docx(file_content)
        elif file_type == "doc":
            logger.info(f"in extract_text_from_file from DOC: {file_key}")
            return extract_text_from_doc(file_content)
        elif file_type in [
            "txt",
            "md",
            "log",
            "py",
            "js",
            "java",
            "cpp",
            "c",
            "h",
            "sql",
            "yaml",
            "yml",
            "ini",
            "cfg",
            "conf",
        ]:
            logger.info(f"in extract_text_from_file text from plain text: {file_key}")
            return extract_text_from_plain_text(file_content)
        elif file_type in ["json", "xml", "html", "htm"]:
            logger.info(
                f"in extract_text_from_file text from structured text: {file_key}"
            )
            return extract_text_from_structured_text(file_content, file_type)
        elif file_type == "csv":
            logger.info(f"in extract_text_from_file text from CSV: {file_key}")
            return extract_text_from_csv(file_content)
        else:
            # Try to extract as plain text
            logger.info(f"in extract_text_from_file text from plain text: {file_key}")
            return extract_text_from_plain_text(file_content)

    except Exception as e:
        logger.error(f"Error extracting text from {file_key}: {str(e)}")
        return ""


# a temporary store
def embed_to_dynamodb(chunk: Dict[str, Any]) -> None:
    """Store text chunk embeddings to DynamoDB table"""
    try:
        item = {
            "embedding_id": chunk["embedding_id"],
            # 'doc_id': chunk['document_id'],
            "file_path": chunk["file_path"],
            "chunk_id": chunk["chunk_id"],
            "file_key": chunk["file_key"],
            "text_chunk": chunk["text"],
            "embedding": json.dumps(chunk["embedding"]),
            "timestamp": chunk["timestamp"],
        }
        embeddings_table.put_item(Item=item)

    except Exception as e:
        logger.error(f"Failed to store embedding to DynamoDB: {str(e)}")


def insert_into_opensearch(
    opensearch_client, opensearch_index_name, chunk: Dict[str, Any]
) -> Dict[str, Any]:
    """Insert text chunk embeddings into OpenSearch index"""
    try:
        meta_data = {
            "title": "",
            "document_name": "",
            "document_path": "",
            "description": "",
            "keywords": "",
            "revision": "3.0",
            "status": "active",
            "approved_on": "",
            "approval_expires": "",
            "approved_by": "",
            "revision_history": "",
            "category": "",  # guidelines
            "department": "",  # PatientCare
        }
        document = {
            # 'doc_id': chunk['document_id'],
            "file_path": chunk["file_path"],
            "file_key": chunk["file_key"],
            "chunk_id": chunk["chunk_id"],
            "content": chunk["text"],
            "category": chunk.get("category", "unknown"),
            "embedding": chunk["embedding"],
            "embedding_id": chunk["embedding_id"],
            "metadata": meta_data,
            "timestamp": chunk["timestamp"],
        }
        logger.info(f"Indexed chunk {chunk['chunk_id']} into OpenSearch")
        # Index the document with vector
        response = index_document_with_vector(
            opensearch_client, opensearch_index_name, document
        )
        return response

    except Exception as e:
        logger.error(f"Failed to insert embedding into OpenSearch: {str(e)}")


def get_opensearch_client(endpoint: str, region: str) -> OpenSearch:
    """
    Create and return an OpenSearch client with enhanced error handling
    """
    try:
        credentials = boto3.Session().get_credentials()
        if not credentials:
            raise ValueError("Unable to retrieve AWS credentials")

        frozen_creds = credentials.get_frozen_credentials()
        host = urllib.parse.urlparse(endpoint).hostname

        if not host:
            raise ValueError(f"Invalid endpoint URL: {endpoint}")

        logger.info(f"Creating OpenSearch client for host: {host}")

        awsauth = AWSRequestsAuth(
            aws_access_key=frozen_creds.access_key,
            aws_secret_access_key=frozen_creds.secret_key,
            aws_token=frozen_creds.token,
            aws_host=host,
            aws_region=region,
            aws_service="es",
        )

        client = OpenSearch(
            hosts=[{"host": host, "port": 443}],
            http_auth=awsauth,
            use_ssl=True,
            verify_certs=True,
            connection_class=RequestsHttpConnection,
            timeout=30,
            max_retries=3,
            retry_on_timeout=True,
        )

        # Test the connection
        info = client.info()
        logger.info(f"Connected to OpenSearch cluster: {info['version']['number']}")

        return client

    except Exception as e:
        logger.error(f"Failed to create OpenSearch client: {str(e)}")
        raise e


def index_document_with_vector(
    client: OpenSearch, index_name: str, document: dict
) -> dict:
    """
    Index a document with vector embedding
    """
    try:
        response = client.index(
            index=index_name,
            body=document,
            id=document.get("id"),  # Use document ID if provided
            refresh=True,  # Make document immediately searchable
        )

        new_id = response.get("_id")
        logger.info(f"Opensearch insert---> indexed successfully: New Id = {new_id}")
        if new_id:
            return {"_id": new_id, "status": 200}
        else:
            raise ValueError("Failed to retrieve document ID from OpenSearch response")
    except Exception as e:
        logger.error(f"Error indexing document: {str(e)}")
        raise e
