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
from bs4 import BeautifulSoup
import mammoth
import docx
# Third-party
from PIL import Image
import pytesseract
import fitz  # PyMuPDF
from opensearchpy import OpenSearch, RequestsHttpConnection

# from lib import opensearch
from utils import log_to_dynamodb, create_response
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
        doc = fitz.open(stream=file_content, filetype="pdf")
        all_text = []
        for page in doc:
            # Extract selectable text
            page_text = page.get_text("text")
            # Split into lines and filter out headers/footers and bullets
            filtered_lines = []
            for line in page_text.splitlines():
                line = remove_bullets(line.strip())
                if line and not is_header_or_footer(line):
                    filtered_lines.append(line)
            all_text.extend(filtered_lines)
            # Extract images and run OCR
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image = Image.open(io.BytesIO(image_bytes))
                ocr_text = pytesseract.image_to_string(image)
                # Filter OCR text lines as well
                for ocr_line in ocr_text.splitlines():
                    ocr_line = remove_bullets(ocr_line.strip())
                    if ocr_line and not is_header_or_footer(ocr_line):
                        all_text.append(ocr_line)
        return "\n".join(all_text)
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise

def remove_bullets(line):
    # Remove leading bullet characters and whitespace
    return re.sub(r"^[•✓\-\*\u2022\s]+", "", line).strip()

def is_header_or_footer(line):
    # Remove lines like "Page 3 of 3 — ON-Q* Pump"
    if re.match(r"^Page\s*\d+\s*of\s*\d+\s*[—-]\s*ON-Q\* Pump", line):
        return True
    # Remove lines like "Page 2 of 3 — ON-Q* Pump (página 2 de 3 - bomba ON-Q*)"
    if re.match(r"^Page\s*\d+\s*of\s*\d+\s*[—-].*", line):
        return True
    return False

def extract_text_from_doc(file_content: bytes) -> str:
    """
    Extract text from DOC file content using python-docx.
    Returns combined text from paragraphs, tables, and images.
    """
    try:
        doc_file = io.BytesIO(file_content)
        doc = docx.Document(doc_file)
        paragraph_text = []
        table_text = []
        image_text = []

        # Extract text from paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraph_text.append(text)

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    table_text.append(" | ".join(row_text))

        # Extract text from images
        for rel in doc.part._rels:
            rel = doc.part._rels[rel]
            if "image" in rel.target_ref:
                image_data = rel.target_part.blob
                image = Image.open(io.BytesIO(image_data))
                text_from_image = pytesseract.image_to_string(image)
                if text_from_image.strip():
                    image_text.append(text_from_image.strip())

        # Combine all extracted text into a single string
        combined_text = ""
        if paragraph_text:
            combined_text += "Paragraph Text:\n" + "\n".join(paragraph_text) + "\n\n"
        if table_text:
            combined_text += "Table Text:\n" + "\n".join(table_text) + "\n\n"
        if image_text:
            combined_text += "Text from Images:\n" + "\n".join(image_text) + "\n"

        return combined_text.strip()

    except ImportError:
        logger.warning("docx2txt not installed. Install with: pip install docx2txt")
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOC: {str(e)}")
        return ""


def extract_text_from_docx(file_content: bytes) -> str:
    """
    Extract text from DOCX file content using python-docx.
    Returns combined text from paragraphs, tables, and images.
    """
    try:
        doc_file = io.BytesIO(file_content)
        doc = docx.Document(doc_file)
        paragraph_text = []
        table_text = []
        image_text = []

        # Extract text from paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraph_text.append(text)

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    table_text.append(" | ".join(row_text))

        # Extract text from images
        for rel in doc.part._rels:
            rel = doc.part._rels[rel]
            if "image" in rel.target_ref:
                image_data = rel.target_part.blob
                image = Image.open(io.BytesIO(image_data))
                text_from_image = pytesseract.image_to_string(image)
                if text_from_image.strip():
                    image_text.append(text_from_image.strip())

        # Combine all extracted text into a single string
        combined_text = ""
        if paragraph_text:
            combined_text += "\n".join(paragraph_text) + "\n\n"
        if table_text:
            combined_text += "Table Text:\n" + "\n".join(table_text) + "\n\n"
        if image_text:
            combined_text += "Text from Images:\n" + "\n".join(image_text) + "\n"

        return combined_text.strip()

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


def extract_text_from_html(file_content: bytes) -> str:
    """Extract text from HTML files"""
    try:
        text = file_content.decode("utf-8")
        extracted_text = ""

        # Extract text from elements with class="header"
        soup = BeautifulSoup(text, "html.parser")
        # Get all visible text
        extracted_text = soup.get_text(separator="\n", strip=True)

        metadata_groups = extract_metadata_groups(extracted_text)
        json_metadata = json.dumps(metadata_groups, indent=2, ensure_ascii=False)

        return json_metadata
    except Exception as e:
        logger.error(f"Error extracting text from html: {str(e)}")
        return ""

def extract_metadata_groups(text: str) -> list:
    """
    Extracts all metadata groups from the text and returns a list of dictionaries.
    Each group starts with 'Document Details For:' and ends before the next group or end of text.
    If a key is missing in a group, its value will be "".
    """
    keys = [
        "Document Details For",
        "Document Name",
        "Document Path",
        "Description",
        "Keywords/Standards References",
        "Document Revision",
        "Document Status",
        "Document Status History",
        "Approval Type",
        "Approved On",
        "Approval Expires",
        "Approved By",
        "Process Steps",
        "Revision History"
    ]

    group_pattern = re.compile(
        r"(Document Details For:.*?)(?=Document Details For:|$)", re.DOTALL
    )
    kv_pattern = re.compile(r"^([\w\s\/]+):\s*(.*)$", re.MULTILINE)

    groups = []
    for match in group_pattern.finditer(text):
        group_text = match.group(1)
        meta = {key: "" for key in keys}  # Default all keys to ""
        for key, value in kv_pattern.findall(group_text):
            key = key.strip()
            value = value.strip()
            if key in keys:
                meta[key] = value
        groups.append(meta)
    return groups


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
        elif file_type=="html":
            logger.info(
                f"in extract_text_from_file text from html: {file_key}"
            )
            return extract_text_from_html(file_content)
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
